
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Workflow, Execution, WorkflowStep
from app.routes import executions as execution_routes


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def setup_function():
    Base.metadata.create_all(bind=engine)


def teardown_function():
    Base.metadata.drop_all(bind=engine)


def create_approved_workflow():
    with TestingSessionLocal() as db:
        workflow = Workflow(
            objective="Test payment investigation",
            status="approved",
            plan={
                "steps": [
                    {
                        "step": 1,
                        "tool": "fetch_failed_transactions",
                        "parameters": {
                            "target_date": "2026-12-04"
                        },
                    },
                    {
                        "step": 2,
                        "tool": "analyze_failure_reasons",
                        "parameters": {
                            "target_date": "2026-12-04"
                        },
                    },
                ]
            },
        )

        db.add(workflow)
        db.commit()
        db.refresh(workflow)

        return workflow.id


def test_execution_api_completes_workflow(monkeypatch):
    monkeypatch.setattr(
        execution_routes,
        "validate_plan",
        lambda plan: {"allowed": True, "errors": []},
    )

    monkeypatch.setattr(
        execution_routes,
        "execute_tool",
        lambda tool_name, parameters=None: {
            "tool": tool_name,
            "success": True,
        },
    )

    workflow_id = create_approved_workflow()

    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/executions/{workflow_id}/run",
            headers={"Idempotency-Key": "test-execution-success-001"},
        )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert data["total_steps"] == 2

    with TestingSessionLocal() as db:
        workflow = db.get(Workflow, workflow_id)

        executions = db.scalars(
            select(Execution).where(
                Execution.workflow_id == workflow_id
            )
        ).all()

        assert workflow.status == "completed"
        assert len(executions) == 1
        assert executions[0].status == "completed"

        steps = db.scalars(
            select(WorkflowStep).where(
                WorkflowStep.execution_id == executions[0].id
            )
        ).all()

        assert len(steps) == 2
        assert all(step.status == "completed" for step in steps)


def test_same_idempotency_key_returns_existing_execution(monkeypatch):
    monkeypatch.setattr(
        execution_routes,
        "validate_plan",
        lambda plan: {"allowed": True, "errors": []},
    )

    monkeypatch.setattr(
        execution_routes,
        "execute_tool",
        lambda tool_name, parameters=None: {"success": True},
    )

    workflow_id = create_approved_workflow()

    headers = {
        "Idempotency-Key": "test-idempotency-replay-001"
    }

    with TestClient(app) as client:
        first = client.post(
            f"/api/v1/executions/{workflow_id}/run",
            headers=headers,
        )

        second = client.post(
            f"/api/v1/executions/{workflow_id}/run",
            headers=headers,
        )

    assert first.status_code == 200
    assert second.status_code == 200

    first_data = first.json()
    second_data = second.json()

    assert first_data["execution_id"] == second_data["execution_id"]
    assert first_data["replayed"] is False
    assert second_data["replayed"] is True



def test_same_key_with_different_request_returns_409(monkeypatch):
    monkeypatch.setattr(
        execution_routes,
        "validate_plan",
        lambda plan: {"allowed": True, "errors": []},
    )

    monkeypatch.setattr(
        execution_routes,
        "execute_tool",
        lambda tool_name, parameters=None: {"success": True},
    )

    workflow_id = create_approved_workflow()
    headers = {"Idempotency-Key": "conflict-test-001"}

    with TestClient(app) as client:
        first = client.post(
            f"/api/v1/executions/{workflow_id}/run",
            headers=headers,
        )

        assert first.status_code == 200

        # Change the execution request after the first execution.
        with TestingSessionLocal() as db:
            workflow = db.get(Workflow, workflow_id)
            workflow.plan = {
                "steps": [
                    {
                        "step": 1,
                        "tool": "fetch_failed_transactions",
                        "parameters": {
                            "target_date": "2026-12-05"
                        },
                    }
                ]
            }
            db.commit()

        second = client.post(
            f"/api/v1/executions/{workflow_id}/run",
            headers=headers,
        )

    assert second.status_code == 409

    with TestingSessionLocal() as db:
        executions = db.scalars(
            select(Execution).where(
                Execution.workflow_id == workflow_id
            )
        ).all()

        assert len(executions) == 1


def test_missing_idempotency_key_returns_422():
    workflow_id = create_approved_workflow()

    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/executions/{workflow_id}/run"
        )

    assert response.status_code == 422


def test_different_key_cannot_execute_completed_workflow(monkeypatch):
    monkeypatch.setattr(
        execution_routes,
        "validate_plan",
        lambda plan: {"allowed": True, "errors": []},
    )

    monkeypatch.setattr(
        execution_routes,
        "execute_tool",
        lambda tool_name, parameters=None: {"success": True},
    )

    workflow_id = create_approved_workflow()

    with TestClient(app) as client:
        first = client.post(
            f"/api/v1/executions/{workflow_id}/run",
            headers={"Idempotency-Key": "different-key-001"},
        )

        second = client.post(
            f"/api/v1/executions/{workflow_id}/run",
            headers={"Idempotency-Key": "different-key-002"},
        )

    assert first.status_code == 200
    assert second.status_code == 409

    with TestingSessionLocal() as db:
        executions = db.scalars(
            select(Execution).where(
                Execution.workflow_id == workflow_id
            )
        ).all()

        assert len(executions) == 1
