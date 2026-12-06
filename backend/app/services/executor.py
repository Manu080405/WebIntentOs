
from collections import Counter
import os
import httpx

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from typing import Any, Callable

from app.services.tool_registry import (
    TOOL_REGISTRY,
    get_tool_metadata,
    validate_tool_parameters,
)


# ======================================================
# CONFIGURATION
# ======================================================

RAZORPAY_API_BASE_URL = "https://api.razorpay.com/v1"
RAZORPAY_PAGE_SIZE = 100
RAZORPAY_MAX_PAGES = 10
RAZORPAY_TIMEOUT = httpx.Timeout(20.0, connect=5.0)


# ======================================================
# SYNTHETIC PAYMENT DATA
# ======================================================

def get_demo_transactions() -> list[dict[str, Any]]:
    """
    Generate demonstration transactions relative to the current date.

    This is synthetic data, not real Razorpay data.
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


# ======================================================
# VALIDATION HELPERS
# ======================================================

def parse_date(value: Any, parameter_name: str) -> date:
    if isinstance(value, datetime):
        raise ValueError(
            f"{parameter_name} must be a date, not a datetime"
        )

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
    Compatibility helper for validating parameter names.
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
# SYNTHETIC DATA ACCESS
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
        transaction["reason"] or "Unknown"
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
# RAZORPAY CONFIGURATION
# ======================================================

def get_razorpay_credentials() -> tuple[str, str]:
    """
    Load Razorpay test-mode credentials.

    Live-mode keys are deliberately rejected for this MVP.
    """
    key_id = os.getenv("RAZORPAY_KEY_ID", "").strip()
    key_secret = os.getenv("RAZORPAY_KEY_SECRET", "").strip()

    if not key_id or not key_secret:
        raise RuntimeError(
            "Razorpay credentials are not configured. "
            "Set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET."
        )

    if not key_id.startswith("rzp_test_"):
        raise RuntimeError(
            "Only Razorpay test-mode keys (rzp_test_) are permitted."
        )

    return key_id, key_secret


# ======================================================
# RAZORPAY DATE HELPERS
# ======================================================

def get_utc_date_range(target_date: date) -> tuple[int, int]:
    """
    Convert an Asia/Kolkata calendar date into UTC Unix timestamps.
    Razorpay accepts Unix timestamps; local calendar boundaries avoid
    silently shifting Indian reporting dates around UTC midnight.
    """
    local_tz = ZoneInfo(os.getenv("PAYMENT_TIMEZONE", "Asia/Kolkata"))
    start_local = datetime.combine(
        target_date, datetime.min.time(), tzinfo=local_tz
    )
    end_local = start_local + timedelta(days=1)
    return int(start_local.timestamp()), int(end_local.timestamp())


# ======================================================
# RAZORPAY PAYMENT NORMALIZATION
# ======================================================

def normalize_razorpay_payment(payment: dict) -> dict:
    """
    Return a minimal payment record.

    Customer email, contact number, VPA and other unnecessary
    personal information are deliberately excluded.
    """
    created_at = payment.get("created_at")

    created_datetime = None

    if isinstance(created_at, (int, float)):
        created_datetime = datetime.fromtimestamp(
            created_at,
            tz=timezone.utc,
        ).isoformat()

    error_code = payment.get("error_code")
    error_reason = payment.get("error_reason")
    error_description = payment.get("error_description")

    return {
        "payment_id": payment.get("id"),
        "order_id": payment.get("order_id"),
        "created_at": created_at,
        "created_at_utc": created_datetime,
        "status": payment.get("status"),
        "amount_minor_units": int(payment.get("amount") or 0),
        "currency": payment.get("currency"),
        "method": payment.get("method"),
        "failure_code": error_code,
        "failure_reason": error_reason,
        "failure_description": error_description,
        "failure_source": payment.get("error_source"),
        "failure_step": payment.get("error_step"),
    }


# ======================================================
# OPERATION 5: FETCH FAILED PAYMENTS FROM RAZORPAY
# ======================================================

def razorpay_fetch_failed_payments(target_date: date) -> dict:
    """
    Fetch ALL Razorpay payment attempts for a local calendar date.
    Read-only GET; test-mode credentials only. Returns a minimal,
    PII-free record set plus failed subset and status totals.
    """
    key_id, key_secret = get_razorpay_credentials()
    start_timestamp, end_timestamp = get_utc_date_range(target_date)

    payments: list[dict[str, Any]] = []
    status_counts: dict[str, int] = {}
    failed_amount_by_currency: dict[str, int] = {}
    scanned = 0
    truncated = False
    url = f"{RAZORPAY_API_BASE_URL}/payments"

    try:
        with httpx.Client(auth=(key_id, key_secret), timeout=RAZORPAY_TIMEOUT) as client:
            for page in range(RAZORPAY_MAX_PAGES):
                response = client.get(url, params={
                    "from": start_timestamp,
                    "to": end_timestamp - 1,
                    "count": RAZORPAY_PAGE_SIZE,
                    "skip": page * RAZORPAY_PAGE_SIZE,
                })
                if response.status_code == 401:
                    raise RuntimeError("Razorpay authentication failed. Check your test-mode Key ID and Secret.")
                if response.status_code == 403:
                    raise RuntimeError("Razorpay denied the API request. Check account permissions and API key settings.")
                if response.status_code >= 400:
                    raise RuntimeError(f"Razorpay API request failed with HTTP status {response.status_code}.")
                try:
                    payload = response.json()
                except ValueError as exc:
                    raise RuntimeError("Razorpay returned invalid JSON.") from exc
                if not isinstance(payload, dict) or not isinstance(payload.get("items", []), list):
                    raise RuntimeError("Razorpay returned an unexpected payments response.")
                batch = payload.get("items", [])
                scanned += len(batch)
                for payment in batch:
                    if not isinstance(payment, dict):
                        continue
                    normalized = normalize_razorpay_payment(payment)
                    payments.append(normalized)
                    status = str(normalized.get("status") or "unknown").lower()
                    status_counts[status] = status_counts.get(status, 0) + 1
                    if status == "failed":
                        currency = (normalized.get("currency") or "unknown").lower()
                        failed_amount_by_currency[currency] = (
                            failed_amount_by_currency.get(currency, 0)
                            + normalized["amount_minor_units"]
                        )
                if len(batch) < RAZORPAY_PAGE_SIZE:
                    break
                if page == RAZORPAY_MAX_PAGES - 1:
                    truncated = True
    except httpx.TimeoutException as exc:
        raise RuntimeError("Razorpay API request timed out; the read-only operation can be retried safely.") from exc
    except httpx.RequestError as exc:
        raise RuntimeError("Could not connect to Razorpay. Check network connectivity and try again.") from exc

    failed = [p for p in payments if p.get("status") == "failed"]
    total_attempts = len(payments)
    return {
        "provider": "razorpay_test_mode",
        "date": target_date.isoformat(),
        "timezone": os.getenv("PAYMENT_TIMEZONE", "Asia/Kolkata"),
        "total_payments": total_attempts,
        "total_records_scanned": scanned,
        "status_counts": status_counts,
        "failed_count": len(failed),
        "count": len(failed),
        "failed_amount_by_currency_minor_units": failed_amount_by_currency,
        "transactions": payments,
        "failed_transactions": failed,
        "truncated": truncated,
    }


def analyze_razorpay_failures(payment_data: dict) -> dict:
    """Analyze only actual Razorpay records supplied by an upstream step."""
    if not isinstance(payment_data, dict) or payment_data.get("provider") != "razorpay_test_mode":
        raise ValueError("Expected a Razorpay Test Mode payment fetch result.")
    records = payment_data.get("failed_transactions")
    if not isinstance(records, list):
        raise ValueError("Payment fetch result is missing failed_transactions.")
    reason_counts = Counter()
    code_counts = Counter()
    method_counts = Counter()
    amount_by_currency: dict[str, int] = {}
    for txn in records:
        reason = txn.get("failure_reason") or txn.get("failure_description") or "Unknown"
        code = txn.get("failure_code") or "Unknown"
        method = txn.get("method") or "Unknown"
        reason_counts[str(reason)] += 1
        code_counts[str(code)] += 1
        method_counts[str(method)] += 1
        currency = (txn.get("currency") or "unknown").lower()
        amount_by_currency[currency] = amount_by_currency.get(currency, 0) + int(txn.get("amount_minor_units") or 0)
    total = int(payment_data.get("total_payments") or 0)
    failed = len(records)
    return {
        "provider": "razorpay_test_mode",
        "date": payment_data.get("date"),
        "total_attempts": total,
        "failed_count": failed,
        "failure_rate_percent": round(failed / total * 100, 2) if total else 0.0,
        "failure_reasons": dict(reason_counts),
        "failure_codes": dict(code_counts),
        "payment_methods": dict(method_counts),
        "failed_amount_by_currency_minor_units": amount_by_currency,
        "top_failure_reasons": [
            {"reason": reason, "count": count}
            for reason, count in reason_counts.most_common(5)
        ],
        "truncated": bool(payment_data.get("truncated")),
    }


def compare_razorpay_payments(target_data: dict, comparison_data: dict) -> dict:
    """Compare two actual Razorpay fetch results; no synthetic denominator."""
    today = analyze_razorpay_failures(target_data)
    prior = analyze_razorpay_failures(comparison_data)
    current_failed = today["failed_count"]
    prior_failed = prior["failed_count"]
    delta = current_failed - prior_failed
    return {
        "target_date": today["date"],
        "comparison_date": prior["date"],
        "target_total_attempts": today["total_attempts"],
        "comparison_total_attempts": prior["total_attempts"],
        "target_failed_count": current_failed,
        "comparison_failed_count": prior_failed,
        "failed_count_change": delta,
        "failed_count_change_percent": round(delta / prior_failed * 100, 2) if prior_failed else None,
        "target_failure_rate_percent": today["failure_rate_percent"],
        "comparison_failure_rate_percent": prior["failure_rate_percent"],
        "failure_rate_change_percentage_points": round(
            today["failure_rate_percent"] - prior["failure_rate_percent"], 2
        ),
        "target_failed_amount_by_currency_minor_units": today["failed_amount_by_currency_minor_units"],
        "comparison_failed_amount_by_currency_minor_units": prior["failed_amount_by_currency_minor_units"],
        "target_failure_reasons": today["failure_reasons"],
        "comparison_failure_reasons": prior["failure_reasons"],
        "truncated": today["truncated"] or prior["truncated"],
    }


def generate_razorpay_report(today_analysis: dict, yesterday_analysis: dict, comparison: dict) -> dict:
    """Create a report exclusively from upstream Razorpay analysis outputs."""
    for value in (today_analysis, yesterday_analysis):
        if not isinstance(value, dict) or value.get("provider") != "razorpay_test_mode":
            raise ValueError("Report inputs must be Razorpay Test Mode analysis results.")
    top = today_analysis.get("top_failure_reasons") or []
    summary = (
        f"{today_analysis.get('failed_count', 0)} failed of "
        f"{today_analysis.get('total_attempts', 0)} attempts on "
        f"{today_analysis.get('date')}; failure rate "
        f"{today_analysis.get('failure_rate_percent', 0)}%."
    )
    recommendations = []
    if top:
        recommendations.append(
            f"Investigate the leading failure category: {top[0]['reason']} ({top[0]['count']} failures)."
        )
    if comparison.get("failure_rate_change_percentage_points", 0) > 0:
        recommendations.append("Failure rate increased versus the comparison date; review gateway and bank-side causes.")
    elif comparison.get("failure_rate_change_percentage_points", 0) < 0:
        recommendations.append("Failure rate decreased versus the comparison date; continue monitoring.")
    else:
        recommendations.append("Failure rate was unchanged or there was insufficient volume to show a change.")
    if comparison.get("truncated"):
        recommendations.append("At least one fetch reached the pagination limit; treat totals as incomplete.")
    return {
        "provider": "razorpay_test_mode",
        "title": "Razorpay Payment Failure Investigation",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "today": today_analysis,
        "comparison_day": yesterday_analysis,
        "comparison": comparison,
        "recommendations": recommendations,
        "data_complete": not comparison.get("truncated", False),
        "slack_message": (
            f"*Razorpay payment investigation*\\n{summary} "
            f"Comparison: {comparison.get('failure_rate_change_percentage_points')} percentage-point "
            f"change in failure rate. Top reason: {top[0]['reason'] if top else 'None reported'}."
        ),
    }


def prepare_slack_notification(report: dict) -> dict:
    """Prepare a Slack draft without sending it."""
    if not isinstance(report, dict) or report.get("provider") != "razorpay_test_mode":
        raise ValueError("Expected a Razorpay investigation report.")
    message = report.get("slack_message")
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Report does not contain a Slack message draft.")
    return {
        "provider": "slack",
        "prepared": True,
        "sent": False,
        "message": message[:35000],
        "approval_required_to_send": True,
    }


# ======================================================
# SLACK NOTIFICATION
# ======================================================

def slack_send_notification(
    channel: str,
    text: str,
) -> dict:
    """
    Send a Slack message once.

    This operation is deliberately not auto-retried because
    retrying an ambiguous request may create duplicate messages.
    """
    token = os.getenv("SLACK_BOT_TOKEN", "")

    if not token.startswith("xoxb-"):
        raise RuntimeError(
            "SLACK_BOT_TOKEN must be configured as a Slack bot token"
        )

    if not isinstance(channel, str) or not channel.strip():
        raise ValueError("A valid Slack channel ID is required")

    if len(channel) > 128:
        raise ValueError("Slack channel ID is too long")

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Slack message cannot be empty")

    if len(text) > 35000:
        raise ValueError(
            "Slack message must contain at most 35000 characters"
        )

    response = httpx.post(
        "https://slack.com/api/chat.postMessage",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "channel": channel,
            "text": text,
        },
        timeout=RAZORPAY_TIMEOUT,
    )

    response.raise_for_status()

    payload = response.json()

    if not payload.get("ok"):
        raise RuntimeError(
            "Slack rejected the message: "
            f"{payload.get('error', 'unknown_error')}"
        )

    return {
        "provider": "slack",
        "channel": payload.get("channel"),
        "message_ts": payload.get("ts"),
        "ok": True,
    }


# ======================================================
# TOOL HANDLERS
# ======================================================

TOOL_HANDLERS: dict[str, Callable[..., Any]] = {
    "fetch_failed_transactions": fetch_failed_transactions,
    "analyze_failure_reasons": analyze_failure_reasons,
    "compare_transactions": compare_transactions,
    "generate_report": generate_report,

    "razorpay_fetch_failed_payments": razorpay_fetch_failed_payments,
    "analyze_razorpay_failures": analyze_razorpay_failures,
    "compare_razorpay_payments": compare_razorpay_payments,
    "generate_razorpay_report": generate_razorpay_report,
    "prepare_slack_notification": prepare_slack_notification,
    "slack_send_notification": slack_send_notification,
}


# ======================================================
# EXECUTION INTERFACE
# ======================================================

def execute_tool(
    tool_name: str,
    parameters: dict | None = None,
) -> Any:

    # Registry check: tool must be registered.
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(
            f"Unknown or unauthorized tool: {tool_name}"
        )

    # Implementation check.
    handler = TOOL_HANDLERS.get(tool_name)

    if handler is None:
        raise RuntimeError(
            f"Registered tool has no implementation: {tool_name}"
        )

    # Validate parameters against the central schema.
    validated_parameters = validate_tool_parameters(
        tool_name,
        parameters,
    )

    # Convert date strings into Python date objects.
    parsed_parameters = {}

    for key, value in validated_parameters.items():

        if value is None:
            continue

        parameter_definition = (
            TOOL_REGISTRY[tool_name]["parameters"][key]
        )

        if parameter_definition["type"] == "date":
            parsed_parameters[key] = parse_date(
                value,
                key,
            )
        else:
            parsed_parameters[key] = value

    return handler(**parsed_parameters)
