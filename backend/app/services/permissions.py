
ALLOWED_TOOLS = {
    "fetch_failed_transactions",
    "analyze_failure_reasons",
    "compare_transactions",
    "generate_report",
}


def validate_plan(plan: dict) -> dict:
    errors = []

    for step in plan.get("steps", []):
        tool = step.get("tool")

        if tool not in ALLOWED_TOOLS:
            errors.append(f"Unauthorized operation: {tool}")

    if errors:
        return {
            "allowed": False,
            "errors": errors
        }

    return {
        "allowed": True,
        "errors": []
    }
