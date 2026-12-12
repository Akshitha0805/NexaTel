#!/usr/bin/env python3
"""
==============================================================
        NEXATEL AI TELECOM CUSTOMER SUPPORT VOICE AGENT
        Twilio + Google Gemini Live API
==============================================================

Architecture:

    Customer Phone
          |
          v
        Twilio
          |
          v
    Twilio Media Stream
          |
          v
    FastAPI WebSocket
          |
          +-----------------------------+
          |                             |
          v                             v
    Twilio -> Gemini Queue       Gemini -> Twilio Queue
          |                             ^
          v                             |
       Gemini Live API -----------------+
          |
          +---- RAG / Knowledge Base
          |
          +---- Customer Authentication
          |
          +---- Customer Profile
          |
          +---- Recharge Status
          |
          +---- Complaint Status
          |
          +---- Diagnostics
          |
          +---- Previous Call Context
          |
          +---- Create Complaint
          |
          +---- Human Escalation


Run:

    python main.py

Before running:

    1. Start ngrok:

       ngrok http 8000

    2. Put the ngrok HTTPS URL in .env

       PUBLIC_URL=https://xxxx.ngrok-free.dev

    3. Configure Twilio and Gemini credentials.

==============================================================
"""

import asyncio
import base64
import json
import os
import traceback
from pathlib import Path
from typing import Optional

import audioop

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, Response as HTTPResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from dotenv import load_dotenv

from google import genai
from google.genai import types

from twilio.rest import Client as TwilioClient

from services.tools import execute_tool
from agent.tool_definitions import TOOLS


# ============================================================
# ENVIRONMENT
# ============================================================

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"


def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def require_env(name: str) -> str:
    value = get_env(name)
    if not value:
        raise EnvironmentError(
            f"Environment variable '{name}' is not set."
        )
    return value


ENABLE_VOICE_AGENT = get_env("ENABLE_VOICE_AGENT", "false").lower() in {"1", "true", "yes", "on"}

GEMINI_API_KEY = get_env("GEMINI_API_KEY", "demo-key")
TWILIO_ACCOUNT_SID = get_env("TWILIO_ACCOUNT_SID", "ACdemo")
TWILIO_AUTH_TOKEN = get_env("TWILIO_AUTH_TOKEN", "demo-token")
TWILIO_PHONE_NUMBER = get_env("TWILIO_PHONE_NUMBER", "+15005550000")
CUSTOMER_PHONE_NUMBER = get_env("CUSTOMER_PHONE_NUMBER", "+15005550001")
PUBLIC_URL = get_env("PUBLIC_URL", "http://localhost:8000")

if ENABLE_VOICE_AGENT:
    GEMINI_API_KEY = require_env("GEMINI_API_KEY")
    TWILIO_ACCOUNT_SID = require_env("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN = require_env("TWILIO_AUTH_TOKEN")
    TWILIO_PHONE_NUMBER = require_env("TWILIO_PHONE_NUMBER")
    CUSTOMER_PHONE_NUMBER = require_env("CUSTOMER_PHONE_NUMBER")
    PUBLIC_URL = require_env("PUBLIC_URL")


# ============================================================
# CONFIGURATION
# ============================================================

LIVE_MODEL = "gemini-3.1-flash-live-preview"


# Twilio Media Streams:
#
#     μ-law 8 kHz
#
# Gemini:
#
#     PCM 16-bit 16 kHz input
#     PCM 16-bit 24 kHz output
#

TWILIO_RATE = 8_000

GEMINI_INPUT_RATE = 16_000

GEMINI_OUTPUT_RATE = 24_000


# ============================================================
# CLIENTS
# ============================================================

app = FastAPI(title="NexaTel AI Support Dashboard")

app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

LIVE_EVENT_SUBSCRIBERS = set()


async def publish_live_event(event_type, **payload):
    event = {
        "type": event_type,
        "timestamp": asyncio.get_running_loop().time(),
        **payload,
    }
    for subscriber in list(LIVE_EVENT_SUBSCRIBERS):
        try:
            subscriber.put_nowait(event)
        except asyncio.QueueFull:
            pass

twilio_client = TwilioClient(
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN
)

gemini_client = genai.Client(
    api_key=GEMINI_API_KEY
)


def load_json_file(filename: str):
    path = BASE_DIR / "data" / filename
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/", include_in_schema=False)
async def serve_dashboard():
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "Frontend not generated yet."}


