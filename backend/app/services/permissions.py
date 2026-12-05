
from typing import Any

from app.services.tool_registry import (
    TOOL_REGISTRY,
    validate_tool_parameters,
)


def validate_plan(plan: dict[str, Any]) -> dict[str, Any]:
    errors = []

    if not isinstance(plan, dict):
        return {
            "allowed": False,
            "errors": ["Workflow plan must be an object"],
        }

    steps = plan.get("steps")

    if not isinstance(steps, list) or not steps:
        return {
            "allowed": False,
            "errors": ["Workflow must contain at least one step"],
        }

    if len(steps) > 10:
        errors.append("Workflow exceeds the maximum of 10 steps")

    seen_steps = set()

    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            errors.append(f"Step {index} must be an object")
            continue

        tool_name = step.get("tool")

        if not isinstance(tool_name, str) or tool_name not in TOOL_REGISTRY:
            errors.append(
                f"Step {index}: unauthorized or unknown operation: "
                f"{tool_name}"
            )
            continue

        step_number = step.get("step", index)

        if not isinstance(step_number, int) or isinstance(step_number, bool):
            errors.append(f"Step {index}: step number must be an integer")
        elif step_number in seen_steps:
            errors.append(f"Duplicate step number: {step_number}")
        else:
            seen_steps.add(step_number)

        parameters = step.get("parameters", {})

        try:
            validate_tool_parameters(tool_name, parameters)
        except ValueError as error:
            errors.append(f"Step {index}: {error}")

    return {
        "allowed": len(errors) == 0,
        "errors": errors,
    }
