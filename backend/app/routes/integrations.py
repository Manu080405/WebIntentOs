
import os

from fastapi import APIRouter, Depends

from app.services.auth import get_current_user

router = APIRouter(
    prefix="/integrations",
    tags=["Integrations"],
)


def get_razorpay_status() -> dict:
    key_id = os.getenv("RAZORPAY_KEY_ID", "").strip()
    key_secret = os.getenv("RAZORPAY_KEY_SECRET", "").strip()

    configured = (
        key_id.startswith("rzp_test_")
        and bool(key_secret)
    )

    return {
        "configured": configured,
        "mode": "test" if configured else "not_configured",
    }


def get_slack_status() -> dict:
    token = os.getenv("SLACK_BOT_TOKEN", "").strip()

    configured = token.startswith("xoxb-")

    return {
        "configured": configured,
        "mode": "bot_token" if configured else "not_configured",
    }


@router.get("/status")
def integration_status(
    _current_user=Depends(get_current_user),
):
    return {
        "razorpay": get_razorpay_status(),
        "slack": get_slack_status(),
    }
