
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Workflow,
    Execution,
    WorkflowStep,
    AuditLog,
)
from app.services.executor import (
    execute_tool,
    get_tool_metadata,
)
from app.services.permissions import validate_plan
from app.services.execution_state import claim_execution


router = APIRouter(
    prefix="/executions",
    tags=["Executions"],
)


# ======================================================
# UTILITIES
# ======================================================

def utc_now():
    return datetime.now(timezone.utc)


def add_audit_log(
    db: Session,
    workflow_id: int,
    execution_id: int,
    action: str,
    details: dict[str, Any] | None = None,
):
    log = AuditLog(
        workflow_id=workflow_id,
        execution_id=execution_id,
        action=action,
        details=details or {},
        created_at=utc_now(),
    )

    db.add(log)

    return log


def serialize_step(step: WorkflowStep):
    return {
        "id": step.id,
        "step": step.step_number,
        "tool": step.tool_name,
        "status": step.status,
        "input": step.input_data,
        "output": step.output_data,
        "error": step.error,
        "created_at": step.created_at,
        "started_at": step.started_at,
        "completed_at": step.completed_at,
    }


# ======================================================
# PLAN VALIDATION
# ======================================================

def validate_execution_steps(steps: list):
    """
    Validate step structure, registered tools,
    and supported operation parameters before execution.
    """

    normalized_steps = []
    step_numbers = []

    for step in steps:

        if not isinstance(step, dict):
            raise HTTPException(
                status_code=400,
                detail="Invalid workflow step definition",
            )

        step_number = step.get("step")
        tool_name = step.get("tool")
        parameters = step.get("parameters", {})

        if (
            not isinstance(step_number, int)
            or isinstance(step_number, bool)
            or step_number < 1
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid workflow step number",
            )

        if (
            not isinstance(tool_name, str)
            or not tool_name.strip()
        ):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid tool name in step {step_number}",
            )

        if not isinstance(parameters, dict):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Parameters for step {step_number} "
                    "must be an object"
                ),
            )

        # Confirm that the tool exists in the registry.

        try:
            metadata = get_tool_metadata(tool_name)

        except ValueError:
            raise HTTPException(
                status_code=403,
                detail=f"Unregistered tool: {tool_name}",
            )

        # Validate parameter names.

        allowed_parameters = set(metadata["parameters"])
        supplied_parameters = set(parameters.keys())

        unsupported_parameters = (
            supplied_parameters - allowed_parameters
        )

        if unsupported_parameters:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": (
                        f"Unsupported parameters for {tool_name}"
                    ),
                    "parameters": sorted(unsupported_parameters),
                },
            )

        step_numbers.append(step_number)

        normalized_steps.append({
            "step": step_number,
            "tool": tool_name,
            "parameters": parameters,
        })

    if len(step_numbers) != len(set(step_numbers)):
        raise HTTPException(
            status_code=400,
            detail="Workflow contains duplicate step numbers",
        )

    return normalized_steps


# ======================================================
# RUN WORKFLOW
# ======================================================

