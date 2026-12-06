"""Restart-aware database-queue worker for persisted workflow executions.

The database is the source of truth. A retry reloads step state and skips
completed steps. Only tools explicitly marked retry-safe are retried locally.
Side-effecting tools must provide provider-level idempotency before being
marked retry-safe in the registry.
"""
from __future__ import annotations

import os
import time
import re
import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import AuditLog, Execution, Workflow, WorkflowStep
from app.services.executor import execute_tool
from app.services.tool_registry import get_tool


def utc_now():
    return datetime.now(timezone.utc)


def _audit(db: Session, execution: Execution, action: str, details: dict[str, Any]):
    db.add(AuditLog(
        workflow_id=execution.workflow_id,
        execution_id=execution.id,
        action=action,
        details=details,
        created_at=utc_now(),
    ))


_STEP_REFERENCE = re.compile(r"\{\{step:(\d+)(?:\.([A-Za-z0-9_.]+))?\}\}")

def resolve_step_references(value: Any, outputs: dict[int, Any], allowed_dependencies: set[int]) -> Any:
    """Resolve only literal {{step:N.path}} references from declared dependencies.

    This intentionally does not evaluate expressions, templates, or Python code.
    """
    if isinstance(value, dict):
        return {key: resolve_step_references(item, outputs, allowed_dependencies) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve_step_references(item, outputs, allowed_dependencies) for item in value]
    if not isinstance(value, str):
        return value

    matches = list(_STEP_REFERENCE.finditer(value))
    if not matches:
        return value

    def lookup(match):
        step_number = int(match.group(1))
        if step_number not in allowed_dependencies:
            raise ValueError(f"Step reference {step_number} is not a declared dependency")
        if step_number not in outputs:
            raise ValueError(f"Step reference {step_number} has no completed output")
        result = outputs[step_number]
        path = match.group(2)
        if path:
            for segment in path.split("."):
                if not isinstance(result, dict) or segment not in result:
                    raise ValueError(f"Step reference path '{path}' does not exist")
                result = result[segment]
        return result

    if len(matches) == 1 and matches[0].span() == (0, len(value)):
        return lookup(matches[0])

    rendered = value
    for match in reversed(matches):
        replacement = lookup(match)
        if isinstance(replacement, (dict, list)):
            replacement = json.dumps(replacement, separators=(",", ":"))
        rendered = rendered[:match.start()] + str(replacement) + rendered[match.end():]
    return rendered


def _persist_results(db: Session, execution: Execution, steps: list[WorkflowStep]):
    execution.results = [
        {
            "step": step.step_number,
            "tool": step.tool_name,
            "status": step.status,
            "dependencies": step.dependencies or [],
            **({"result": step.output_data} if step.status == "completed" else {}),
            **({"error": step.error} if step.error else {}),
        }
        for step in sorted(steps, key=lambda item: item.step_number)
        if step.status in {"completed", "failed", "blocked"}
    ]


