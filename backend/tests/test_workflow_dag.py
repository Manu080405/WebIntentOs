
from app.services.permissions import (
    validate_plan,
    topological_sort,
)


def make_step(number, dependencies=None):
    return {
        "step": number,
        "tool": "fetch_failed_transactions",
        "parameters": {},
        "depends_on": dependencies or [],
    }


def test_independent_steps_are_valid():
    plan = {
        "steps": [
            make_step(1),
            make_step(2),
        ]
    }

    assert validate_plan(plan)["allowed"] is True


def test_valid_dependency_is_accepted():
    plan = {
        "steps": [
            make_step(1),
            make_step(2, [1]),
        ]
    }

    assert validate_plan(plan)["allowed"] is True


def test_missing_dependency_is_rejected():
    plan = {
        "steps": [
            make_step(1, [99]),
        ]
    }

    result = validate_plan(plan)

    assert result["allowed"] is False
    assert any("does not exist" in error for error in result["errors"])


def test_self_dependency_is_rejected():
    plan = {
        "steps": [
            make_step(1, [1]),
        ]
    }

    assert validate_plan(plan)["allowed"] is False


def test_cycle_is_rejected():
    plan = {
        "steps": [
            make_step(1, [2]),
            make_step(2, [1]),
        ]
    }

    result = validate_plan(plan)

    assert result["allowed"] is False
    assert any("cycle" in error.lower() for error in result["errors"])


def test_duplicate_dependency_is_rejected():
    plan = {
        "steps": [
            make_step(1),
            make_step(2, [1, 1]),
        ]
    }

    assert validate_plan(plan)["allowed"] is False


def test_topological_sort_reorders_steps():
    steps = [
        make_step(3, [2]),
        make_step(1),
        make_step(2, [1]),
    ]

    ordered = topological_sort(steps)

    positions = {
        step["step"]: index
        for index, step in enumerate(ordered)
    }

    assert positions[1] < positions[2]
    assert positions[2] < positions[3]


def test_dependency_graph_with_independent_branch():
    steps = [
        make_step(1),
        make_step(2, [1]),
        make_step(3),
        make_step(4, [2, 3]),
    ]

    ordered = topological_sort(steps)

    assert [step["step"] for step in ordered] == [1, 2, 3, 4]


def test_output_reference_requires_declared_dependency():
    from app.services.permissions import validate_plan
    plan = {
        "steps": [
            {"step": 1, "tool": "generate_report", "parameters": {}, "depends_on": []},
            {"step": 2, "tool": "slack_send_notification", "parameters": {"channel": "C123", "text": "{{step:1.title}}"}, "depends_on": []},
        ]
    }
    result = validate_plan(plan)
    assert result["allowed"] is False
    assert any("requires that step to be listed" in error for error in result["errors"])
