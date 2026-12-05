
from collections import Counter
from datetime import date, timedelta


# Synthetic payment dataset for the hackathon demonstration.
TRANSACTIONS = [
    {"id": "TXN001", "date": date.today(), "status": "failed", "reason": "Insufficient Funds", "amount": 1200},
    {"id": "TXN002", "date": date.today(), "status": "failed", "reason": "Gateway Timeout", "amount": 2500},
    {"id": "TXN003", "date": date.today(), "status": "failed", "reason": "Insufficient Funds", "amount": 800},
    {"id": "TXN004", "date": date.today(), "status": "success", "reason": None, "amount": 3000},
    {"id": "TXN005", "date": date.today(), "status": "failed", "reason": "Bank Declined", "amount": 1500},
    {"id": "TXN006", "date": date.today() - timedelta(days=1), "status": "failed", "reason": "Gateway Timeout", "amount": 900},
    {"id": "TXN007", "date": date.today() - timedelta(days=1), "status": "failed", "reason": "Bank Declined", "amount": 1800},
    {"id": "TXN008", "date": date.today() - timedelta(days=1), "status": "success", "reason": None, "amount": 2200},
]


def get_transactions(target_date: date):
    return [
        txn for txn in TRANSACTIONS
        if txn["date"] == target_date
    ]


def fetch_failed_transactions():
    records = [
        txn for txn in get_transactions(date.today())
        if txn["status"] == "failed"
    ]

    return {
        "date": date.today().isoformat(),
        "count": len(records),
        "failed_amount": sum(txn["amount"] for txn in records),
        "transactions": [
            {**txn, "date": txn["date"].isoformat()}
            for txn in records
        ],
    }


def analyze_failure_reasons():
    records = [
        txn for txn in get_transactions(date.today())
        if txn["status"] == "failed"
    ]

    total = len(records)
    reasons = Counter(txn["reason"] for txn in records)

    total_amount = sum(txn["amount"] for txn in records)

    return {
        "total_failures": total,
        "failed_amount": total_amount,
        "failure_reasons": dict(reasons),
        "top_reasons": [
            {"reason": reason, "count": count}
            for reason, count in reasons.most_common(3)
        ],
    }


def compare_transactions():
    today = date.today()
    yesterday = today - timedelta(days=1)

    today_records = get_transactions(today)
    yesterday_records = get_transactions(yesterday)

    today_failed = [
        txn for txn in today_records if txn["status"] == "failed"
    ]

    yesterday_failed = [
        txn for txn in yesterday_records if txn["status"] == "failed"
    ]

    today_count = len(today_failed)
    yesterday_count = len(yesterday_failed)

    change = today_count - yesterday_count

    percentage_change = (
        round((change / yesterday_count) * 100, 2)
        if yesterday_count else None
    )

    today_rate = (
        round(today_count / len(today_records) * 100, 2)
        if today_records else 0
    )

    yesterday_rate = (
        round(len(yesterday_failed) / len(yesterday_records) * 100, 2)
        if yesterday_records else 0
    )

    return {
        "today_failures": today_count,
        "yesterday_failures": yesterday_count,
        "change": change,
        "percentage_change": percentage_change,
        "today_failure_rate": today_rate,
        "yesterday_failure_rate": yesterday_rate,
        "today_failed_amount": sum(t["amount"] for t in today_failed),
        "yesterday_failed_amount": sum(t["amount"] for t in yesterday_failed),
    }


def generate_report():
    analysis = analyze_failure_reasons()
    comparison = compare_transactions()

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
            "failure_change_percentage": comparison["percentage_change"],
        },
        "analysis": analysis,
        "comparison": comparison,
    }


TOOLS = {
    "fetch_failed_transactions": fetch_failed_transactions,
    "analyze_failure_reasons": analyze_failure_reasons,
    "compare_transactions": compare_transactions,
    "generate_report": generate_report,
}


def execute_tool(tool_name: str):
    if tool_name not in TOOLS:
        raise ValueError(f"Unknown tool: {tool_name}")

    return TOOLS[tool_name]()
