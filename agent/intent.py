INTENTS = {
    "network": ["no signal", "weak signal", "call drop", "calls dropping", "poor voice"],
    "mobile_data": ["internet", "mobile data", "slow data", "data not working", "5g"],
    "recharge": ["recharge", "recharged", "recharge credited", "recharge failed"],
    "billing": ["bill", "billing", "charged", "charge", "payment", "refund"],
    "plans": ["plan", "prepaid", "postpaid", "data plan", "pack"],
    "sim": ["sim", "esim", "replacement", "activate sim", "block sim"],
    "broadband": ["broadband", "wifi", "fiber", "router"],
    "roaming": ["roaming", "international"],
    "mnp": ["port", "porting", "mnp", "upc"],
    "vas": ["caller tune", "subscription", "vas", "premium service"],
    "complaint": ["complaint", "ticket", "case", "status"],
}

def classify_intent(text):
    lowered = text.lower()
    scores = {}
    for intent, keywords in INTENTS.items():
        scores[intent] = sum(1 for k in keywords if k in lowered)

    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "general"
    return best