def run_execution_job(execution_id: int) -> dict[str, Any]:
    """Execute persisted steps in topological order, recording each transition."""
    db = SessionLocal()
    try:
        execution = db.get(Execution, execution_id)
        if execution is None:
            raise RuntimeError(f"Execution {execution_id} does not exist")
        workflow = db.get(Workflow, execution.workflow_id)
        if workflow is None:
            raise RuntimeError(f"Workflow for execution {execution_id} does not exist")

        if execution.status in {"completed", "failed", "cancelled"}:
            return {"execution_id": execution_id, "status": execution.status, "skipped": True}

        steps = db.query(WorkflowStep).filter(
            WorkflowStep.execution_id == execution_id
        ).order_by(WorkflowStep.step_number.asc()).all()
        if not steps:
            raise RuntimeError("Execution has no persisted steps")

        execution.status = "running"
        workflow.status = "running"
        _audit(db, execution, "execution_worker_started", {"total_steps": len(steps)})
        db.commit()

        by_number = {step.step_number: step for step in steps}
        # Validate dependencies against persisted records before running anything.
        for step in steps:
            for dependency in step.dependencies or []:
                if dependency not in by_number or dependency == step.step_number:
                    raise RuntimeError(f"Invalid persisted dependency {dependency} for step {step.step_number}")

        ordered: list[WorkflowStep] = []
        remaining = set(by_number)
        while remaining:
            ready = sorted(
                number for number in remaining
                if all(by_number[d].step_number not in remaining for d in (by_number[number].dependencies or []))
            )
            if not ready:
                raise RuntimeError("Persisted workflow contains a dependency cycle")
            for number in ready:
                ordered.append(by_number[number])
                remaining.remove(number)

        max_attempts = max(1, int(os.getenv("WEBINTENTOS_SAFE_STEP_ATTEMPTS", "3")))
        for step in ordered:
            db.refresh(step)
            if step.status == "completed":
                continue
            deps = step.dependencies or []
            failed_deps = [d for d in deps if by_number[d].status != "completed"]
            if failed_deps:
                step.status = "blocked"
                step.error = f"Blocked by unsuccessful prerequisite steps: {failed_deps}"
                step.completed_at = utc_now()
                _audit(db, execution, "operation_blocked", {"step": step.step_number, "dependencies": failed_deps})
                _persist_results(db, execution, steps)
                db.commit()
                continue

            tool = get_tool(step.tool_name)
            retry_safe = bool(tool.get("retry_policy") == "safe" and not tool.get("side_effect"))
            # A process may die after a side effect but before persisting its
            # result. Never replay an interrupted non-idempotent operation.
            if step.status in {"running", "failed"} and not retry_safe:
                step.status = "failed"
                step.error = "Non-retry-safe operation was interrupted or failed; outcome requires manual reconciliation."
                step.completed_at = utc_now()
                _audit(db, execution, "operation_interrupted_needs_review", {"step": step.step_number, "tool": step.tool_name})
                _persist_results(db, execution, steps)
                db.commit()
                continue
            attempts = max_attempts if retry_safe else 1
            step.status = "running"
            step.started_at = step.started_at or utc_now()
            step.error = None
            _audit(db, execution, "operation_started", {"step": step.step_number, "tool": step.tool_name})
            db.commit()

            last_error = None
            outputs = {
                number: by_number[number].output_data
                for number in deps
                if by_number[number].status == "completed"
            }
            try:
                resolved_parameters = resolve_step_references(
                    step.input_data or {}, outputs, set(deps)
                )
            except ValueError as exc:
                resolved_parameters = None
                last_error = str(exc)
            for attempt in range(1, attempts + 1) if last_error is None else []:
                try:
                    result = execute_tool(step.tool_name, parameters=resolved_parameters)
                    step.output_data = result
                    step.status = "completed"
                    step.error = None
                    step.completed_at = utc_now()
                    _audit(db, execution, "operation_completed", {"step": step.step_number, "attempt": attempt})
                    last_error = None
                    break
                except Exception as exc:  # tool failure is persisted, not swallowed
                    last_error = str(exc)
                    if attempt < attempts:
                        _audit(db, execution, "operation_retry_scheduled", {
                            "step": step.step_number, "attempt": attempt,
                            "max_attempts": attempts, "error": last_error,
                        })
                        db.commit()
                        time.sleep(min(2 ** (attempt - 1), 5))

            if last_error is not None:
                step.status = "failed"
                step.error = last_error[:4000]
                step.completed_at = utc_now()
                _audit(db, execution, "operation_failed", {"step": step.step_number, "error": last_error[:1000]})

            _persist_results(db, execution, steps)
            db.commit()

        failed = [s.step_number for s in steps if s.status == "failed"]
        blocked = [s.step_number for s in steps if s.status == "blocked"]
        if failed or blocked:
            execution.status = "failed"
            workflow.status = "failed"
            execution.error = f"Failed steps: {failed}; blocked steps: {blocked}"
            final_action = "execution_failed"
        else:
            execution.status = "completed"
            workflow.status = "completed"
            execution.error = None
            final_action = "execution_completed"
        execution.completed_at = utc_now()
        _persist_results(db, execution, steps)
        _audit(db, execution, final_action, {
            "completed_steps": sum(s.status == "completed" for s in steps),
            "failed_steps": failed,
            "blocked_steps": blocked,
        })
        db.commit()
        return {"execution_id": execution_id, "status": execution.status}
    except Exception as exc:
        db.rollback()
        execution = db.get(Execution, execution_id)
        if execution is not None:
            workflow = db.get(Workflow, execution.workflow_id)
            execution.error = f"Worker error: {str(exc)[:1000]}"
            # The outer database queue records bounded retries and terminal failure.
            _audit(db, execution, "execution_worker_error", {"error": str(exc)[:1000]})
            db.commit()
        raise
    finally:
        db.close()

