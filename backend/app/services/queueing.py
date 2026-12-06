"""SQLite/SQLAlchemy-backed persistent execution queue (no Redis required).

The database is the source of truth. API requests enqueue only an execution ID;
workers reload all execution data from SQLAlchemy before doing any work.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
import uuid

from sqlalchemy import and_, or_, update

from app.database import SessionLocal
from app.models import BackgroundJob


def utc_now():
    return datetime.now(timezone.utc)


def enqueue_execution(execution_id: int) -> BackgroundJob:
    """Create one durable job per execution; safe against duplicate enqueue."""
    db = SessionLocal()
    try:
        existing = db.query(BackgroundJob).filter(
            BackgroundJob.execution_id == execution_id
        ).one_or_none()
        if existing:
            if existing.status in {"queued", "running", "completed"}:
                return existing
            # Explicit requeue is only allowed for a failed queue record.
            existing.status = "queued"
            existing.attempts = 0
            existing.available_at = utc_now()
            existing.locked_until = None
            existing.worker_id = None
            existing.last_error = None
            existing.updated_at = utc_now()
            db.commit()
            db.refresh(existing)
            return existing

        job = BackgroundJob(
            execution_id=execution_id,
            status="queued",
            attempts=0,
            max_attempts=max(1, int(os.getenv("WEBINTENTOS_JOB_MAX_ATTEMPTS", "3"))),
            available_at=utc_now(),
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def claim_next_job(worker_id: str, lease_seconds: int = 300) -> int | None:
    """Atomically claim one due job, including jobs with expired worker leases."""
    db = SessionLocal()
    now = utc_now()
    try:
        candidate = db.query(BackgroundJob).filter(
            or_(
                and_(BackgroundJob.status == "queued", BackgroundJob.available_at <= now, BackgroundJob.attempts < BackgroundJob.max_attempts),
                and_(BackgroundJob.status == "running", BackgroundJob.locked_until < now, BackgroundJob.attempts < BackgroundJob.max_attempts),
            )
        ).order_by(BackgroundJob.created_at.asc(), BackgroundJob.id.asc()).first()
        if candidate is None:
            return None

        job_id = candidate.id
        claimed = db.execute(
            update(BackgroundJob)
            .where(
                BackgroundJob.id == job_id,
                or_(
                    and_(BackgroundJob.status == "queued", BackgroundJob.available_at <= now, BackgroundJob.attempts < BackgroundJob.max_attempts),
                    and_(BackgroundJob.status == "running", BackgroundJob.locked_until < now, BackgroundJob.attempts < BackgroundJob.max_attempts),
                ),
            )
            .values(
                status="running",
                attempts=BackgroundJob.attempts + 1,
                worker_id=worker_id,
                locked_until=now + timedelta(seconds=lease_seconds),
                updated_at=now,
            )
            .execution_options(synchronize_session=False)
        )
        db.commit()
        if claimed.rowcount != 1:
            return None
        db.refresh(candidate)
        return candidate.execution_id
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def mark_job_completed(execution_id: int) -> None:
    db = SessionLocal()
    try:
        job = db.query(BackgroundJob).filter_by(execution_id=execution_id).one_or_none()
        if job:
            job.status = "completed"
            job.locked_until = None
            job.worker_id = None
            job.last_error = None
            job.updated_at = utc_now()
            db.commit()
    finally:
        db.close()


def mark_job_failed_or_retry(execution_id: int, error: str) -> bool:
    """Schedule bounded exponential retry. Returns True when retry was queued."""
    db = SessionLocal()
    try:
        job = db.query(BackgroundJob).filter_by(execution_id=execution_id).one_or_none()
        if job is None:
            return False
        job.last_error = error[:4000]
        job.worker_id = None
        job.locked_until = None
        job.updated_at = utc_now()
        if job.attempts < job.max_attempts:
            delay = min(2 ** max(job.attempts - 1, 0), 60)
            job.status = "queued"
            job.available_at = utc_now() + timedelta(seconds=delay)
            db.commit()
            return True
        job.status = "failed"
        db.commit()
        return False
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def worker_identity() -> str:
    return f"webintentos-{os.getpid()}-{uuid.uuid4().hex[:8]}"


def find_exhausted_expired_jobs() -> list[int]:
    """Mark expired jobs that used all attempts as failed and return execution IDs."""
    db = SessionLocal()
    now = utc_now()
    try:
        rows = db.query(BackgroundJob).filter(
            BackgroundJob.status == "running",
            BackgroundJob.locked_until < now,
            BackgroundJob.attempts >= BackgroundJob.max_attempts,
        ).all()
        execution_ids = [row.execution_id for row in rows]
        for row in rows:
            row.status = "failed"
            row.worker_id = None
            row.locked_until = None
            row.last_error = row.last_error or "Worker lease expired after maximum attempts."
            row.updated_at = now
        db.commit()
        return execution_ids
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
