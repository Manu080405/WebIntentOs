from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import BackgroundJob, Execution, Workflow
import app.services.queueing as queueing


def isolated_queue(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    monkeypatch.setattr(queueing, "SessionLocal", factory)
    db = factory()
    workflow = Workflow(objective="queue test", status="approved", plan={"steps": []})
    db.add(workflow)
    db.flush()
    execution = Execution(workflow_id=workflow.id, status="queued", results=[])
    db.add(execution)
    db.commit()
    execution_id = execution.id
    db.close()
    return engine, factory, execution_id


def test_enqueue_is_idempotent(monkeypatch):
    engine, _, execution_id = isolated_queue(monkeypatch)
    first = queueing.enqueue_execution(execution_id)
    second = queueing.enqueue_execution(execution_id)
    assert first.id == second.id
    assert second.status == "queued"
    engine.dispose()


def test_worker_claims_job_once(monkeypatch):
    engine, _, execution_id = isolated_queue(monkeypatch)
    queueing.enqueue_execution(execution_id)
    claimed = queueing.claim_next_job("worker-a", lease_seconds=60)
    assert claimed == execution_id
    assert queueing.claim_next_job("worker-b", lease_seconds=60) is None
    engine.dispose()


def test_retry_is_bounded(monkeypatch):
    engine, factory, execution_id = isolated_queue(monkeypatch)
    queueing.enqueue_execution(execution_id)
    queueing.claim_next_job("worker-a", lease_seconds=60)
    assert queueing.mark_job_failed_or_retry(execution_id, "temporary") is True
    db = factory()
    job = db.query(BackgroundJob).filter_by(execution_id=execution_id).one()
    assert job.status == "queued"
    job.available_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    job.max_attempts = 1
    db.commit()
    db.close()
    # Attempts already equals max_attempts, so it cannot be claimed again.
    assert queueing.claim_next_job("worker-b", lease_seconds=60) is None
    engine.dispose()
