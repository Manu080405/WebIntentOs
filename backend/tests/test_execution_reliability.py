
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Workflow, Execution, WorkflowStep
from app.services.execution_state import claim_execution


def create_test_database(path):
    engine = create_engine(
        f"sqlite:///{path.as_posix()}",
        connect_args={
            "check_same_thread": False,
            "timeout": 15,
        },
    )

    SessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=engine)

    return engine, SessionLocal


def create_approved_workflow(SessionLocal):
    with SessionLocal() as db:
        workflow = Workflow(
            objective="Concurrent payment investigation",
            status="approved",
            plan={"steps": []},
        )
        db.add(workflow)
        db.commit()
        db.refresh(workflow)
        return workflow.id


def test_only_one_concurrent_request_can_claim_workflow(tmp_path):
    engine, SessionLocal = create_test_database(
        tmp_path / "concurrency_test.db"
    )

    try:
        workflow_id = create_approved_workflow(SessionLocal)

        steps = [
            {
                "step": 1,
                "tool": "fetch_failed_transactions",
                "parameters": {},
            },
            {
                "step": 2,
                "tool": "analyze_failure_reasons",
                "parameters": {},
            },
        ]

        barrier = Barrier(2)

        def attempt_claim():
            with SessionLocal() as db:
                barrier.wait(timeout=10)
                result = claim_execution(db, workflow_id, steps)
                return result is not None

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(attempt_claim),
                executor.submit(attempt_claim),
            ]

            results = [future.result(timeout=20) for future in futures]

        assert results.count(True) == 1
        assert results.count(False) == 1

        with SessionLocal() as db:
            workflow = db.get(Workflow, workflow_id)

            executions = db.scalars(
                select(Execution).where(
                    Execution.workflow_id == workflow_id
                )
            ).all()

            assert workflow.status == "running"
            assert len(executions) == 1

            persisted_steps = db.scalars(
                select(WorkflowStep).where(
                    WorkflowStep.execution_id == executions[0].id
                )
            ).all()

            assert len(persisted_steps) == 2

    finally:
        engine.dispose()


def test_failed_commit_rolls_back_execution_claim(tmp_path, monkeypatch):
    engine, SessionLocal = create_test_database(
        tmp_path / "rollback_test.db"
    )

    try:
        workflow_id = create_approved_workflow(SessionLocal)

        steps = [
            {
                "step": 1,
                "tool": "fetch_failed_transactions",
                "parameters": {},
            }
        ]

        with SessionLocal() as db:

            def fail_commit():
                raise RuntimeError("Simulated database commit failure")

            monkeypatch.setattr(db, "commit", fail_commit)

            with pytest.raises(RuntimeError, match="Simulated database commit failure"):
                claim_execution(db, workflow_id, steps)

        with SessionLocal() as db:
            workflow = db.get(Workflow, workflow_id)

            executions = db.scalars(
                select(Execution).where(
                    Execution.workflow_id == workflow_id
                )
            ).all()

            assert workflow.status == "approved"
            assert len(executions) == 0

    finally:
        engine.dispose()
