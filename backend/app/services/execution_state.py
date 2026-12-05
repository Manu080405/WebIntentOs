
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Workflow, Execution, WorkflowStep, AuditLog


def utc_now():
    return datetime.now(timezone.utc)


class ExecutionClaimError(Exception):
    """Raised when an execution cannot be claimed."""


def claim_execution(
    db: Session,
    workflow_id: int,
    steps: list[dict[str, Any]],
) -> tuple[int, list[WorkflowStep]] | None:
    """
    Atomically claim an approved workflow and create its execution.

    Returns:
        (execution_id, step_records) when successful.
        None when another request has already claimed the workflow.

    The workflow transition, execution creation, step creation,
    and initial audit event share one database transaction.
    """

    try:
        # Conditional UPDATE: only one request can change
        # an approved workflow to running.
        result = db.execute(
            update(Workflow)
            .where(
                Workflow.id == workflow_id,
                Workflow.status == "approved",
            )
            .values(status="running")
            .execution_options(synchronize_session=False)
        )

        if result.rowcount != 1:
            db.rollback()
            return None

        execution = Execution(
            workflow_id=workflow_id,
            status="running",
            started_at=utc_now(),
            results=[],
        )

        db.add(execution)
        db.flush()

        step_records = []

        for step in steps:
            record = WorkflowStep(
                execution_id=execution.id,
                step_number=step["step"],
                tool_name=step["tool"],
                status="pending",
                input_data=step["parameters"],
                output_data=None,
                error=None,
            )

            db.add(record)
            step_records.append(record)

        db.add(
            AuditLog(
                workflow_id=workflow_id,
                execution_id=execution.id,
                action="execution_started",
                details={
                    "total_steps": len(steps),
                },
                created_at=utc_now(),
            )
        )

        # Persist everything together.
        db.commit()

        return execution.id, step_records

    except Exception:
        db.rollback()
        raise
