
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Workflow, Execution, AuditLog
from app.services.executor import execute_tool

router = APIRouter(prefix="/executions", tags=["Executions"])


@router.post("/{workflow_id}/run")
def run_workflow(
    workflow_id: int,
    db: Session = Depends(get_db)
):
    workflow = db.query(Workflow).filter(
        Workflow.id == workflow_id
    ).first()

    if not workflow:
        raise HTTPException(404, "Workflow not found")

    if workflow.status != "approved":
        raise HTTPException(409, "Workflow must be approved first")

    execution = Execution(
        workflow_id=workflow.id,
        status="running",
        started_at=datetime.now(timezone.utc),
        results=[]
    )

    db.add(execution)
    workflow.status = "running"
    db.commit()
    db.refresh(execution)

    results = []

    for step in workflow.plan["steps"]:
        try:
            result = execute_tool(step["tool"])

            results.append({
                "step": step["step"],
                "tool": step["tool"],
                "status": "completed",
                "result": result
            })

            db.add(AuditLog(
                workflow_id=workflow.id,
                action="operation_completed",
                details={
                    "execution_id": execution.id,
                    "tool": step["tool"]
                }
            ))

        except Exception as exc:
            results.append({
                "step": step["step"],
                "tool": step["tool"],
                "status": "failed",
                "error": str(exc)
            })

            execution.results = results
            execution.status = "failed"
            execution.error = str(exc)
            execution.completed_at = datetime.now(timezone.utc)
            workflow.status = "failed"

            db.add(AuditLog(
                workflow_id=workflow.id,
                action="operation_failed",
                details={
                    "execution_id": execution.id,
                    "tool": step["tool"],
                    "error": str(exc)
                }
            ))

            db.commit()

            return {
                "execution_id": execution.id,
                "status": "failed",
                "results": results
            }

    execution.results = results
    execution.status = "completed"
    execution.completed_at = datetime.now(timezone.utc)
    workflow.status = "completed"

    db.add(AuditLog(
        workflow_id=workflow.id,
        action="workflow_completed",
        details={"execution_id": execution.id}
    ))

    db.commit()

    return {
        "execution_id": execution.id,
        "workflow_id": workflow.id,
        "status": "completed",
        "total_steps": len(results),
        "results": results
    }


@router.get("/{execution_id}")
def get_execution(
    execution_id: int,
    db: Session = Depends(get_db)
):
    execution = db.query(Execution).filter(
        Execution.id == execution_id
    ).first()

    if not execution:
        raise HTTPException(404, "Execution not found")

    return {
        "execution_id": execution.id,
        "workflow_id": execution.workflow_id,
        "status": execution.status,
        "results": execution.results,
        "error": execution.error,
        "started_at": execution.started_at,
        "completed_at": execution.completed_at
    }


@router.get("/{execution_id}/audit")
def get_execution_audit(
    execution_id: int,
    db: Session = Depends(get_db)
):
    execution = db.query(Execution).filter(
        Execution.id == execution_id
    ).first()

    if not execution:
        raise HTTPException(404, "Execution not found")

    logs = db.query(AuditLog).filter(
        AuditLog.workflow_id == execution.workflow_id
    ).order_by(AuditLog.created_at.asc()).all()

    return {
        "execution_id": execution.id,
        "total_events": len(logs),
        "events": [
            {
                "action": log.action,
                "details": log.details,
                "created_at": log.created_at
            }
            for log in logs
        ]
    }
