from app.services.executor import (
    analyze_razorpay_failures,
    compare_razorpay_payments,
    generate_razorpay_report,
    prepare_slack_notification,
)
from app.services.planner import create_plan


def sample_fetch(day, records):
    failed = [item for item in records if item["status"] == "failed"]
    return {
        "provider": "razorpay_test_mode",
        "date": day,
        "timezone": "Asia/Kolkata",
        "total_payments": len(records),
        "status_counts": {
            "failed": len(failed),
            "captured": len(records) - len(failed),
        },
        "failed_transactions": failed,
        "truncated": False,
    }


def test_analysis_uses_actual_fetch_output_and_minor_currency_units():
    data = sample_fetch("2026-12-05", [
        {"status": "failed", "failure_reason": "bank_error", "failure_code": "BAD_REQUEST_ERROR", "method": "upi", "currency": "INR", "amount_minor_units": 10000},
        {"status": "captured", "currency": "INR", "amount_minor_units": 5000},
        {"status": "failed", "failure_reason": "bank_error", "failure_code": "BAD_REQUEST_ERROR", "method": "card", "currency": "INR", "amount_minor_units": 2500},
    ])
    result = analyze_razorpay_failures(data)
    assert result["total_attempts"] == 3
    assert result["failed_count"] == 2
    assert result["failure_rate_percent"] == 66.67
    assert result["failure_reasons"] == {"bank_error": 2}
    assert result["failed_amount_by_currency_minor_units"] == {"inr": 12500}


def test_comparison_uses_attempt_denominator_from_both_days():
    today = sample_fetch("2026-12-05", [
        {"status": "failed", "failure_reason": "timeout", "currency": "INR", "amount_minor_units": 100},
        {"status": "captured", "currency": "INR", "amount_minor_units": 100},
    ])
    prior = sample_fetch("2026-12-04", [
        {"status": "failed", "failure_reason": "timeout", "currency": "INR", "amount_minor_units": 100},
        {"status": "captured", "currency": "INR", "amount_minor_units": 100},
        {"status": "captured", "currency": "INR", "amount_minor_units": 100},
        {"status": "captured", "currency": "INR", "amount_minor_units": 100},
    ])
    comparison = compare_razorpay_payments(today, prior)
    assert comparison["target_failure_rate_percent"] == 50.0
    assert comparison["comparison_failure_rate_percent"] == 25.0
    assert comparison["failure_rate_change_percentage_points"] == 25.0


def test_report_and_slack_draft_are_data_derived_and_not_sent():
    analysis = analyze_razorpay_failures(sample_fetch("2026-12-05", []))
    comparison = {
        "failure_rate_change_percentage_points": 0,
        "truncated": False,
    }
    report = generate_razorpay_report(analysis, analysis, comparison)
    draft = prepare_slack_notification(report)
    assert report["provider"] == "razorpay_test_mode"
    assert draft["prepared"] is True
    assert draft["sent"] is False
    assert draft["approval_required_to_send"] is True


def test_payment_investigation_generates_full_dataflow_dag():
    plan = create_plan(
        "Investigate failed payments for today and compare them with yesterday; analyze failures, report and prepare Slack notification"
    )
    assert plan["total_steps"] == 7
    assert [step["tool"] for step in plan["steps"]] == [
        "razorpay_fetch_failed_payments",
        "razorpay_fetch_failed_payments",
        "analyze_razorpay_failures",
        "analyze_razorpay_failures",
        "compare_razorpay_payments",
        "generate_razorpay_report",
        "prepare_slack_notification",
    ]
    assert plan["steps"][5]["depends_on"] == [3, 4, 5]