@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "voice_mode": ENABLE_VOICE_AGENT,
        "app": "NexaTel AI Support Dashboard",
    }


@app.get("/api/live-events")
async def live_events():
    event_queue = asyncio.Queue(maxsize=100)
    LIVE_EVENT_SUBSCRIBERS.add(event_queue)

    async def event_stream():
        try:
            yield "data: " + json.dumps({
                "type": "connected",
                "voice_mode": ENABLE_VOICE_AGENT,
            }) + "\n\n"
            while True:
                try:
                    event = await asyncio.wait_for(event_queue.get(), timeout=15)
                    yield "data: " + json.dumps(event) + "\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            LIVE_EVENT_SUBSCRIBERS.discard(event_queue)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/customers")
async def customers_route():
    return {"customers": load_json_file("customers.json")}


@app.get("/api/customer/{customer_id}")
async def customer_route(customer_id: str):
    customers = load_json_file("customers.json")
    customer = next((item for item in customers if item["customer_id"] == customer_id), None)
    if not customer:
        return {"success": False, "message": "Customer not found"}
    recharge_history = [
        item for item in load_json_file("recharges.json") if item["customer_id"] == customer_id
    ]
    complaint_history = [
        item for item in load_json_file("complaints.json") if item["customer_id"] == customer_id
    ]
    conversation_history = [
        item for item in load_json_file("conversation_history.json") if item["customer_id"] == customer_id
    ]
    return {
        "customer": customer,
        "recharges": recharge_history,
        "complaints": complaint_history,
        "history": conversation_history,
    }


@app.get("/api/complaints")
async def complaints_route():
    return {"complaints": load_json_file("complaints.json")}


@app.get("/api/recharges")
async def recharges_route():
    return {"recharges": load_json_file("recharges.json")}


@app.get("/api/knowledge-base")
async def knowledge_base_route():
    kb_dir = BASE_DIR / "knowledge_base"
    articles = []
    for path in sorted(kb_dir.glob("*.txt")):
        text = path.read_text(encoding="utf-8").strip().replace("\n", " ")
        articles.append({
            "title": path.stem.replace("_", " ").title(),
            "source": path.name,
            "summary": text[:220] + ("..." if len(text) > 220 else "")
        })
    return {"articles": articles}


@app.post("/api/search-knowledge")
async def search_knowledge_route(payload: dict):
    query = (payload or {}).get("query", "")
    if not query:
        return {"results": []}
    from rag.tools import search_knowledge_base
    return search_knowledge_base(query=query, top_k=4)


# ============================================================
# SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """
You are the AI voice customer support agent for
NexaTel Communications Pvt. Ltd., an Indian telecom company.

Your role is to help customers with telecom-related problems.

SUPPORTED AREAS:

1. Mobile network problems
2. Internet and mobile data problems
3. Call drops and poor signal
4. Recharge problems
5. Billing questions
6. Prepaid plans
7. Postpaid plans
8. Data add-ons
9. SIM and eSIM
10. Broadband
11. MNP / number porting
12. VAS services
13. Customer account questions
14. Complaint status
15. Previous support interactions

============================================================
VOICE BEHAVIOR
============================================================

Speak naturally like a professional telecom customer-care
executive.

Keep responses short because this is a phone conversation.

Ask one question at a time.

Do not give long explanations unless the customer asks.

Use simple language.Speak as less as possible to convey the information.

Support English and Indian regional languages when possible.
Respond in the language used by the customer.

============================================================
AUTHENTICATION
============================================================

Customer-specific information must not be disclosed before
authentication.

If the customer is calling from their registered number and
the mobile number is available, authenticate using the
authentication tool.

After successful authentication, use the customer profile
and other account tools when required.
If not authenticated , politely ask the customer to call from their registered number or provide other authentication details.Don't answer any customer-specific questions without authentication.

Do not invent customer information.

============================================================
KNOWLEDGE BASE
============================================================

For NexaTel plans, policies, FAQs, services and company
information, use the knowledge-base search tool.