@router.post("/{workflow_id}/run")
def run_workflow(
    workflow_id: int,
    db: Session = Depends(get_db),
):

    # --------------------------------------------------
    # 1. FETCH WORKFLOW
    # --------------------------------------------------

    workflow = db.query(Workflow).filter(
        Workflow.id == workflow_id
    ).first()

    if not workflow:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found",
        )

    # --------------------------------------------------
    # 2. VERIFY APPROVAL
    # --------------------------------------------------

    if workflow.status != "approved":
        raise HTTPException(
            status_code=409,
            detail="Workflow must be approved before execution",
        )

    # --------------------------------------------------
    # 3. VALIDATE PLAN
    # --------------------------------------------------

    if not isinstance(workflow.plan, dict):
        raise HTTPException(
            status_code=400,
            detail="Workflow has no valid execution plan",
        )

    validation = validate_plan(workflow.plan)

    if not validation["allowed"]:
        raise HTTPException(
            status_code=403,
            detail=validation["errors"],
        )

    steps = workflow.plan.get("steps")

    if not isinstance(steps, list) or not steps:
        raise HTTPException(
            status_code=400,
            detail="Workflow contains no executable steps",
        )

    # Validate every operation before claiming
    # the workflow or creating execution records.

    steps = validate_execution_steps(steps)

    # --------------------------------------------------
    # 4. ATOMIC EXECUTION CLAIM
    # --------------------------------------------------

    # Release the read transaction before attempting
    # the conditional workflow status update.

    db.rollback()

    try:
        claimed = claim_execution(
            db=db,
            workflow_id=workflow_id,
            steps=steps,
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to create execution.",
        )

    # Another request may already have claimed
    # this workflow.

    if claimed is None:

        current_workflow = db.query(Workflow).filter(
            Workflow.id == workflow_id
        ).first()

        if current_workflow is None:
            raise HTTPException(
                status_code=404,
                detail="Workflow not found",
            )

        raise HTTPException(
            status_code=409,
            detail=(
                "Workflow has already been claimed "
                "or is no longer approved."
            ),
        )

    execution_id, step_records = claimed

    # --------------------------------------------------
    # 5. EXECUTE EACH STEP
    # --------------------------------------------------

    results = []

    for step_record in step_records:

        step_number = step_record.step_number
        tool_name = step_record.tool_name
        parameters = step_record.input_data or {}

        # ----------------------------------------------
        # MARK OPERATION AS RUNNING
        # ----------------------------------------------

        step_record.status = "running"
        step_record.started_at = utc_now()

        add_audit_log(
            db=db,
            workflow_id=workflow_id,
            execution_id=execution_id,
            action="operation_started",
            details={
                "step": step_number,
                "tool": tool_name,
                "step_record_id": step_record.id,
            },
        )

        db.commit()

        # ----------------------------------------------
        # EXECUTE REGISTERED OPERATION
        # ----------------------------------------------

        try:

            result = execute_tool(
                tool_name,
                parameters=parameters,
            )

            # ------------------------------------------
            # SAVE OPERATION OUTPUT
            # ------------------------------------------

            step_record.status = "completed"
            step_record.output_data = result
            step_record.error = None
            step_record.completed_at = utc_now()

            step_result = {
                "step": step_number,
                "tool": tool_name,
                "status": "completed",
                "result": result,
            }

            results.append(step_result)

            execution = db.query(Execution).filter(
                Execution.id == execution_id
            ).first()

            if execution is None:
                raise RuntimeError(
                    "Execution record disappeared during execution"
                )

            execution.results = list(results)

            add_audit_log(
                db=db,
                workflow_id=workflow_id,
                execution_id=execution_id,
                action="operation_completed",
                details={
                    "step": step_number,
                    "tool": tool_name,
                    "step_record_id": step_record.id,
                },
            )

            db.commit()

        except Exception as exc:

            # ------------------------------------------
            # HANDLE OPERATION FAILURE
            # ------------------------------------------

            db.rollback()

            # Reload records after rollback.

            execution = db.query(Execution).filter(
                Execution.id == execution_id
            ).first()

            workflow = db.query(Workflow).filter(
                Workflow.id == workflow_id
            ).first()

            step_record = db.query(WorkflowStep).filter(
                WorkflowStep.execution_id == execution_id,
                WorkflowStep.step_number == step_number,
            ).first()

            if (
                execution is None
                or workflow is None
                or step_record is None
            ):
                raise HTTPException(
                    status_code=500,
                    detail=(
                        "Could not reload execution state "
                        "after failure"
                    ),
                )

            error_message = str(exc)

            step_record.status = "failed"
            step_record.error = error_message
            step_record.completed_at = utc_now()

            step_result = {
                "step": step_number,
                "tool": tool_name,
                "status": "failed",
                "error": error_message,
            }

            results.append(step_result)

            execution.results = list(results)
            execution.status = "failed"
            execution.error = error_message
            execution.completed_at = utc_now()

            workflow.status = "failed"

            add_audit_log(
                db=db,
                workflow_id=workflow_id,
                execution_id=execution_id,
                action="operation_failed",
                details={
                    "step": step_number,
                    "tool": tool_name,
                    "step_record_id": step_record.id,
                    "error": error_message,
                },
            )

            add_audit_log(
                db=db,
                workflow_id=workflow_id,
                execution_id=execution_id,
                action="execution_failed",
                details={
                    "failed_step": step_number,
                    "total_steps": len(steps),
                },
            )

            db.commit()

            return {
                "execution_id": execution_id,
                "workflow_id": workflow_id,
                "status": "failed",
                "total_steps": len(steps),
                "results": results,
                "error": error_message,
            }

    # --------------------------------------------------
    # 6. COMPLETE EXECUTION
    # --------------------------------------------------

    execution = db.query(Execution).filter(
        Execution.id == execution_id
    ).first()

    workflow = db.query(Workflow).filter(
        Workflow.id == workflow_id
    ).first()

    if execution is None or workflow is None:
        raise HTTPException(
            status_code=500,
            detail="Execution records could not be reloaded.",
        )

    execution.results = list(results)
    execution.status = "completed"
    execution.completed_at = utc_now()

    workflow.status = "completed"

    add_audit_log(
        db=db,
        workflow_id=workflow_id,
        execution_id=execution_id,
        action="execution_completed",
        details={
            "total_steps": len(results),
        },
    )

    db.commit()

    return {
        "execution_id": execution_id,
        "workflow_id": workflow_id,
        "status": "completed",
        "total_steps": len(results),
        "results": results,
    }


