"""Start the persistent database-backed worker: python worker.py"""
from __future__ import annotations

import os
import signal
import time
import traceback

from app.database import SessionLocal
from app.models import AuditLog, Execution, Workflow
from app.services.queueing import (
    claim_next_job,
    find_exhausted_expired_jobs,
    mark_job_completed,
    mark_job_failed_or_retry,
    worker_identity,
)
from app.workers.execution_worker import run_execution_job, utc_now

_STOP = False


def _stop(*_args):
    global _STOP
    _STOP = True


def _mark_terminal_failure(execution_id: int, error: str) -> None:
    db = SessionLocal()
    try:
        execution = db.get(Execution, execution_id)
        if execution is None or execution.status in {"completed", "failed", "cancelled"}:
            return
        workflow = db.get(Workflow, execution.workflow_id)
        execution.status = "failed"
        execution.error = f"Background worker exhausted retries: {error}"[:4000]
        execution.completed_at = utc_now()
        if workflow is not None:
            workflow.status = "failed"
        db.add(AuditLog(
            workflow_id=execution.workflow_id,
            execution_id=execution.id,
            action="execution_worker_exhausted",
            details={"error": error[:1000]},
            created_at=utc_now(),
        ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main():
    signal.signal(signal.SIGINT, _stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _stop)

    worker_id = worker_identity()
    poll_seconds = max(0.2, float(os.getenv("WEBINTENTOS_WORKER_POLL_SECONDS", "1")))
    lease_seconds = max(60, int(os.getenv("WEBINTENTOS_JOB_LEASE_SECONDS", "1800")))
    print(f"WebIntentOS database worker started: {worker_id}")
    print("Queue backend: SQLAlchemy database (Redis is not required)")

    while not _STOP:
        try:
            for exhausted_execution_id in find_exhausted_expired_jobs():
                _mark_terminal_failure(exhausted_execution_id, "Worker lease expired after maximum attempts.")
            execution_id = claim_next_job(worker_id, lease_seconds=lease_seconds)
            if execution_id is None:
                time.sleep(poll_seconds)
                continue
            print(f"Processing execution {execution_id}")
            try:
                result = run_execution_job(execution_id)
                mark_job_completed(execution_id)
                print(f"Execution {execution_id}: {result.get('status', 'processed')}")
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                print(f"Execution {execution_id} worker error: {error}")
                retry_scheduled = mark_job_failed_or_retry(execution_id, error)
                if not retry_scheduled:
                    _mark_terminal_failure(execution_id, error)
        except Exception:
            traceback.print_exc()
            time.sleep(min(poll_seconds * 3, 10))

    print("WebIntentOS worker stopped")


if __name__ == "__main__":
    main()
