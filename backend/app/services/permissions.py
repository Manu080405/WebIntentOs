
from typing import Any
import re


MAX_PLAN_STEPS = 10


def topological_sort(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Return steps in dependency-safe execution order.

    Step numbers are stable identifiers.
    The original step numbers are preserved.
    """

    step_map = {step["step"]: step for step in steps}

    indegree = {
        step_number: 0
        for step_number in step_map
    }

    dependents = {
        step_number: []
        for step_number in step_map
    }

    for step in steps:
        step_number = step["step"]

        for dependency in step["depends_on"]:
            indegree[step_number] += 1
            dependents[dependency].append(step_number)

    ready = sorted(
        step_number
        for step_number, degree in indegree.items()
        if degree == 0
    )

    ordered = []

    while ready:
        current = ready.pop(0)
        ordered.append(step_map[current])

        for dependent in sorted(dependents[current]):
            indegree[dependent] -= 1

            if indegree[dependent] == 0:
                ready.append(dependent)
                ready.sort()

    if len(ordered) != len(steps):
        raise ValueError("Workflow contains a dependency cycle")

    return ordered


def validate_plan(plan: dict[str, Any]) -> dict[str, Any]:
    from app.services.tool_registry import (
        TOOL_REGISTRY,
        validate_tool_parameters,
    )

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

    if len(steps) > MAX_PLAN_STEPS:
        errors.append(
            f"Workflow exceeds the maximum of {MAX_PLAN_STEPS} steps"
        )

    step_map = {}

    # First pass: validate step identity and operation definitions.
    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            errors.append(f"Step {index} must be an object")
            continue

        step_number = step.get("step", index)

        if (
            not isinstance(step_number, int)
            or isinstance(step_number, bool)
            or step_number < 1
        ):
            errors.append(
                f"Step {index}: step number must be a positive integer"
            )
            continue

        if step_number in step_map:
            errors.append(f"Duplicate step number: {step_number}")
            continue

        step_map[step_number] = step

        tool_name = step.get("tool")

        if (
            not isinstance(tool_name, str)
            or tool_name not in TOOL_REGISTRY
        ):
            errors.append(
                f"Step {index}: unauthorized or unknown operation: "
                f"{tool_name}"
            )
            continue

        parameters = step.get("parameters", {})

        if not isinstance(parameters, dict):
            errors.append(
                f"Step {index}: parameters must be an object"
            )
            continue

        try:
            validate_tool_parameters(tool_name, parameters)
        except ValueError as error:
            errors.append(f"Step {index}: {error}")

    # Second pass: validate dependency edges.
    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            continue

        step_number = step.get("step", index)

        if (
            not isinstance(step_number, int)
            or isinstance(step_number, bool)
            or step_number < 1
        ):
            continue

        dependencies = step.get("depends_on", [])

        if not isinstance(dependencies, list):
            errors.append(
                f"Step {step_number}: depends_on must be a list"
            )
            continue

        valid_dependency_values = [
            dependency
            for dependency in dependencies
            if isinstance(dependency, int)
            and not isinstance(dependency, bool)
        ]

        if len(valid_dependency_values) != len(set(valid_dependency_values)):
            errors.append(
                f"Step {step_number}: duplicate dependencies are not allowed"
            )

        for dependency in dependencies:
            if (
                not isinstance(dependency, int)
                or isinstance(dependency, bool)
                or dependency < 1
            ):
                errors.append(
                    f"Step {step_number}: dependency identifiers "
                    "must be positive integers"
                )
                continue

            if dependency == step_number:
                errors.append(
                    f"Step {step_number}: a step cannot depend on itself"
                )
                continue

            if dependency not in step_map:
                errors.append(
                    f"Step {step_number}: dependency {dependency} "
                    "does not exist"
                )

    # Output references are restricted to explicitly declared dependencies.
    reference_pattern = re.compile(r"\{\{step:(\d+)(?:\.[A-Za-z0-9_.]+)?\}\}")

    def collect_references(value):
        if isinstance(value, dict):
            for child in value.values():
                yield from collect_references(child)
        elif isinstance(value, list):
            for child in value:
                yield from collect_references(child)
        elif isinstance(value, str):
            for match in reference_pattern.finditer(value):
                yield int(match.group(1))

    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            continue
        step_number = step.get("step", index)
        dependencies = step.get("depends_on", [])
        if not isinstance(dependencies, list):
            continue
        for reference in collect_references(step.get("parameters", {})):
            if reference not in dependencies:
                errors.append(
                    f"Step {step_number}: output reference to step {reference} "
                    "requires that step to be listed in depends_on"
                )
            if reference not in step_map:
                errors.append(
                    f"Step {step_number}: output reference points to missing step {reference}"
                )

    if errors:
        return {
            "allowed": False,
            "errors": errors,
        }

    normalized_steps = []

    for index, step in enumerate(steps, start=1):
        normalized_steps.append({
            **step,
            "step": step.get("step", index),
            "depends_on": step.get("depends_on", []),
        })

    try:
        ordered_steps = topological_sort(normalized_steps)
    except ValueError as error:
        return {
            "allowed": False,
            "errors": [str(error)],
        }

    return {
        "allowed": True,
        "errors": [],
        "execution_order": [
            step["step"]
            for step in ordered_steps
        ],
    }
