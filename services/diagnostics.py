def run_diagnostic(issue, customer=None):
    issue = issue.lower().strip()

    if "internet" in issue or "data" in issue:
        checks = [
            "Confirm mobile data is enabled.",
            "Check whether the active plan is valid.",
            "Check remaining data balance.",
            "Toggle airplane mode for 10 seconds.",
            "Restart the device.",
            "Check network mode and SIM selection."
        ]
        if customer and customer.get("data_remaining_gb", 0) <= 0:
            return {
                "issue": "mobile_data_not_working",
                "probable_cause": "data_exhausted",
                "checks": checks,
                "recommended_action": "Customer has no remaining data. Offer an eligible data add-on.",
                "resolved": False
            }
        return {
            "issue": "mobile_data_problem",
            "probable_cause": "requires_basic_troubleshooting",
            "checks": checks,
            "recommended_action": "Perform the listed troubleshooting steps. Escalate if unresolved.",
            "resolved": False
        }

    if "signal" in issue or "call drop" in issue or "calls" in issue:
        return {
            "issue": "network_or_voice_problem",
            "probable_cause": "network_or_device_related",
            "checks": [
                "Toggle airplane mode.",
                "Restart the device.",
                "Check network mode.",
                "Check SIM placement.",
                "Check whether the issue occurs in multiple locations."
            ],
            "recommended_action": "If the issue continues, create a network complaint.",
            "resolved": False
        }

    if "broadband" in issue or "wifi" in issue or "router" in issue:
        return {
            "issue": "broadband_problem",
            "probable_cause": "router_or_connection_related",
            "checks": [
                "Check router power.",
                "Check WAN/internet indicator.",
                "Restart router.",
                "Check cables.",
                "Check whether all devices are affected."
            ],
            "recommended_action": "Escalate if broadband remains unavailable.",
            "resolved": False
        }

    return {
        "issue": "unknown",
        "probable_cause": "insufficient_information",
        "checks": [],
        "recommended_action": "Ask the customer for more details before diagnosing.",
        "resolved": False
    }
