
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Workflow, Execution, WorkflowStep, User
from app.services.auth import get_current_user
from app.workers import execution_worker
from types import SimpleNamespace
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
app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=1, role="admin", is_active=True)


def setup_function():
    Base.metadata.create_all(bind=engine)


def teardown_function():
    Base.metadata.drop_all(bind=engine)


def create_approved_workflow():
    with TestingSessionLocal() as db:
        if db.get(User, 1) is None:
            db.add(User(id=1, email="test@example.com", password_hash="test-hash", role="admin", is_active=True))
            db.commit()
        workflow = Workflow(
            owner_id=1,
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
    monkeypatch.setattr(execution_routes, "enqueue_execution", lambda execution_id: SimpleNamespace(id=f"test-{execution_id}"))
    monkeypatch.setattr(execution_worker, "SessionLocal", TestingSessionLocal)

    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/executions/{workflow_id}/run",
            headers={"Idempotency-Key": "test-execution-success-001"},
        )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "queued"
    assert data["total_steps"] == 2
    execution_worker.run_execution_job(data["execution_id"])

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
    monkeypatch.setattr(execution_routes, "enqueue_execution", lambda execution_id: SimpleNamespace(id=f"test-{execution_id}"))
    monkeypatch.setattr(execution_worker, "SessionLocal", TestingSessionLocal)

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
    assert first_data["status"] == "queued"
    execution_worker.run_execution_job(first_data["execution_id"])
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
    monkeypatch.setattr(execution_routes, "enqueue_execution", lambda execution_id: SimpleNamespace(id=f"test-{execution_id}"))
    monkeypatch.setattr(execution_worker, "SessionLocal", TestingSessionLocal)
    headers = {"Idempotency-Key": "conflict-test-001"}

    with TestClient(app) as client:
        first = client.post(
            f"/api/v1/executions/{workflow_id}/run",
            headers=headers,
        )

        assert first.status_code == 200
        execution_worker.run_execution_job(first.json()["execution_id"])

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
    monkeypatch.setattr(execution_routes, "enqueue_execution", lambda execution_id: SimpleNamespace(id=f"test-{execution_id}"))
    monkeypatch.setattr(execution_worker, "SessionLocal", TestingSessionLocal)

    with TestClient(app) as client:
        first = client.post(
            f"/api/v1/executions/{workflow_id}/run",
            headers={"Idempotency-Key": "different-key-001"},
        )
        execution_worker.run_execution_job(first.json()["execution_id"])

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


def test_execution_details_are_not_visible_to_another_owner():
    with TestingSessionLocal() as db:
        if db.get(User, 1) is None:
            db.add(User(id=1, email="owner@example.com", password_hash="hash", role="admin", is_active=True))
        if db.get(User, 2) is None:
            db.add(User(id=2, email="other@example.com", password_hash="hash", role="member", is_active=True))
        db.flush()
        workflow = Workflow(owner_id=2, objective="private workflow", status="completed", plan={"steps": []})
        db.add(workflow)
        db.flush()
        execution = Execution(workflow_id=workflow.id, status="completed", results=[])
        db.add(execution)
        db.commit()
        execution_id = execution.id

    with TestClient(app) as client:
        response = client.get(f"/api/v1/executions/{execution_id}")

    assert response.status_code == 404


def test_workflow_approval_is_not_available_to_another_owner():
    with TestingSessionLocal() as db:
        if db.get(User, 1) is None:
            db.add(User(id=1, email="owner@example.com", password_hash="hash", role="admin", is_active=True))
        if db.get(User, 2) is None:
            db.add(User(id=2, email="other@example.com", password_hash="hash", role="member", is_active=True))
        db.flush()
        workflow = Workflow(owner_id=2, objective="private workflow", status="pending_approval", plan={"steps": []})
        db.add(workflow)
        db.commit()
        workflow_id = workflow.id

    with TestClient(app) as client:
        response = client.post(f"/api/v1/workflows/{workflow_id}/approve")

    assert response.status_code == 404