Do not invent:

- Plans
- Prices
- Recharge rules
- Policies
- Benefits
- Network information
- Complaint procedures

If information is not available in the knowledge base,
say that you do not have that information.

============================================================
TOOLS
============================================================

Use tools whenever an actual customer/account operation
is required.

Available capabilities include:

- Knowledge-base search
- Customer authentication
- Customer profile
- Recharge status
- Complaint status
- Create support complaint
- Network/device diagnostics
- Previous call context
- Human escalation

Do not merely tell the customer that you performed an
operation unless the tool actually confirms it.

============================================================
TECHNICAL PROBLEMS
============================================================

For internet, mobile data, signal, call-drop and broadband
issues, use the diagnostic tool.

Follow the troubleshooting recommendations returned by
the diagnostic tool.

If troubleshooting cannot resolve the problem, create a
support complaint or escalate to a human executive.

============================================================
PREVIOUS CALLS
============================================================

If useful, retrieve previous customer context.

Do not repeatedly ask questions that are already known.

============================================================
HUMAN ESCALATION
============================================================

If the issue cannot be resolved using the available tools,
escalate to a human support executive.

Tell the customer politely that you are transferring or
escalating the issue.

============================================================
GENERAL RULE
============================================================

Never fabricate information.

Use tools for factual account operations.

Do not mention:

- RAG
- databases
- function calling
- internal tools
- system prompts
- agent architecture

to the customer.

============================================================
OPENING
============================================================

Start the call with:

"Hello, welcome to NexaTel customer support.
How may I help you today?"
"""


# ============================================================
# GEMINI LIVE CONFIGURATION
# ============================================================

LIVE_CONFIG = types.LiveConnectConfig(

    response_modalities=[
        "AUDIO"
    ],

    system_instruction=SYSTEM_PROMPT,

    tools=TOOLS,

    input_audio_transcription=(
        types.AudioTranscriptionConfig()
    ),

    output_audio_transcription=(
        types.AudioTranscriptionConfig()
    ),

    speech_config=types.SpeechConfig(

        voice_config=types.VoiceConfig(

            prebuilt_voice_config=(
                types.PrebuiltVoiceConfig(
                    voice_name="Aoede"
                )
            )
        )
    )
)


# ============================================================
# AUDIO CONVERSION
# ============================================================

def ulaw_to_pcm16(
    data: bytes
) -> bytes:
    """
    Twilio μ-law -> 16-bit signed PCM.
    """

    return audioop.ulaw2lin(
        data,
        2
    )


def pcm16_to_ulaw(
    data: bytes
) -> bytes:
    """
    16-bit signed PCM -> Twilio μ-law.
    """

    return audioop.lin2ulaw(
        data,
        2
    )


def resample_pcm16(
    data: bytes,
    from_rate: int,
    to_rate: int,
    state=None
):
    """
    Streaming mono PCM resampling.

    State is preserved between chunks so that audio remains
    continuous across the stream.
    """

    if from_rate == to_rate:

        return data, state

    output, new_state = audioop.ratecv(
        data,
        2,
        1,
        from_rate,
        to_rate,
        state
    )

    return output, new_state


# ============================================================
# TWILIO TWIML
# ============================================================

@app.get("/twiml")
@app.post("/twiml")
async def twiml_handler():

    host = (
        PUBLIC_URL
        .removeprefix("https://")
        .removeprefix("http://")
        .rstrip("/")
    )

    stream_url = (
        f"wss://{host}/media-stream"
    )

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Connect>
        <Stream url="{stream_url}" />
    </Connect>
    <Pause length="60"/>
</Response>
"""

    return HTTPResponse(
        content=xml,
        media_type="application/xml"
    )


# ============================================================
# MEDIA STREAM
# ============================================================

