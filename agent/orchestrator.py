import json

from rag.tools import search_knowledge_base
from services.tools import (
    authenticate_customer,
    customer_profile,
    recharge_status,
    complaint_status,
    create_support_complaint,
    diagnostic,
    previous_context,
    escalate_to_human,
)

FUNCTIONS = {
    "search_knowledge_base": search_knowledge_base,
    "authenticate_customer": authenticate_customer,
    "customer_profile": customer_profile,
    "recharge_status": recharge_status,
    "complaint_status": complaint_status,
    "create_support_complaint": create_support_complaint,
    "diagnostic": diagnostic,
    "previous_context": previous_context,
    "escalate_to_human": escalate_to_human,
}

def execute_tool(name, args):
    if name not in FUNCTIONS:
        return {"error": f"Unknown tool: {name}"}

    try:
        result = FUNCTIONS[name](**args)
        return result
    except Exception as exc:
        return {
            "error": f"Tool execution failed: {type(exc).__name__}: {exc}"
        }
