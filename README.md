# NexaTel AI Customer Support Voice Agent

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