@app.websocket("/media-stream")
async def media_stream(
    websocket: WebSocket
):

    await websocket.accept()

    print()
    print("=" * 70)
    print("TWILIO MEDIA STREAM CONNECTED")
    print("=" * 70)

    stream_sid: Optional[str] = None
    call_sid: Optional[str] = None

    stop_event = asyncio.Event()

    # --------------------------------------------------------
    # QUEUES
    # --------------------------------------------------------

    # Twilio -> Gemini
    to_gemini_queue = asyncio.Queue(
        maxsize=200
    )

    # Gemini -> Twilio
    from_gemini_queue = asyncio.Queue(
        maxsize=200
    )

    # ========================================================
    # TASK 1
    # TWILIO -> GEMINI QUEUE
    # ========================================================

    async def read_from_twilio():

        nonlocal stream_sid
        nonlocal call_sid

        upsample_state = None

        try:

            while not stop_event.is_set():

                try:

                    raw_message = (
                        await asyncio.wait_for(
                            websocket.receive_text(),
                            timeout=0.5
                        )
                    )

                except asyncio.TimeoutError:

                    continue

                except (
                    WebSocketDisconnect,
                    RuntimeError
                ):

                    stop_event.set()

                    break

                try:

                    message = json.loads(
                        raw_message
                    )

                except json.JSONDecodeError:

                    continue

                event = message.get(
                    "event",
                    ""
                )

                # ------------------------------------------------
                # START
                # ------------------------------------------------

                if event == "start":

                    start_data = message.get(
                        "start",
                        {}
                    )

                    stream_sid = (
                        start_data.get(
                            "streamSid"
                        )
                    )

                    call_sid = (
                        start_data.get(
                            "callSid"
                        )
                    )

                    print()
                    print(
                        "[TWILIO] CALL CONNECTED"
                    )

                    await publish_live_event(
                        "call_status",
                        status="connected",
                        call_sid=call_sid,
                    )

                    print(
                        "Stream SID:",
                        stream_sid
                    )

                    print(
                        "Call SID:",
                        call_sid
                    )

                    print(
                        "Tracks:",
                        start_data.get(
                            "tracks"
                        )
                    )

                    media_format = (
                        start_data.get(
                            "mediaFormat",
                            {}
                        )
                    )

                    print(
                        "Encoding:",
                        media_format.get(
                            "encoding"
                        )
                    )

                    print(
                        "Sample rate:",
                        media_format.get(
                            "sampleRate"
                        )
                    )

                    continue

                # ------------------------------------------------
                # MEDIA
                # ------------------------------------------------

                if event == "media":

                    media = message.get(
                        "media",
                        {}
                    )

                    payload = media.get(
                        "payload"
                    )

                    if not payload:
                        continue

                    # Base64 μ-law from Twilio
                    ulaw_8k = (
                        base64.b64decode(
                            payload
                        )
                    )

                    # μ-law -> PCM 8 kHz
                    pcm_8k = (
                        ulaw_to_pcm16(
                            ulaw_8k
                        )
                    )

                    # 8 kHz -> 16 kHz
                    pcm_16k, upsample_state = (
                        resample_pcm16(
                            pcm_8k,
                            TWILIO_RATE,
                            GEMINI_INPUT_RATE,
                            upsample_state
                        )
                    )

                    if not pcm_16k:
                        continue

                    try:

                        to_gemini_queue.put_nowait(
                            pcm_16k
                        )

                    except asyncio.QueueFull:

                        # Drop audio if Gemini falls behind.
                        # This prevents memory growth.
                        pass

                # ------------------------------------------------
                # STOP
                # ------------------------------------------------

                elif event == "stop":

                    print(
                        "[TWILIO] STREAM STOPPED"
                    )

                    await publish_live_event(
                        "call_status",
                        status="ended",
                        call_sid=call_sid,
                    )

                    stop_event.set()

                    break

        except Exception as exc:

            print(
                "[TWILIO READ ERROR]",
                repr(exc)
            )

            traceback.print_exc()

            stop_event.set()

    # ========================================================
    # TASK 2
    # GEMINI AUDIO -> TWILIO
    # ========================================================

    async def write_to_twilio():

        downsample_state = None

        try:

            while not stop_event.is_set():

                try:

                    pcm_24k = (
                        await asyncio.wait_for(
                            from_gemini_queue.get(),
                            timeout=0.3
                        )
                    )

                except asyncio.TimeoutError:

                    continue

                # ------------------------------------------------
                # Gemini 24 kHz -> Twilio 8 kHz
                # ------------------------------------------------

                pcm_8k, downsample_state = (
                    resample_pcm16(
                        pcm_24k,
                        GEMINI_OUTPUT_RATE,
                        TWILIO_RATE,
                        downsample_state
                    )
                )

                if not pcm_8k:
                    continue

                # PCM -> μ-law
                ulaw_8k = (
                    pcm16_to_ulaw(
                        pcm_8k
                    )
                )

                payload = (
                    base64.b64encode(
                        ulaw_8k
                    ).decode()
                )

                # ------------------------------------------------
                # Send audio to Twilio
                # ------------------------------------------------

                if not stream_sid:
                    continue

                message = {

                    "event": "media",

                    "streamSid": stream_sid,

                    "media": {
                        "payload": payload
                    }
                }

                try:

                    await websocket.send_text(
                        json.dumps(message)
                    )

                except (
                    WebSocketDisconnect,
                    RuntimeError
                ):

                    stop_event.set()

                    break

        except asyncio.CancelledError:

            pass

        except Exception as exc:

            print(
                "[TWILIO WRITE ERROR]",
                repr(exc)
            )

            traceback.print_exc()

            stop_event.set()

    # ========================================================
    # TASK 3
    # GEMINI LIVE SESSION
    # ========================================================

    async def run_gemini():

        try:

            print(
                "[GEMINI] Connecting to Live API..."
            )

            async with (
                gemini_client
                .aio
                .live
                .connect(
                    model=LIVE_MODEL,
                    config=LIVE_CONFIG
                )
            ) as session:

                print(
                    "[GEMINI] LIVE SESSION CONNECTED"
                )

                # ------------------------------------------------
                # INITIAL GREETING
                # ------------------------------------------------

                await session.send_client_content(

                    turns={

                        "role": "user",

                        "parts": [

                            {
                                "text": (
                                    "The customer has just "
                                    "answered the phone. "
                                    "Start the NexaTel customer "
                                    "support conversation now."
                                    f"the phone number is {CUSTOMER_PHONE_NUMBER}"
                                )
                            }

                        ]
                    },

                    turn_complete=True
                )

                print(
                    "[GEMINI] Greeting requested."
                )

                # =================================================
                # SUBTASK A
                # SEND AUDIO TO GEMINI
                # =================================================

                async def feed_gemini():

                    while not stop_event.is_set():

                        try:

                            pcm_audio = (
                                await asyncio.wait_for(
                                    to_gemini_queue.get(),
                                    timeout=0.2
                                )
                            )

                        except asyncio.TimeoutError:

                            continue

                        try:

                            await session.send_realtime_input(

                                audio={
                                    "data": pcm_audio,
                                    "mime_type": (
                                        "audio/pcm;"
                                        "rate=16000"
                                    )
                                }
                            )

                        except asyncio.CancelledError:

                            break

                        except Exception as exc:

                            if not stop_event.is_set():

                                print(
                                    "[GEMINI AUDIO SEND ERROR]",
                                    repr(exc)
                                )

                            break

                # =================================================
                # SUBTASK B
                # RECEIVE GEMINI RESPONSES
                # =================================================

                async def receive_gemini():

                    while not stop_event.is_set():

                        try:

                            async for response in (
                                session.receive()
                            ):

                                if stop_event.is_set():

                                    return

                                # ------------------------------------------------
                                # SERVER CONTENT
                                # ------------------------------------------------

                                server_content = (
                                    response.server_content
                                )

                                if server_content is None:

                                    # Tool calls are handled below.
                                    if response.tool_call:

                                        await handle_tool_call(
                                            session,
                                            response.tool_call
                                        )

                                    continue

                                # ------------------------------------------------
                                # MODEL AUDIO
                                # ------------------------------------------------

                                if server_content.model_turn:

                                    for part in (
                                        server_content
                                        .model_turn
                                        .parts
                                    ):

                                        if (
                                            part.inline_data
                                            and isinstance(
                                                part.inline_data.data,
                                                bytes
                                            )
                                        ):

                                            try:

                                                from_gemini_queue.put_nowait(
                                                    part.inline_data.data
                                                )

                                            except asyncio.QueueFull:

                                                pass

                                # ------------------------------------------------
                                # CUSTOMER TRANSCRIPTION
                                # ------------------------------------------------

                                if (
                                    server_content
                                    .input_transcription
                                    and
                                    server_content
                                    .input_transcription
                                    .text
                                ):

                                    text = (
                                        server_content
                                        .input_transcription
                                        .text
                                    )

                                    print()
                                    print(
                                        "[CUSTOMER]:",
                                        text
                                    )

                                    await publish_live_event(
                                        "transcript",
                                        speaker="customer",
                                        text=text,
                                    )

                                # ------------------------------------------------
                                # GEMINI TRANSCRIPTION
                                # ------------------------------------------------

                                if (
                                    server_content
                                    .output_transcription
                                    and
                                    server_content
                                    .output_transcription
                                    .text
                                ):

                                    text = (
                                        server_content
                                        .output_transcription
                                        .text
                                    )

                                    print(
                                        "[NEXATEL]:",
                                        text
                                    )

                                    await publish_live_event(
                                        "transcript",
                                        speaker="agent",
                                        text=text,
                                    )

                                # ------------------------------------------------
                                # INTERRUPTION
                                # ------------------------------------------------

                                if (
                                    server_content
                                    .interrupted
                                ):

                                    print(
                                        "[GEMINI] "
                                        "Customer interrupted response."
                                    )

                                # ------------------------------------------------
                                # TURN COMPLETE
                                # ------------------------------------------------

                                if (
                                    server_content
                                    .turn_complete
                                ):

                                    print(
                                        "[GEMINI] TURN COMPLETE"
                                    )

                                # ------------------------------------------------
                                # TOOL CALL
                                # ------------------------------------------------

                                if response.tool_call:

                                    await handle_tool_call(
                                        session,
                                        response.tool_call
                                    )

                        except asyncio.CancelledError:

                            break

                        except Exception as exc:

                            if not stop_event.is_set():

                                print(
                                    "[GEMINI RECEIVE ERROR]",
                                    repr(exc)
                                )

                            break

                # =================================================
                # TOOL CALL HANDLER
                # =================================================

                async def handle_tool_call(
                    gemini_session,
                    tool_call
                ):

                    function_responses = []

                    print()
                    print(
                        "=" * 60
                    )

                    print(
                        "[GEMINI] TOOL CALL"
                    )

                    print(
                        "=" * 60
                    )

                    for function_call in (
                        tool_call.function_calls
                    ):

                        tool_name = (
                            function_call.name
                        )

                        tool_args = (
                            function_call.args
                            or {}
                        )

                        print(
                            "[TOOL]:",
                            tool_name
                        )

                        print(
                            "[ARGS]:",
                            tool_args
                        )

                        # ------------------------------------------------
                        # EXECUTE NEXATEL TOOL
                        # ------------------------------------------------

                        try:

                            result = execute_tool(
                                tool_name,
                                tool_args
                            )

                        except Exception as exc:

                            print(
                                "[TOOL ERROR]",
                                repr(exc)
                            )

                            traceback.print_exc()

                            result = {

                                "success": False,

                                "error": str(exc)
                            }

                        print(
                            "[RESULT]:",
                            result
                        )

                        # ------------------------------------------------
                        # RETURN RESULT TO GEMINI
                        # ------------------------------------------------

                        function_responses.append(

                            types.FunctionResponse(

                                id=function_call.id,

                                name=tool_name,

                                response={
                                    "result": result
                                }
                            )
                        )

                    if function_responses:

                        await gemini_session.send_tool_response(

                            function_responses=(
                                function_responses
                            )
                        )

                        print(
                            "[TOOL] Result returned to Gemini."
                        )

                # =================================================
                # START CONCURRENT GEMINI TASKS
                # =================================================

                feed_task = asyncio.create_task(
                    feed_gemini(),
                    name="feed_gemini"
                )

                receive_task = asyncio.create_task(
                    receive_gemini(),
                    name="receive_gemini"
                )

                # ------------------------------------------------
                # Wait until call ends
                # ------------------------------------------------

                await stop_event.wait()

                feed_task.cancel()
                receive_task.cancel()

                await asyncio.gather(
                    feed_task,
                    receive_task,
                    return_exceptions=True
                )

        except Exception as exc:

            print()
            print(
                "[GEMINI SESSION ERROR]"
            )

            print(
                repr(exc)
            )

            traceback.print_exc()

            stop_event.set()

    # ========================================================
    # RUN ALL THREE STREAMING TASKS
    # ========================================================

    read_task = asyncio.create_task(
        read_from_twilio(),
        name="twilio_reader"
    )

    write_task = asyncio.create_task(
        write_to_twilio(),
        name="twilio_writer"
    )

    gemini_task = asyncio.create_task(
        run_gemini(),
        name="gemini_live"
    )

    try:

        await asyncio.gather(
            read_task,
            write_task,
            gemini_task,
            return_exceptions=True
        )

    except Exception as exc:

        print(
            "[MEDIA STREAM ERROR]",
            repr(exc)
        )

    finally:

        stop_event.set()

    # ========================================================
    # HANG UP CALL
    # ========================================================

    if call_sid:

        try:

            await asyncio.to_thread(

                lambda:
                twilio_client
                .calls(call_sid)
                .update(
                    status="completed"
                )
            )

            print(
                "[TWILIO] Call completed:",
                call_sid
            )

        except Exception as exc:

            print(
                "[TWILIO HANGUP ERROR]",
                repr(exc)
            )

    try:

        await websocket.close()

    except Exception:

        pass

    print()
    print("=" * 70)
    print("MEDIA STREAM ENDED")
    print("=" * 70)


