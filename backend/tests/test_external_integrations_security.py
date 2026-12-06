import pytest
from datetime import date

from app.services.executor import (
    razorpay_fetch_failed_payments,
    slack_send_notification,
)


def test_razorpay_adapter_rejects_live_key(monkeypatch):
    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_live_do_not_use")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", "test-secret")
    with pytest.raises(RuntimeError, match="test-mode"):
        razorpay_fetch_failed_payments(date(2026, 12, 5))


def test_razorpay_adapter_rejects_missing_credentials(monkeypatch):
    monkeypatch.delenv("RAZORPAY_KEY_ID", raising=False)
    monkeypatch.delenv("RAZORPAY_KEY_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="not configured"):
        razorpay_fetch_failed_payments(date(2026, 12, 5))


def test_slack_adapter_requires_bot_token(monkeypatch):
    monkeypatch.delenv("SLACK_BOT_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="bot token"):
        slack_send_notification("C123", "Test notification")


def test_slack_adapter_validates_message_before_network(monkeypatch):
    monkeypatch.setenv("SLACK_BOT_TOKEN", "xoxb-test-token")
    with pytest.raises(ValueError, match="channel ID"):
        slack_send_notification("", "Test notification")
