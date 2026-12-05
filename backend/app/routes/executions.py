
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Workflow, Execution, AuditLog
from app.services.executor import execute_tool
from app.services.permissions import validate_plan


router = APIRouter(
    prefix="/executions",
    tags=["Executions"]
)


def utc_now():
    return datetime.now(timezone.utc)


def add_audit_log(
    db: Session,
    workflow_id: int,
    execution_id: int,
    action: str,
    details: dict[str, Any] | None = None
):
    """
    Create an audit event linked to both
    the workflow and its specific execution.
    """

    audit_log = AuditLog(
        workflow_id=workflow_id,
        execution_id=execution_id,
        action=action,
        details=details or {},
        created_at=utc_now()
    )

    db.add(audit_log)

    return audit_log


@router.post("/{workflow_id}/run")
def run_workflow(
    workflow_id: int,
    db: Session = Depends(get_db)
):
    """
    Execute an approved workflow.

    Each execution receives its own audit trail.
    Individual step results are persisted immediately.
    """

    # --------------------------------------------------
    # 1. Fetch workflow
    # --------------------------------------------------

    workflow = db.query(Workflow).filter(
        Workflow.id == workflow_id
    ).first()

    if not workflow:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found"
        )

    # --------------------------------------------------
    # 2. Verify workflow approval
    # --------------------------------------------------

    if workflow.status != "approved":
        raise HTTPException(
            status_code=409,
            detail="Workflow must be approved before execution"
        )

    # --------------------------------------------------
    # 3. Validate workflow plan
    # --------------------------------------------------

    if not isinstance(workflow.plan, dict):
        raise HTTPException(
            status_code=400,
            detail="Workflow has no valid execution plan"
        )

    validation = validate_plan(workflow.plan)

    if not validation["allowed"]:
        raise HTTPException(
            status_code=403,
            detail=validation["errors"]
        )

    steps = workflow.plan.get("steps")

    if not isinstance(steps, list) or not steps:
        raise HTTPException(
            status_code=400,
            detail="Workflow contains no executable steps"
        )

    # Validate step structure before creating an execution.
    for step in steps:
        if (
            not isinstance(step, dict)
            or not isinstance(step.get("step"), int)
            or not isinstance(step.get("tool"), str)
        ):
            raise HTTPException(
                status_code=400,
                detail="Workflow contains an invalid step definition"
            )

    # --------------------------------------------------
    # 4. Create execution
    # --------------------------------------------------

    execution = Execution(
        workflow_id=workflow.id,
        status="running",
        started_at=utc_now(),
        results=[]
    )

    db.add(execution)

    workflow.status = "running"

    # Assign execution ID before creating audit events.
    db.flush()

    add_audit_log(
        db=db,
        workflow_id=workflow.id,
        execution_id=execution.id,
        action="execution_started",
        details={
            "total_steps": len(steps)
        }
    )

    db.commit()
    db.refresh(execution)

    results = []

    # --------------------------------------------------
    # 5. Execute workflow steps
    # --------------------------------------------------

    for step in steps:

        step_number = step["step"]
        tool_name = step["tool"]

        # ----------------------------------------------
        # Operation started
        # ----------------------------------------------

        add_audit_log(
            db=db,
            workflow_id=workflow.id,
            execution_id=execution.id,
            action="operation_started",
            details={
                "step": step_number,
                "tool": tool_name
            }
        )

        db.commit()

        try:

            # ------------------------------------------
            # Execute registered operation
            # ------------------------------------------

            result = execute_tool(tool_name)

            step_result = {
                "step": step_number,
                "tool": tool_name,
                "status": "completed",
                "result": result
            }

            results.append(step_result)

            # ------------------------------------------
            # Persist step result
            # ------------------------------------------

            execution.results = list(results)

            add_audit_log(
                db=db,
                workflow_id=workflow.id,
                execution_id=execution.id,
                action="operation_completed",
                details={
                    "step": step_number,
                    "tool": tool_name
                }
            )

            db.commit()

        except Exception as exc:

            # ------------------------------------------
            # Roll back failed transaction
            # ------------------------------------------

            db.rollback()

            # Reload database objects after rollback.
            execution = db.query(Execution).filter(
                Execution.id == execution.id
            ).first()

            workflow = db.query(Workflow).filter(
                Workflow.id == workflow_id
            ).first()

            if execution is None or workflow is None:
                raise HTTPException(
                    status_code=500,
                    detail="Execution state could not be recovered"
                )

            error_message = str(exc)

            # ------------------------------------------
            # Record failed step
            # ------------------------------------------

            results.append({
                "step": step_number,
                "tool": tool_name,
                "status": "failed",
                "error": error_message
            })

            execution.results = list(results)
            execution.status = "failed"
            execution.error = error_message
            execution.completed_at = utc_now()

            workflow.status = "failed"

            add_audit_log(
                db=db,
                workflow_id=workflow.id,
                execution_id=execution.id,
                action="operation_failed",
                details={
                    "step": step_number,
                    "tool": tool_name,
                    "error": error_message
                }
            )

            add_audit_log(
                db=db,
                workflow_id=workflow.id,
                execution_id=execution.id,
                action="execution_failed",
                details={
                    "failed_step": step_number,
                    "total_steps": len(steps)
                }
            )

            db.commit()

            return {
                "execution_id": execution.id,
                "workflow_id": workflow.id,
                "status": "failed",
                "total_steps": len(steps),
                "results": results,
                "error": error_message
            }

    # --------------------------------------------------
    # 6. Complete execution
    # --------------------------------------------------

    execution.results = list(results)
    execution.status = "completed"
    execution.completed_at = utc_now()

    workflow.status = "completed"

    add_audit_log(
        db=db,
        workflow_id=workflow.id,
        execution_id=execution.id,
        action="execution_completed",
        details={
            "total_steps": len(results)
        }
    )

    db.commit()

    return {
        "execution_id": execution.id,
        "workflow_id": workflow.id,
        "status": "completed",
        "total_steps": len(results),
        "results": results
    }


# ======================================================
# GET EXECUTION DETAILS
# ======================================================

@router.get("/{execution_id}")
def get_execution(
    execution_id: int,
    db: Session = Depends(get_db)
):

    execution = db.query(Execution).filter(
        Execution.id == execution_id
    ).first()

    if not execution:
        raise HTTPException(
            status_code=404,
            detail="Execution not found"
        )

    return {
        "execution_id": execution.id,
        "workflow_id": execution.workflow_id,
        "status": execution.status,
        "results": execution.results,
        "error": execution.error,
        "started_at": execution.started_at,
        "completed_at": execution.completed_at
    }


# ======================================================
# GET EXECUTION-SPECIFIC AUDIT HISTORY
# ======================================================

@router.get("/{execution_id}/audit")
def get_execution_audit(
    execution_id: int,
    db: Session = Depends(get_db)
):

    execution = db.query(Execution).filter(
        Execution.id == execution_id
    ).first()

    if not execution:
        raise HTTPException(
            status_code=404,
            detail="Execution not found"
        )

    logs = db.query(AuditLog).filter(
        AuditLog.execution_id == execution_id
    ).order_by(
        AuditLog.created_at.asc(),
        AuditLog.id.asc()
    ).all()

    return {
        "execution_id": execution.id,
        "workflow_id": execution.workflow_id,
        "total_events": len(logs),
        "events": [
            {
                "id": log.id,
                "action": log.action,
                "details": log.details,
                "created_at": log.created_at
            }
            for log in logs
        ]
    }
