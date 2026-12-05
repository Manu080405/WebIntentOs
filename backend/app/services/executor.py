
from collections import Counter
from datetime import date, datetime, timedelta
from typing import Any, Callable

from app.services.tool_registry import (
    TOOL_REGISTRY,
    get_tool_metadata,
    validate_tool_parameters,
)


# ======================================================
# SYNTHETIC PAYMENT DATA
# ======================================================

def get_demo_transactions() -> list[dict[str, Any]]:
    """
    Generate demonstration transactions relative to the current date.

    This avoids stale dates when the application remains running
    across midnight.
    """
    today = date.today()
    yesterday = today - timedelta(days=1)

    return [
        {
            "id": "TXN001",
            "date": today,
            "status": "failed",
            "reason": "Insufficient Funds",
            "amount": 1200,
        },
        {
            "id": "TXN002",
            "date": today,
            "status": "failed",
            "reason": "Gateway Timeout",
            "amount": 2500,
        },
        {
            "id": "TXN003",
            "date": today,
            "status": "failed",
            "reason": "Insufficient Funds",
            "amount": 800,
        },
        {
            "id": "TXN004",
            "date": today,
            "status": "success",
            "reason": None,
            "amount": 3000,
        },
        {
            "id": "TXN005",
            "date": today,
            "status": "failed",
            "reason": "Bank Declined",
            "amount": 1500,
        },
        {
            "id": "TXN006",
            "date": yesterday,
            "status": "failed",
            "reason": "Gateway Timeout",
            "amount": 900,
        },
        {
            "id": "TXN007",
            "date": yesterday,
            "status": "failed",
            "reason": "Bank Declined",
            "amount": 1800,
        },
        {
            "id": "TXN008",
            "date": yesterday,
            "status": "success",
            "reason": None,
            "amount": 2200,
        },
    ]


def parse_date(value: Any, parameter_name: str) -> date:
    if isinstance(value, datetime):
        raise ValueError(f"{parameter_name} must be a date, not a datetime")

    if isinstance(value, date):
        return value

    if not isinstance(value, str):
        raise ValueError(
            f"{parameter_name} must be an ISO date string (YYYY-MM-DD)"
        )

    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(
            f"Invalid {parameter_name}. Expected YYYY-MM-DD."
        )


def validate_parameters(
    parameters: dict | None,
    allowed_parameters: set[str],
) -> dict:
    """
    Compatibility helper for existing code that validates parameter names.

    New execution paths should use validate_tool_parameters().
    """
    if parameters is None:
        return {}

    if not isinstance(parameters, dict):
        raise ValueError("Operation parameters must be an object")

    unknown = set(parameters) - allowed_parameters

    if unknown:
        raise ValueError(
            f"Unsupported parameters: {', '.join(sorted(unknown))}"
        )

    return parameters


# ======================================================
# DATA ACCESS
# ======================================================

def get_transactions(target_date: date) -> list[dict[str, Any]]:
    return [
        transaction
        for transaction in get_demo_transactions()
        if transaction["date"] == target_date
    ]


def serialize_transaction(transaction: dict) -> dict:
    return {
        **transaction,
        "date": transaction["date"].isoformat(),
    }


# ======================================================
# OPERATION 1: FETCH FAILED TRANSACTIONS
# ======================================================

def fetch_failed_transactions(
    target_date: date | None = None,
) -> dict:
    target_date = target_date or date.today()

    records = [
        transaction
        for transaction in get_transactions(target_date)
        if transaction["status"] == "failed"
    ]

    return {
        "date": target_date.isoformat(),
        "count": len(records),
        "failed_amount": sum(
            transaction["amount"] for transaction in records
        ),
        "transactions": [
            serialize_transaction(transaction)
            for transaction in records
        ],
    }


# ======================================================
# OPERATION 2: ANALYZE FAILURE REASONS
# ======================================================

def analyze_failure_reasons(
    target_date: date | None = None,
) -> dict:
    target_date = target_date or date.today()

    records = [
        transaction
        for transaction in get_transactions(target_date)
        if transaction["status"] == "failed"
    ]

    reasons = Counter(
        transaction["reason"]
        for transaction in records
    )

    return {
        "date": target_date.isoformat(),
        "total_failures": len(records),
        "failed_amount": sum(
            transaction["amount"] for transaction in records
        ),
        "failure_reasons": dict(reasons),
        "top_reasons": [
            {
                "reason": reason,
                "count": count,
            }
            for reason, count in reasons.most_common(3)
        ],
    }


