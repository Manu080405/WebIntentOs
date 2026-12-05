
from datetime import date, datetime
from typing import Any


TOOL_REGISTRY: dict[str, dict[str, Any]] = {
    "fetch_failed_transactions": {
        "description": "Fetch failed payment transactions for a specific date",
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
        "description": "Identify common payment failure reasons for a specific date",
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
        "description": "Compare failed payment transactions across two dates",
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
        "description": "Generate a payment failure investigation report",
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


def get_tool(tool_name: str) -> dict[str, Any]:
    tool = TOOL_REGISTRY.get(tool_name)

    if tool is None:
        raise ValueError(f"Unknown or unauthorized tool: {tool_name}")

    return tool


def get_available_tools() -> dict[str, dict[str, Any]]:
    """Return planner-facing tool descriptions and parameter definitions."""

    return {
        name: {
            "description": definition["description"],
            "parameters": definition["parameters"],
            "requires_approval": definition["requires_approval"],
        }
        for name, definition in TOOL_REGISTRY.items()
    }


def validate_parameter_value(
    name: str,
    value: Any,
    definition: dict[str, Any],
) -> None:
    if value is None:
        return

    parameter_type = definition["type"]

    if parameter_type == "date":
        # datetime is a subclass of date, so reject it explicitly.
        if isinstance(value, datetime):
            raise ValueError(f"{name} must be a date, not a datetime")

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

    if parameter_type == "string" and not isinstance(value, str):
        raise ValueError(f"{name} must be a string")

    if parameter_type == "integer" and (
        not isinstance(value, int) or isinstance(value, bool)
    ):
        raise ValueError(f"{name} must be an integer")

    if parameter_type == "number" and (
        not isinstance(value, (int, float)) or isinstance(value, bool)
    ):
        raise ValueError(f"{name} must be a number")

    if parameter_type == "boolean" and not isinstance(value, bool):
        raise ValueError(f"{name} must be a boolean")


def validate_tool_parameters(
    tool_name: str,
    parameters: dict[str, Any] | None,
) -> dict[str, Any]:
    tool = get_tool(tool_name)

    if parameters is None:
        parameters = {}

    if not isinstance(parameters, dict):
        raise ValueError("Operation parameters must be an object")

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
            raise ValueError(f"Missing required parameter: {name}")

        validate_parameter_value(name, value, definition)

        if name in parameters:
            validated[name] = value

    return validated


def get_tool_metadata(tool_name: str) -> dict[str, Any]:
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
