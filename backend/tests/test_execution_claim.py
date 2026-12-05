
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Workflow, Execution, WorkflowStep, AuditLog
from app.services.execution_state import claim_execution


def create_test_database():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    return sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )


def test_claim_creates_execution_and_steps():
    SessionLocal = create_test_database()

    with SessionLocal() as db:
        workflow = Workflow(
            objective="Test workflow",
            status="approved",
            plan={},
        )

        db.add(workflow)
        db.commit()
        db.refresh(workflow)

        workflow_id = workflow.id

        steps = [
            {
                "step": 1,
                "tool": "fetch_failed_transactions",
                "parameters": {"target_date": "2026-12-04"},
            },
            {
                "step": 2,
                "tool": "analyze_failure_reasons",
                "parameters": {"target_date": "2026-12-04"},
            },
        ]

        result = claim_execution(db, workflow_id, steps)

        assert result is not None

        execution_id, step_records = result

        saved_workflow = db.get(Workflow, workflow_id)
        execution = db.get(Execution, execution_id)

        assert saved_workflow.status == "running"
        assert execution.status == "running"
        assert len(step_records) == 2

        saved_steps = db.scalars(
            select(WorkflowStep).where(
                WorkflowStep.execution_id == execution_id
            )
        ).all()

        assert len(saved_steps) == 2

        logs = db.scalars(
            select(AuditLog).where(
                AuditLog.execution_id == execution_id
            )
        ).all()

        assert len(logs) == 1
        assert logs[0].action == "execution_started"


def test_cannot_claim_same_workflow_twice():
    SessionLocal = create_test_database()

    with SessionLocal() as db:
        workflow = Workflow(
            objective="Duplicate execution test",
            status="approved",
            plan={},
        )

        db.add(workflow)
        db.commit()
        workflow_id = workflow.id

        steps = [
            {
                "step": 1,
                "tool": "fetch_failed_transactions",
                "parameters": {},
            }
        ]

        first = claim_execution(db, workflow_id, steps)
        second = claim_execution(db, workflow_id, steps)

        assert first is not None
        assert second is None

        executions = db.scalars(
            select(Execution).where(
                Execution.workflow_id == workflow_id
            )
        ).all()

        assert len(executions) == 1


def test_unapproved_workflow_cannot_be_claimed():
    SessionLocal = create_test_database()

    with SessionLocal() as db:
        workflow = Workflow(
            objective="Unapproved workflow",
            status="pending_approval",
            plan={},
        )

        db.add(workflow)
        db.commit()

        result = claim_execution(
            db,
            workflow.id,
            [
                {
                    "step": 1,
                    "tool": "fetch_failed_transactions",
                    "parameters": {},
                }
            ],
        )

        assert result is None

        executions = db.scalars(
            select(Execution).where(
                Execution.workflow_id == workflow.id
            )
        ).all()

        assert len(executions) == 0
