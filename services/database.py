import json
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parent.parent / "data"

def _load(name):
    path = BASE / name
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))

def _save(name, data):
    (BASE / name).write_text(
        json.dumps(data, indent=2),
        encoding="utf-8"
    )

def get_customer_by_mobile(mobile_number):
    for c in _load("customers.json"):
        if c["mobile_number"] == mobile_number:
            return c
    return None

def get_customer(customer_id):
    for c in _load("customers.json"):
        if c["customer_id"] == customer_id:
            return c
    return None

def check_recharge(customer_id, transaction_id=None):
    matches = [
        r for r in _load("recharges.json")
        if r["customer_id"] == customer_id
    ]
    if transaction_id:
        matches = [r for r in matches if r["transaction_id"] == transaction_id]
    return matches

def get_complaints(customer_id):
    return [
        c for c in _load("complaints.json")
        if c["customer_id"] == customer_id
    ]

def create_complaint(customer_id, category, description, priority="MEDIUM"):
    complaints = _load("complaints.json")
    complaint_id = f"NT-{len(complaints)+1001}"
    item = {
        "complaint_id": complaint_id,
        "customer_id": customer_id,
        "category": category,
        "description": description,
        "priority": priority,
        "status": "OPEN",
        "created_at": datetime.now().isoformat(timespec="seconds")
    }
    complaints.append(item)
    _save("complaints.json", complaints)
    return item
