
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Workflow,
    Execution,
    WorkflowStep,
    AuditLog,
)


def utc_now():
    return datetime.now(timezone.utc)


class ExecutionClaimError(Exception):
    """Raised when an execution claim cannot be completed."""


class IdempotencyConflictError(Exception):
    """Raised when an idempotency key is reused with a different request."""


def _find_existing_execution(
    db: Session,
    workflow_id: int,
    idempotency_key: str,
) -> Execution | None:
    return db.execute(
        select(Execution).where(
            Execution.workflow_id == workflow_id,
            Execution.idempotency_key == idempotency_key,
        )
    ).scalar_one_or_none()


def claim_execution(
    db: Session,
    workflow_id: int,
    steps: list[dict[str, Any]],
    idempotency_key: str | None = None,
    request_hash: str | None = None,
) -> tuple[int, list[WorkflowStep]] | None:
    """
    Atomically claim an approved workflow.

    Returns:
        (execution_id, step_records) for a new execution.
        (execution_id, []) for an idempotent replay.
        None when the workflow cannot be claimed.

    Raises:
        IdempotencyConflictError if the key exists with a different hash.
    """

    if idempotency_key is not None and not request_hash:
        raise ValueError("request_hash is required with an idempotency key")

    try:
        # Check for an existing request before attempting a new claim.
        if idempotency_key is not None:
            existing = _find_existing_execution(
                db,
                workflow_id,
                idempotency_key,
            )

            if existing is not None:
                if existing.request_hash != request_hash:
                    db.rollback()
                    raise IdempotencyConflictError(
                        "Idempotency key was already used with a different request."
                    )

                existing_id = existing.id
                db.rollback()
                return existing_id, []

        # Only one request can transition approved -> running.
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

            # A concurrent request may have created the execution
            # while this request was waiting for the update.
            if idempotency_key is not None:
                existing = _find_existing_execution(
                    db,
                    workflow_id,
                    idempotency_key,
                )

                if existing is not None:
                    if existing.request_hash != request_hash:
                        db.rollback()
                        raise IdempotencyConflictError(
                            "Idempotency key was already used with a different request."
                        )

                    existing_id = existing.id
                    db.rollback()
                    return existing_id, []

            return None

        execution = Execution(
            workflow_id=workflow_id,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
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
                dependencies=step.get("depends_on", []),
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
                    "idempotency_key": idempotency_key,
                },
                created_at=utc_now(),
            )
        )

        db.commit()

        return execution.id, step_records

    except IntegrityError:
        db.rollback()

        # A uniqueness conflict can occur if another request
        # inserted the same workflow/key pair concurrently.
        if idempotency_key is not None:
            existing = _find_existing_execution(
                db,
                workflow_id,
                idempotency_key,
            )

            if existing is not None:
                if existing.request_hash != request_hash:
                    db.rollback()
                    raise IdempotencyConflictError(
                        "Idempotency key was already used with a different request."
                    )

                existing_id = existing.id
                db.rollback()
                return existing_id, []

        raise

    except IdempotencyConflictError:
        raise

    except Exception:
        db.rollback()
        raise