# ======================================================
# GET EXECUTION DETAILS
# ======================================================

@router.get("/{execution_id}")
def get_execution(
    execution_id: int,
    db: Session = Depends(get_db),
):

    execution = db.query(Execution).filter(
        Execution.id == execution_id
    ).first()

    if not execution:
        raise HTTPException(
            status_code=404,
            detail="Execution not found",
        )

    return {
        "execution_id": execution.id,
        "workflow_id": execution.workflow_id,
        "status": execution.status,
        "results": execution.results,
        "error": execution.error,
        "started_at": execution.started_at,
        "completed_at": execution.completed_at,
    }


# ======================================================
# GET EXECUTION STEPS
# ======================================================

@router.get("/{execution_id}/steps")
def get_execution_steps(
    execution_id: int,
    db: Session = Depends(get_db),
):

    execution = db.query(Execution).filter(
        Execution.id == execution_id
    ).first()

    if not execution:
        raise HTTPException(
            status_code=404,
            detail="Execution not found",
        )

    steps = db.query(WorkflowStep).filter(
        WorkflowStep.execution_id == execution_id
    ).order_by(
        WorkflowStep.step_number.asc()
    ).all()

    return {
        "execution_id": execution.id,
        "total_steps": len(steps),
        "steps": [
            serialize_step(step)
            for step in steps
        ],
    }


# ======================================================
# GET SINGLE STEP
# ======================================================

@router.get("/{execution_id}/steps/{step_number}")
def get_execution_step(
    execution_id: int,
    step_number: int,
    db: Session = Depends(get_db),
):

    step = db.query(WorkflowStep).filter(
        WorkflowStep.execution_id == execution_id,
        WorkflowStep.step_number == step_number,
    ).first()

    if not step:
        raise HTTPException(
            status_code=404,
            detail="Execution step not found",
        )

    return serialize_step(step)


# ======================================================
# GET EXECUTION-SPECIFIC AUDIT HISTORY
# ======================================================

@router.get("/{execution_id}/audit")
def get_execution_audit(
    execution_id: int,
    db: Session = Depends(get_db),
):

    execution = db.query(Execution).filter(
        Execution.id == execution_id
    ).first()

    if not execution:
        raise HTTPException(
            status_code=404,
            detail="Execution not found",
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
                "created_at": log.created_at,
            }
            for log in logs
        ],
    }
