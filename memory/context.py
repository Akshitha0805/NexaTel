import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "data" / "conversation_history.json"

def _load():
    if not FILE.exists():
        return []
    return json.loads(FILE.read_text(encoding="utf-8"))

def _save(data):
    FILE.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8"
    )

def get_history(customer_id, limit=5):
    rows = [
        x for x in _load()
        if x["customer_id"] == customer_id
    ]
    return rows[-limit:]

def save_interaction(customer_id, summary, intent, outcome="UNKNOWN"):
    data = _load()

    data.append({
        "customer_id": customer_id,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "intent": intent,
        "summary": summary,
        "outcome": outcome
    })

    _save(data)