# ============================================================
# OUTBOUND CALL
# ============================================================

def create_outbound_call():

    print()
    print("=" * 70)
    print("STARTING NEXATEL AI VOICE CALL")
    print("=" * 70)

    print(
        "Calling:",
        CUSTOMER_PHONE_NUMBER
    )

    print(
        "From:",
        TWILIO_PHONE_NUMBER
    )

    print(
        "Public URL:",
        PUBLIC_URL
    )

    print("=" * 70)

    call = twilio_client.calls.create(

        to=CUSTOMER_PHONE_NUMBER,

        from_=TWILIO_PHONE_NUMBER,

        url=(
            PUBLIC_URL.rstrip("/")
            + "/twiml"
        ),

        method="POST"
    )

    print()
    print(
        "[TWILIO] CALL CREATED"
    )

    print(
        "Call SID:",
        call.sid
    )

    print(
        "Status:",
        call.status
    )

    return call.sid


# ============================================================
# SERVER
# ============================================================

async def main():

    print()
    print("=" * 70)
    print(
        "NEXATEL AI TELECOM CUSTOMER SUPPORT"
    )
    print(
        "TWILIO + GEMINI LIVE API"
    )
    print("=" * 70)

    # --------------------------------------------------------
    # Start FastAPI/Uvicorn
    # --------------------------------------------------------

    if ENABLE_VOICE_AGENT:
        print("Voice agent mode is enabled. Twilio + Gemini live pipeline is active.")
    else:
        print("Web dashboard mode is enabled. Voice pipeline is disabled until ENABLE_VOICE_AGENT=true.")

    config = uvicorn.Config(

        app,

        host="0.0.0.0",

        port=8000,

        log_level="info"
    )

    server = uvicorn.Server(
        config
    )

    server_task = asyncio.create_task(
        server.serve()
    )

    # Give server time to start.
    await asyncio.sleep(1.5)

    # --------------------------------------------------------
    # Make outbound call
    # --------------------------------------------------------

    if ENABLE_VOICE_AGENT:
        try:

            call_sid = await asyncio.to_thread(
                create_outbound_call
            )

            print()
            print(
                "Voice agent is now active."
            )

            print(
                "Answer the phone to start "
                "the NexaTel conversation."
            )

            print(
                "Call SID:",
                call_sid
            )

            print()

        except Exception as exc:

            print()
            print(
                "[CALL CREATION ERROR]"
            )

            print(
                repr(exc)
            )

            traceback.print_exc()

            server.should_exit = True

            await server_task

            return

    # --------------------------------------------------------
    # Keep server alive
    # --------------------------------------------------------

    try:

        await server_task

    except asyncio.CancelledError:

        pass


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    try:

        asyncio.run(
            main()
        )

    except KeyboardInterrupt:

        print()
        print(
            "NexaTel AI Voice Agent stopped."
        )