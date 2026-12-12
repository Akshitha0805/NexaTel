from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
data = ROOT / "data"

for filename, default in [
    ("customers.json", []),
    ("recharges.json", []),
    ("complaints.json", []),
    ("conversation_history.json", []),
]:
    path = data / filename
    if not path.exists():
        path.write_text(
            json.dumps(default, indent=2),
            encoding="utf-8"
        )

print("Customer/support data files initialized.")
print("Demo customers are stored in data/customers.json.")
