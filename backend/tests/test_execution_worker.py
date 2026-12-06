from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Workflow, Execution, WorkflowStep
from app.workers import execution_worker


def make_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine, sessionmaker(bind=engine, autoflush=False, autocommit=False)


def seed_execution(Session):
    with Session() as db:
        workflow = Workflow(objective="worker test", status="queued", plan={"steps": []})
        db.add(workflow)
        db.flush()
        execution = Execution(workflow_id=workflow.id, status="queued", results=[])
        db.add(execution)
        db.flush()
        db.add_all([
            WorkflowStep(execution_id=execution.id, step_number=1, tool_name="fetch_failed_transactions", dependencies=[], input_data={}, status="pending"),
            WorkflowStep(execution_id=execution.id, step_number=2, tool_name="analyze_failure_reasons", dependencies=[1], input_data={}, status="pending"),
            WorkflowStep(execution_id=execution.id, step_number=3, tool_name="compare_transactions", dependencies=[], input_data={}, status="pending"),
        ])
        db.commit()
        return execution.id, workflow.id


def test_worker_persists_completed_dag_steps(monkeypatch):
    engine, Session = make_session()
    try:
        execution_id, workflow_id = seed_execution(Session)
        monkeypatch.setattr(execution_worker, "SessionLocal", Session)
        monkeypatch.setattr(execution_worker, "execute_tool", lambda name, parameters=None: {"tool": name})
        result = execution_worker.run_execution_job(execution_id)
        assert result["status"] == "completed"
        with Session() as db:
            execution = db.get(Execution, execution_id)
            workflow = db.get(Workflow, workflow_id)
            steps = db.query(WorkflowStep).filter_by(execution_id=execution_id).order_by(WorkflowStep.step_number).all()
            assert execution.status == "completed"
            assert workflow.status == "completed"
            assert [step.status for step in steps] == ["completed", "completed", "completed"]
            assert steps[1].dependencies == [1]
    finally:
        engine.dispose()


def test_worker_blocks_dependents_but_runs_independent_branch(monkeypatch):
    engine, Session = make_session()
    try:
        execution_id, _ = seed_execution(Session)
        monkeypatch.setattr(execution_worker, "SessionLocal", Session)
        def fake_execute(name, parameters=None):
            if name == "fetch_failed_transactions":
                raise RuntimeError("simulated failure")
            return {"tool": name}
        monkeypatch.setattr(execution_worker, "execute_tool", fake_execute)
        result = execution_worker.run_execution_job(execution_id)
        assert result["status"] == "failed"
        with Session() as db:
            steps = db.query(WorkflowStep).filter_by(execution_id=execution_id).order_by(WorkflowStep.step_number).all()
            assert [step.status for step in steps] == ["failed", "blocked", "completed"]
    finally:
        engine.dispose()


def test_worker_resolves_only_declared_step_output_references(monkeypatch):
    engine, Session = make_session()
    try:
        with Session() as db:
            workflow = Workflow(objective="data flow test", status="queued", plan={"steps": []})
            db.add(workflow)
            db.flush()
            execution = Execution(workflow_id=workflow.id, status="queued", results=[])
            db.add(execution)
            db.flush()
            db.add_all([
                WorkflowStep(execution_id=execution.id, step_number=1, tool_name="generate_report", dependencies=[], input_data={}, status="pending"),
                WorkflowStep(execution_id=execution.id, step_number=2, tool_name="slack_send_notification", dependencies=[1], input_data={"channel": "C123", "text": "Report: {{step:1.title}}"}, status="pending"),
            ])
            db.commit()
            execution_id = execution.id
        monkeypatch.setattr(execution_worker, "SessionLocal", Session)
        calls = []
        def fake_execute(name, parameters=None):
            calls.append((name, parameters))
            if name == "generate_report":
                return {"title": "Payment investigation"}
            return {"ok": True}
        monkeypatch.setattr(execution_worker, "execute_tool", fake_execute)
        result = execution_worker.run_execution_job(execution_id)
        assert result["status"] == "completed"
        assert calls[1][1]["text"] == "Report: Payment investigation"
    finally:
        engine.dispose()


def test_step_reference_cannot_read_non_dependency_output():
    import pytest
    with pytest.raises(ValueError, match="not a declared dependency"):
        execution_worker.resolve_step_references(
            "{{step:9.secret}}", {9: {"secret": "value"}}, set()
        )
