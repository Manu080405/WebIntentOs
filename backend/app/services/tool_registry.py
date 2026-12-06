
from datetime import date, datetime
from typing import Any
import re


# ======================================================
# CENTRAL TOOL REGISTRY
# ======================================================

TOOL_REGISTRY: dict[str, dict[str, Any]] = {

    # --------------------------------------------------
    # RAZORPAY
    # --------------------------------------------------

    "razorpay_fetch_failed_payments": {
        "description": (
            "Fetch failed Razorpay payment attempts for a specific "
            "date from a test-mode account. Read-only operation."
        ),
        "parameters": {
            "target_date": {
                "type": "date",
                "required": True,
                "description": "Date in YYYY-MM-DD format",
            },
        },
        "requires_approval": False,
        "execution_mode": "read",
        "retry_policy": "safe",
        "side_effect": False,
    },

    # --------------------------------------------------
    # SLACK
    # --------------------------------------------------

    "analyze_razorpay_failures": {
        "description": "Analyze failure reasons, methods, amounts and failure rate from actual Razorpay Test Mode payment fetch output.",
        "parameters": {"payment_data": {"type": "object", "required": True, "description": "Output from razorpay_fetch_failed_payments"}},
        "requires_approval": False, "execution_mode": "read", "retry_policy": "safe", "side_effect": False,
    },
    "compare_razorpay_payments": {
        "description": "Compare two actual Razorpay Test Mode fetch outputs, including total attempts and failure rates.",
        "parameters": {
            "target_data": {"type": "object", "required": True, "description": "Current date fetch output"},
            "comparison_data": {"type": "object", "required": True, "description": "Comparison date fetch output"},
        },
        "requires_approval": False, "execution_mode": "read", "retry_policy": "safe", "side_effect": False,
    },
    "generate_razorpay_report": {
        "description": "Generate a report from actual Razorpay analyses and comparison outputs.",
        "parameters": {
            "today_analysis": {"type": "object", "required": True, "description": "Current date analysis"},
            "yesterday_analysis": {"type": "object", "required": True, "description": "Comparison date analysis"},
            "comparison": {"type": "object", "required": True, "description": "Daily comparison"},
        },
        "requires_approval": False, "execution_mode": "read", "retry_policy": "safe", "side_effect": False,
    },
    "prepare_slack_notification": {
        "description": "Prepare a Slack message draft from an actual Razorpay report without sending it.",
        "parameters": {"report": {"type": "object", "required": True, "description": "Razorpay report output"}},
        "requires_approval": False, "execution_mode": "read", "retry_policy": "safe", "side_effect": False,
    },

    "slack_send_notification": {
        "description": (
            "Send an explicitly approved notification to a Slack channel"
        ),
        "parameters": {
            "channel": {
                "type": "string",
                "required": True,
                "description": "Slack channel ID",
            },
            "text": {
                "type": "string",
                "required": True,
                "description": (
                    "Notification text; supports "
                    "{{step:N.path}} references to completed dependency outputs"
                ),
            },
        },
        "requires_approval": True,
        "execution_mode": "write",
        "retry_policy": "manual",
        "side_effect": True,
    },

    # --------------------------------------------------
    # SYNTHETIC DEMO TOOLS
    # --------------------------------------------------

    "fetch_failed_transactions": {
        "description": (
            "Fetch synthetic failed payment transactions for a specific date"
        ),
        "parameters": {
            "target_date": {
                "type": "date",
                "required": False,
                "description": "Transaction date in YYYY-MM-DD format",
            },
        },
        "requires_approval": False,
        "execution_mode": "read",
        "retry_policy": "safe",
        "side_effect": False,
    },

    "analyze_failure_reasons": {
        "description": (
            "Analyze synthetic payment failure reasons for a specific date"
        ),
        "parameters": {
            "target_date": {
                "type": "date",
                "required": False,
                "description": "Transaction date in YYYY-MM-DD format",
            },
        },
        "requires_approval": False,
        "execution_mode": "read",
        "retry_policy": "safe",
        "side_effect": False,
    },

    "compare_transactions": {
        "description": (
            "Compare synthetic failed payment transactions across two dates"
        ),
        "parameters": {
            "target_date": {
                "type": "date",
                "required": False,
                "description": "Primary transaction date in YYYY-MM-DD format",
            },
            "comparison_date": {
                "type": "date",
                "required": False,
                "description": "Comparison transaction date in YYYY-MM-DD format",
            },
        },
        "requires_approval": False,
        "execution_mode": "read",
        "retry_policy": "safe",
        "side_effect": False,
    },

    "generate_report": {
        "description": (
            "Generate a payment failure investigation report "
            "from the available transaction analysis"
        ),
        "parameters": {
            "target_date": {
                "type": "date",
                "required": False,
                "description": "Primary transaction date in YYYY-MM-DD format",
            },
            "comparison_date": {
                "type": "date",
                "required": False,
                "description": "Comparison transaction date in YYYY-MM-DD format",
            },
        },
        "requires_approval": False,
        "execution_mode": "read",
        "retry_policy": "safe",
        "side_effect": False,
    },
}


