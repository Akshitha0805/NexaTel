from google.genai import types


# =========================================================
# NEXATEL TOOL DEFINITIONS
# =========================================================

TOOLS = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="search_knowledge_base",
                description=(
                    "Search the NexaTel knowledge base for plans, "
                    "policies, FAQs, procedures, pricing and company "
                    "information."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "query": types.Schema(
                            type="STRING",
                            description="The customer's question."
                        ),
                        "top_k": types.Schema(
                            type="INTEGER",
                            description="Number of knowledge-base results to return."
                        ),
                    },
                    required=["query"],
                ),
            ),

            types.FunctionDeclaration(
                name="authenticate_customer",
                description=(
                    "Authenticate a NexaTel customer using their "
                    "registered mobile number."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "mobile_number": types.Schema(
                            type="STRING",
                            description="Customer's registered mobile number."
                        ),
                    },
                    required=["mobile_number"],
                ),
            ),

            types.FunctionDeclaration(
                name="customer_profile",
                description=(
                    "Retrieve the authenticated customer's account "
                    "profile, plan and service information."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "mobile_number": types.Schema(
                            type="STRING",
                            description="Customer's mobile number."
                        ),
                    },
                    required=["mobile_number"],
                ),
            ),

            types.FunctionDeclaration(
                name="recharge_status",
                description=(
                    "Check the status of a customer's recharge "
                    "transaction."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "transaction_id": types.Schema(
                            type="STRING",
                            description="Recharge transaction ID."
                        ),
                    },
                    required=["transaction_id"],
                ),
            ),

            types.FunctionDeclaration(
                name="complaint_status",
                description=(
                    "Check the status of an existing customer complaint."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "complaint_id": types.Schema(
                            type="STRING",
                            description="Complaint ID."
                        ),
                    },
                    required=["complaint_id"],
                ),
            ),

            types.FunctionDeclaration(
                name="create_support_complaint",
                description=(
                    "Create a new NexaTel customer support complaint "
                    "when the issue cannot be resolved immediately."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "mobile_number": types.Schema(
                            type="STRING",
                            description="Customer's mobile number."
                        ),
                        "category": types.Schema(
                            type="STRING",
                            description=(
                                "Complaint category such as network, "
                                "billing, recharge, SIM, broadband, "
                                "or account."
                            ),
                        ),
                        "description": types.Schema(
                            type="STRING",
                            description="Description of the customer's issue."
                        ),
                        "priority": types.Schema(
                            type="STRING",
                            description="Priority: LOW, MEDIUM or HIGH."
                        ),
                    },
                    required=[
                        "mobile_number",
                        "category",
                        "description",
                    ],
                ),
            ),

            types.FunctionDeclaration(
                name="diagnostic",
                description=(
                    "Run NexaTel technical diagnostics for network, "
                    "mobile data, SIM, 5G or broadband problems."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "issue": types.Schema(
                            type="STRING",
                            description=(
                                "Complete description of the customer's "
                                "technical problem."
                            ),
                        ),
                        "mobile_number": types.Schema(
                            type="STRING",
                            description=(
                                "Customer's mobile number if relevant."
                            ),
                        ),
                    },
                    required=["issue"],
                ),
            ),

            types.FunctionDeclaration(
                name="previous_context",
                description=(
                    "Retrieve relevant previous customer support "
                    "conversation context."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "mobile_number": types.Schema(
                            type="STRING",
                            description="Customer's mobile number."
                        ),
                    },
                    required=["mobile_number"],
                ),
            ),

            types.FunctionDeclaration(
                name="escalate_to_human",
                description=(
                    "Escalate the customer's issue to a human "
                    "NexaTel support agent."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "mobile_number": types.Schema(
                            type="STRING",
                            description="Customer's mobile number."
                        ),
                        "reason": types.Schema(
                            type="STRING",
                            description="Reason for human escalation."
                        ),
                    },
                    required=[
                        "mobile_number",
                        "reason",
                    ],
                ),
            ),
        ]
    )
]