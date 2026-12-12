from rag.tools import search_knowledge_base

from services.database import (
    get_customer_by_mobile,
    get_customer,
    check_recharge,
    get_complaints,
    create_complaint,
)

from services.diagnostics import run_diagnostic

from memory.context import get_history


# =========================================================
# AUTHENTICATED CUSTOMERS
# =========================================================

AUTHENTICATED = set()


# =========================================================
# TOOL DISPATCHER
# =========================================================

def execute_tool(tool_name, args):
    """
    Executes a tool requested by Gemini Live.
    """

    if args is None:
        args = {}

    # -----------------------------------------------------
    # 1. KNOWLEDGE BASE / RAG
    # -----------------------------------------------------

    if tool_name == "search_knowledge_base":

        query = args.get("query", "")
        top_k = args.get("top_k", 3)

        return search_knowledge_base(
            query=query,
            top_k=top_k
        )

    # -----------------------------------------------------
    # 2. CUSTOMER AUTHENTICATION
    # -----------------------------------------------------

    elif tool_name == "authenticate_customer":

        mobile_number = args.get("mobile_number")

        if not mobile_number:
            return {
                "success": False,
                "message": "Mobile number is required."
            }

        customer = get_customer_by_mobile(
            mobile_number
        )

        if not customer:
            return {
                "success": False,
                "authenticated": False,
                "message": "No NexaTel customer found with this mobile number."
            }

        customer_id = customer["customer_id"]

        AUTHENTICATED.add(customer_id)

        return {
            "success": True,
            "authenticated": True,
            "customer_id": customer_id,
            "message": "Customer authenticated successfully."
        }

    # -----------------------------------------------------
    # 3. CUSTOMER PROFILE
    # -----------------------------------------------------

    elif tool_name == "customer_profile":

        mobile_number = args.get("mobile_number")

        customer = get_customer_by_mobile(
            mobile_number
        )

        if not customer:
            return {
                "success": False,
                "message": "Customer not found."
            }

        customer_id = customer["customer_id"]

        if customer_id not in AUTHENTICATED:
            return {
                "success": False,
                "message": "Customer must be authenticated first."
            }

        return {
            "success": True,
            "customer": customer
        }

    # -----------------------------------------------------
    # 4. RECHARGE STATUS
    # -----------------------------------------------------

    elif tool_name == "recharge_status":

        mobile_number = args.get("mobile_number")
        transaction_id = args.get("transaction_id")

        customer = get_customer_by_mobile(
            mobile_number
        )

        if not customer:
            return {
                "success": False,
                "message": "Customer not found."
            }

        customer_id = customer["customer_id"]

        if customer_id not in AUTHENTICATED:
            return {
                "success": False,
                "message": "Customer must be authenticated first."
            }

        results = check_recharge(
            customer_id,
            transaction_id
        )

        return {
            "success": True,
            "transactions": results
        }

    # -----------------------------------------------------
    # 5. COMPLAINT STATUS
    # -----------------------------------------------------

    elif tool_name == "complaint_status":

        mobile_number = args.get("mobile_number")

        customer = get_customer_by_mobile(
            mobile_number
        )

        if not customer:
            return {
                "success": False,
                "message": "Customer not found."
            }

        customer_id = customer["customer_id"]

        if customer_id not in AUTHENTICATED:
            return {
                "success": False,
                "message": "Customer must be authenticated first."
            }

        complaints = get_complaints(
            customer_id
        )

        return {
            "success": True,
            "complaints": complaints
        }

    # -----------------------------------------------------
    # 6. CREATE SUPPORT COMPLAINT
    # -----------------------------------------------------

    elif tool_name == "create_support_complaint":

        mobile_number = args.get("mobile_number")
        category = args.get(
            "category",
            "GENERAL"
        )
        description = args.get(
            "description",
            ""
        )
        priority = args.get(
            "priority",
            "MEDIUM"
        )

        customer = get_customer_by_mobile(
            mobile_number
        )

        if not customer:
            return {
                "success": False,
                "message": "Customer not found."
            }

        customer_id = customer["customer_id"]

        if customer_id not in AUTHENTICATED:
            return {
                "success": False,
                "message": "Customer must be authenticated first."
            }

        complaint = create_complaint(
            customer_id=customer_id,
            category=category,
            description=description,
            priority=priority
        )

        return {
            "success": True,
            "complaint": complaint
        }

    # -----------------------------------------------------
    # 7. TELECOM DIAGNOSTICS
    # -----------------------------------------------------

    elif tool_name == "diagnostic":

        issue = args.get(
            "issue",
            args.get(
                "symptoms",
                ""
            )
        )

        mobile_number = args.get(
            "mobile_number"
        )

        customer = None

        if mobile_number:

            customer = get_customer_by_mobile(
                mobile_number
            )

            if customer:

                customer_id = customer[
                    "customer_id"
                ]

                if customer_id not in AUTHENTICATED:
                    customer = None

        return run_diagnostic(
            issue=issue,
            customer=customer
        )

    # -----------------------------------------------------
    # 8. PREVIOUS CONVERSATION CONTEXT
    # -----------------------------------------------------

    elif tool_name == "previous_context":

        mobile_number = args.get(
            "mobile_number"
        )

        customer = get_customer_by_mobile(
            mobile_number
        )

        if not customer:
            return {
                "success": False,
                "message": "Customer not found."
            }

        customer_id = customer[
            "customer_id"
        ]

        if customer_id not in AUTHENTICATED:
            return {
                "success": False,
                "message": "Customer must be authenticated first."
            }

        history = get_history(
            customer_id
        )

        return {
            "success": True,
            "history": history
        }

    # -----------------------------------------------------
    # 9. HUMAN ESCALATION
    # -----------------------------------------------------

    elif tool_name == "escalate_to_human":

        mobile_number = args.get(
            "mobile_number"
        )

        reason = args.get(
            "reason",
            "Customer requires human assistance."
        )

        customer = get_customer_by_mobile(
            mobile_number
        )

        if not customer:
            return {
                "success": False,
                "message": "Customer not found."
            }

        customer_id = customer[
            "customer_id"
        ]

        if customer_id not in AUTHENTICATED:
            return {
                "success": False,
                "message": "Customer must be authenticated first."
            }

        complaint = create_complaint(
            customer_id=customer_id,
            category="HUMAN_ESCALATION",
            description=reason,
            priority="HIGH"
        )

        return {
            "success": True,
            "escalated": True,
            "complaint": complaint,
            "message": (
                "The issue has been escalated to a human "
                "support agent."
            )
        }

    # -----------------------------------------------------
    # UNKNOWN TOOL
    # -----------------------------------------------------

    return {
        "success": False,
        "error": f"Unknown tool: {tool_name}"
    }