# ======================================================
# TOOL LOOKUP
# ======================================================

def get_tool(tool_name: str) -> dict[str, Any]:
    tool = TOOL_REGISTRY.get(tool_name)

    if tool is None:
        raise ValueError(
            f"Unknown or unauthorized tool: {tool_name}"
        )

    return tool


# ======================================================
# PLANNER-FACING TOOL INFORMATION
# ======================================================

def get_available_tools() -> dict[str, dict[str, Any]]:
    """
    Return planner-facing tool descriptions and parameter definitions.
    """

    return {
        name: {
            "description": definition["description"],
            "parameters": definition["parameters"],
            "requires_approval": definition["requires_approval"],
        }
        for name, definition in TOOL_REGISTRY.items()
    }


# ======================================================
# PARAMETER VALIDATION
# ======================================================

def validate_parameter_value(
    name: str,
    value: Any,
    definition: dict[str, Any],
) -> None:

    if value is None:
        return

    parameter_type = definition["type"]

    # Exact DAG references are type-checked after the dependency output
    # is resolved by the worker. Never accept partial placeholders for objects.
    if isinstance(value, str) and re.fullmatch(r"\{\{step:\d+(?:\.[A-Za-z0-9_.]+)?\}\}", value):
        return

    if parameter_type == "date":

        # datetime is a subclass of date, so reject it explicitly.
        if isinstance(value, datetime):
            raise ValueError(
                f"{name} must be a date, not a datetime"
            )

        if isinstance(value, date):
            return

        if not isinstance(value, str):
            raise ValueError(
                f"{name} must be a date string in YYYY-MM-DD format"
            )

        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            raise ValueError(
                f"{name} must use YYYY-MM-DD format"
            )

        return

    if parameter_type == "object" and not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")

    if parameter_type == "array" and not isinstance(value, list):
        raise ValueError(f"{name} must be an array")

    if parameter_type == "string" and not isinstance(value, str):
        raise ValueError(
            f"{name} must be a string"
        )

    if parameter_type == "integer" and (
        not isinstance(value, int) or isinstance(value, bool)
    ):
        raise ValueError(
            f"{name} must be an integer"
        )

    if parameter_type == "number" and (
        not isinstance(value, (int, float)) or isinstance(value, bool)
    ):
        raise ValueError(
            f"{name} must be a number"
        )

    if parameter_type == "boolean" and not isinstance(value, bool):
        raise ValueError(
            f"{name} must be a boolean"
        )


# ======================================================
# COMPLETE TOOL PARAMETER VALIDATION
# ======================================================

def validate_tool_parameters(
    tool_name: str,
    parameters: dict[str, Any] | None,
) -> dict[str, Any]:

    tool = get_tool(tool_name)

    if parameters is None:
        parameters = {}

    if not isinstance(parameters, dict):
        raise ValueError(
            "Operation parameters must be an object"
        )

    schema = tool["parameters"]

    unknown = set(parameters) - set(schema)

    if unknown:
        raise ValueError(
            f"Unsupported parameters for {tool_name}: "
            f"{', '.join(sorted(unknown))}"
        )

    validated = {}

    for name, definition in schema.items():

        value = parameters.get(name)

        if definition.get("required", False) and value is None:
            raise ValueError(
                f"Missing required parameter: {name}"
            )

        validate_parameter_value(
            name,
            value,
            definition,
        )

        if name in parameters:
            validated[name] = value

    return validated


# ======================================================
# TOOL METADATA
# ======================================================

def get_tool_metadata(
    tool_name: str,
) -> dict[str, Any]:

    tool = get_tool(tool_name)

    return {
        "name": tool_name,
        "description": tool["description"],
        "parameters": sorted(tool["parameters"].keys()),
        "parameter_schema": tool["parameters"],
        "requires_approval": tool["requires_approval"],
        "execution_mode": tool["execution_mode"],
        "retry_policy": tool["retry_policy"],
        "retry_safe": tool["retry_policy"] == "safe",
        "side_effect": tool["side_effect"],
    }