# ======================================================
# OPERATION 3: COMPARE TRANSACTIONS
# ======================================================

def compare_transactions(
    target_date: date | None = None,
    comparison_date: date | None = None,
) -> dict:
    target_date = target_date or date.today()

    comparison_date = (
        comparison_date
        or target_date - timedelta(days=1)
    )

    target_records = get_transactions(target_date)
    comparison_records = get_transactions(comparison_date)

    target_failed = [
        transaction
        for transaction in target_records
        if transaction["status"] == "failed"
    ]

    comparison_failed = [
        transaction
        for transaction in comparison_records
        if transaction["status"] == "failed"
    ]

    target_count = len(target_failed)
    comparison_count = len(comparison_failed)

    change = target_count - comparison_count

    percentage_change = (
        round(change / comparison_count * 100, 2)
        if comparison_count
        else None
    )

    target_rate = (
        round(target_count / len(target_records) * 100, 2)
        if target_records
        else 0
    )

    comparison_rate = (
        round(
            len(comparison_failed) / len(comparison_records) * 100,
            2,
        )
        if comparison_records
        else 0
    )

    return {
        "target_date": target_date.isoformat(),
        "comparison_date": comparison_date.isoformat(),
        "today_failures": target_count,
        "yesterday_failures": comparison_count,
        "change": change,
        "percentage_change": percentage_change,
        "today_failure_rate": target_rate,
        "yesterday_failure_rate": comparison_rate,
        "today_failed_amount": sum(
            transaction["amount"] for transaction in target_failed
        ),
        "yesterday_failed_amount": sum(
            transaction["amount"] for transaction in comparison_failed
        ),
    }


# ======================================================
# OPERATION 4: GENERATE REPORT
# ======================================================

def generate_report(
    target_date: date | None = None,
    comparison_date: date | None = None,
) -> dict:
    target_date = target_date or date.today()

    comparison_date = (
        comparison_date
        or target_date - timedelta(days=1)
    )

    analysis = analyze_failure_reasons(target_date)

    comparison = compare_transactions(
        target_date,
        comparison_date,
    )

    return {
        "title": "Payment Failure Investigation Report",
        "generated_on": date.today().isoformat(),
        "summary": {
            "total_failures": analysis["total_failures"],
            "failed_amount": analysis["failed_amount"],
            "top_failure_reason": (
                analysis["top_reasons"][0]["reason"]
                if analysis["top_reasons"]
                else None
            ),
            "failure_change_percentage": comparison["percentage_change"],
        },
        "analysis": analysis,
        "comparison": comparison,
    }


# ======================================================
# TOOL HANDLERS
# ======================================================

TOOL_HANDLERS: dict[str, Callable[..., Any]] = {
    "fetch_failed_transactions": fetch_failed_transactions,
    "analyze_failure_reasons": analyze_failure_reasons,
    "compare_transactions": compare_transactions,
    "generate_report": generate_report,
}


# ======================================================
# EXECUTION INTERFACE
# ======================================================

def execute_tool(
    tool_name: str,
    parameters: dict | None = None,
) -> Any:

    # Registry check: the tool must be registered.
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown or unauthorized tool: {tool_name}")

    # Implementation check: registered tools must have a handler.
    handler = TOOL_HANDLERS.get(tool_name)

    if handler is None:
        raise RuntimeError(
            f"Registered tool has no implementation: {tool_name}"
        )

    # Validate parameter names and types against the central schema.
    validated_parameters = validate_tool_parameters(
        tool_name,
        parameters,
    )

    # Convert validated date strings into Python date objects.
    parsed_parameters = {}

    for key, value in validated_parameters.items():
        if value is None:
            continue

        if TOOL_REGISTRY[tool_name]["parameters"][key]["type"] == "date":
            parsed_parameters[key] = parse_date(value, key)
        else:
            parsed_parameters[key] = value

    return handler(**parsed_parameters)
