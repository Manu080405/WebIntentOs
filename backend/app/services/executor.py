
from collections import Counter
from datetime import date, timedelta
from typing import Any, Callable


# ======================================================
# SYNTHETIC PAYMENT DATA
# ======================================================

# Hackathon demonstration data.
# Dates are calculated relative to the current date.

TODAY = date.today()
YESTERDAY = TODAY - timedelta(days=1)

TRANSACTIONS = [
    {
        "id": "TXN001",
        "date": TODAY,
        "status": "failed",
        "reason": "Insufficient Funds",
        "amount": 1200
    },
    {
        "id": "TXN002",
        "date": TODAY,
        "status": "failed",
        "reason": "Gateway Timeout",
        "amount": 2500
    },
    {
        "id": "TXN003",
        "date": TODAY,
        "status": "failed",
        "reason": "Insufficient Funds",
        "amount": 800
    },
    {
        "id": "TXN004",
        "date": TODAY,
        "status": "success",
        "reason": None,
        "amount": 3000
    },
    {
        "id": "TXN005",
        "date": TODAY,
        "status": "failed",
        "reason": "Bank Declined",
        "amount": 1500
    },
    {
        "id": "TXN006",
        "date": YESTERDAY,
        "status": "failed",
        "reason": "Gateway Timeout",
        "amount": 900
    },
    {
        "id": "TXN007",
        "date": YESTERDAY,
        "status": "failed",
        "reason": "Bank Declined",
        "amount": 1800
    },
    {
        "id": "TXN008",
        "date": YESTERDAY,
        "status": "success",
        "reason": None,
        "amount": 2200
    },
]


# ======================================================
# PARAMETER VALIDATION
# ======================================================

def parse_date(value: Any, parameter_name: str) -> date:
    if isinstance(value, date):
        return value

    if not isinstance(value, str):
        raise ValueError(
            f"{parameter_name} must be an ISO date string (YYYY-MM-DD)"
        )

    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(
            f"Invalid {parameter_name}. Expected YYYY-MM-DD."
        )


def validate_parameters(
    parameters: dict | None,
    allowed_parameters: set[str]
) -> dict:
    if parameters is None:
        return {}

    if not isinstance(parameters, dict):
        raise ValueError("Operation parameters must be an object")

    unknown = set(parameters.keys()) - allowed_parameters

    if unknown:
        raise ValueError(
            f"Unsupported parameters: {', '.join(sorted(unknown))}"
        )

    return parameters


# ======================================================
# DATA ACCESS
# ======================================================

def get_transactions(target_date: date):
    return [
        transaction
        for transaction in TRANSACTIONS
        if transaction["date"] == target_date
    ]


def serialize_transaction(transaction: dict) -> dict:
    return {
        **transaction,
        "date": transaction["date"].isoformat()
    }


# ======================================================
# OPERATION 1: FETCH FAILED TRANSACTIONS
# ======================================================

def fetch_failed_transactions(
    target_date: date | None = None
):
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
        ]
    }


# ======================================================
# OPERATION 2: ANALYZE FAILURE REASONS
# ======================================================

def analyze_failure_reasons(
    target_date: date | None = None
):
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
                "count": count
            }
            for reason, count in reasons.most_common(3)
        ]
    }


# ======================================================
# OPERATION 3: COMPARE TRANSACTIONS
# ======================================================

def compare_transactions(
    target_date: date | None = None,
    comparison_date: date | None = None
):
    target_date = target_date or date.today()

    comparison_date = (
        comparison_date
        or target_date - timedelta(days=1)
    )

    today_records = get_transactions(target_date)
    comparison_records = get_transactions(comparison_date)

    today_failed = [
        transaction
        for transaction in today_records
        if transaction["status"] == "failed"
    ]

    comparison_failed = [
        transaction
        for transaction in comparison_records
        if transaction["status"] == "failed"
    ]

    today_count = len(today_failed)
    comparison_count = len(comparison_failed)

    change = today_count - comparison_count

    percentage_change = (
        round(change / comparison_count * 100, 2)
        if comparison_count else None
    )

    today_rate = (
        round(today_count / len(today_records) * 100, 2)
        if today_records else 0
    )

    comparison_rate = (
        round(
            len(comparison_failed) / len(comparison_records) * 100,
            2
        )
        if comparison_records else 0
    )

    return {
        "target_date": target_date.isoformat(),
        "comparison_date": comparison_date.isoformat(),
        "today_failures": today_count,
        "yesterday_failures": comparison_count,
        "change": change,
        "percentage_change": percentage_change,
        "today_failure_rate": today_rate,
        "yesterday_failure_rate": comparison_rate,
        "today_failed_amount": sum(
            transaction["amount"] for transaction in today_failed
        ),
        "yesterday_failed_amount": sum(
            transaction["amount"] for transaction in comparison_failed
        )
    }


# ======================================================
# OPERATION 4: GENERATE REPORT
# ======================================================

def generate_report(
    target_date: date | None = None,
    comparison_date: date | None = None
):
    target_date = target_date or date.today()

    comparison_date = (
        comparison_date
        or target_date - timedelta(days=1)
    )

    analysis = analyze_failure_reasons(target_date)

    comparison = compare_transactions(
        target_date,
        comparison_date
    )

    return {
        "title": "Payment Failure Investigation Report",
        "generated_on": date.today().isoformat(),
        "summary": {
            "total_failures": analysis["total_failures"],
            "failed_amount": analysis["failed_amount"],
            "top_failure_reason": (
                analysis["top_reasons"][0]["reason"]
                if analysis["top_reasons"] else None
            ),
            "failure_change_percentage": comparison["percentage_change"]
        },
        "analysis": analysis,
        "comparison": comparison
    }


# ======================================================
# TOOL REGISTRY
# ======================================================

TOOL_REGISTRY: dict[str, dict[str, Any]] = {

    "fetch_failed_transactions": {
        "function": fetch_failed_transactions,
        "description": "Fetch failed payment transactions",
        "parameters": {
            "target_date"
        },
        "retry_safe": True
    },

    "analyze_failure_reasons": {
        "function": analyze_failure_reasons,
        "description": "Identify common payment failure reasons",
        "parameters": {
            "target_date"
        },
        "retry_safe": True
    },

    "compare_transactions": {
        "function": compare_transactions,
        "description": "Compare payment transactions across dates",
        "parameters": {
            "target_date",
            "comparison_date"
        },
        "retry_safe": True
    },

    "generate_report": {
        "function": generate_report,
        "description": "Generate a payment investigation report",
        "parameters": {
            "target_date",
            "comparison_date"
        },
        "retry_safe": True
    }
}


# ======================================================
# EXECUTION INTERFACE
# ======================================================

def execute_tool(
    tool_name: str,
    parameters: dict | None = None
):
    tool = TOOL_REGISTRY.get(tool_name)

    if tool is None:
        raise ValueError(
            f"Unknown tool: {tool_name}"
        )

    validated_parameters = validate_parameters(
        parameters,
        tool["parameters"]
    )

    parsed_parameters = {}

    for key, value in validated_parameters.items():
        if key in {"target_date", "comparison_date"}:
            parsed_parameters[key] = parse_date(value, key)

    return tool["function"](**parsed_parameters)


def get_tool_metadata(tool_name: str):
    tool = TOOL_REGISTRY.get(tool_name)

    if tool is None:
        raise ValueError(f"Unknown tool: {tool_name}")

    return {
        "name": tool_name,
        "description": tool["description"],
        "parameters": sorted(tool["parameters"]),
        "retry_safe": tool["retry_safe"]
    }
