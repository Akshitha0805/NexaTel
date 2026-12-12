# NexaTel AI Customer Support Voice Agent

This project extends the working Gemini 3.1 Flash Live voice-to-voice baseline.

Implemented now:
1. Voice-to-voice interaction
2. RAG knowledge retrieval
3. Intent routing
4. Telecom tool calling
5. authentication simulation
6. Telecom diagnostics
7. Previous-call context
8. Human escalation
9. Knowledge-base updating

Intentionally postponed:
- Phase 9 hallucination/response verification

## Setup

```bash
pip install -r requirements.txt
```

Set the API key:

Linux/macOS:
```bash
export GEMINI_API_KEY="YOUR_KEY"
```

Windows PowerShell:
```powershell
$env:GEMINI_API_KEY="YOUR_KEY"
```

Build the knowledge base:

```bash
python build_knowledge_base.py
```

Initialize the fictional customer database:

```bash
python init_database.py
```

Run:

```bash
python main.py
```

The current project keeps the original PyAudio -> Gemini Live -> PyAudio
pipeline and adds synchronous Live API function calling around it.
