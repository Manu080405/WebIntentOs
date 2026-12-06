
import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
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
from app.services.permissions import (
    validate_plan,
    topological_sort,
)
from app.services.execution_state import (
    claim_execution,
    IdempotencyConflictError,
)
from app.services.queueing import enqueue_execution
from app.services.auth import get_current_user


router = APIRouter(
    prefix="/executions",
    tags=["Executions"],
)


def utc_now():
    return datetime.now(timezone.utc)


# ======================================================
# REQUEST HASH
# ======================================================

def calculate_request_hash(steps: list[dict[str, Any]]) -> str:
    canonical_request = json.dumps(
        steps,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )

    return hashlib.sha256(
        canonical_request.encode("utf-8")
    ).hexdigest()


# ======================================================
# AUDIT
# ======================================================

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


# ======================================================
# SERIALIZATION
# ======================================================

def serialize_step(step: WorkflowStep):
    return {
        "id": step.id,
        "step": step.step_number,
        "tool": step.tool_name,
        "status": step.status,
        "dependencies": step.dependencies or [],
        "input": step.input_data,
        "output": step.output_data,
        "error": step.error,
        "created_at": step.created_at,
        "started_at": step.started_at,
        "completed_at": step.completed_at,
    }


def serialize_existing_execution(
    db: Session,
    execution: Execution,
):
    steps = db.query(WorkflowStep).filter(
        WorkflowStep.execution_id == execution.id
    ).order_by(
        WorkflowStep.step_number.asc()
    ).all()

    return {
        "execution_id": execution.id,
        "workflow_id": execution.workflow_id,
        "status": execution.status,
        "total_steps": len(steps),
        "results": execution.results or [],
        "error": execution.error,
        "started_at": execution.started_at,
        "completed_at": execution.completed_at,
        "replayed": True,
    }


# ======================================================
# EXECUTION STEP NORMALIZATION
# ======================================================

def validate_execution_steps(steps: list):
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
        dependencies = step.get("depends_on", [])

        if (
            not isinstance(step_number, int)
            or isinstance(step_number, bool)
            or step_number < 1
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid workflow step number",
            )

        if not isinstance(tool_name, str) or not tool_name.strip():
            raise HTTPException(
                status_code=400,
                detail=f"Invalid tool name in step {step_number}",
            )

        if not isinstance(parameters, dict):
            raise HTTPException(
                status_code=400,
                detail=f"Parameters for step {step_number} must be an object",
            )

        if not isinstance(dependencies, list):
            raise HTTPException(
                status_code=400,
                detail=f"Dependencies for step {step_number} must be a list",
            )

        try:
            metadata = get_tool_metadata(tool_name)
        except ValueError:
            raise HTTPException(
                status_code=403,
                detail=f"Unregistered tool: {tool_name}",
            )

        allowed_parameters = set(metadata["parameters"])
        supplied_parameters = set(parameters.keys())

        unsupported_parameters = supplied_parameters - allowed_parameters

        if unsupported_parameters:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": f"Unsupported parameters for {tool_name}",
                    "parameters": sorted(unsupported_parameters),
                },
            )

        step_numbers.append(step_number)

        normalized_steps.append({
            "step": step_number,
            "tool": tool_name,
            "parameters": parameters,
            "depends_on": dependencies,
        })

    if len(step_numbers) != len(set(step_numbers)):
        raise HTTPException(
            status_code=400,
            detail="Workflow contains duplicate step numbers",
        )

    return normalized_steps


# ======================================================
# RUN WORKFLOW — DAG + IDEMPOTENCY
# ======================================================

@router.post("/{workflow_id}/run")
def run_workflow(
    workflow_id: int,
    db: Session = Depends(get_db),
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=255,
    ),
    current_user = Depends(get_current_user),
):
    # 1. Load workflow.
    workflow = db.query(Workflow).filter(
        Workflow.id == workflow_id,
        Workflow.owner_id == current_user.id,
    ).first()

    if workflow is None:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found",
        )

    # 2. Validate stored plan.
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

    normalized_steps = validate_execution_steps(steps)

    # 3. Order steps using the validated DAG.
    try:
        ordered_steps = topological_sort(normalized_steps)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    # Dependencies are part of the hash.
    request_hash = calculate_request_hash(ordered_steps)

    # Release read transaction before atomic claim.
    db.rollback()

    # 4. Atomically claim execution.
    try:
        claimed = claim_execution(
            db=db,
            workflow_id=workflow_id,
            steps=ordered_steps,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
        )

    except IdempotencyConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to create execution.",
        )

    if claimed is None:
        raise HTTPException(
            status_code=409,
            detail=(
                "Workflow has already been claimed "
                "or is no longer approved."
            ),
        )

    execution_id, step_records = claimed

    # Existing request with the same key and hash.
    if not step_records:
        existing_execution = db.query(Execution).filter(
            Execution.id == execution_id
        ).first()

        if existing_execution is None:
            raise HTTPException(
                status_code=500,
                detail="Existing execution could not be retrieved.",
            )

        return serialize_existing_execution(
            db,
            existing_execution,
        )

    # 5. Persist queue state before dispatch. The atomic approved->running
    # claim above still prevents a second request from claiming this workflow.
    execution = db.query(Execution).filter(Execution.id == execution_id).first()
    if execution is not None:
        execution.status = "queued"
    workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if workflow is not None:
        workflow.status = "queued"
    db.commit()

    # The worker reloads all trusted plan/step data from the database.
    try:
        job = enqueue_execution(execution_id)
    except Exception as exc:
        execution = db.query(Execution).filter(Execution.id == execution_id).first()
        workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
        if execution is not None:
            execution.status = "failed"
            execution.error = f"Unable to enqueue execution: {str(exc)[:1000]}"
            execution.completed_at = utc_now()
        if workflow is not None:
            workflow.status = "approved"
        add_audit_log(
            db=db,
            workflow_id=workflow_id,
            execution_id=execution_id,
            action="execution_enqueue_failed",
            details={"error": str(exc)[:1000]},
        )
        db.commit()
        raise HTTPException(
            status_code=503,
            detail="Execution queue is unavailable. Check the database connection and retry with a new idempotency key.",
        )

    execution = db.query(Execution).filter(Execution.id == execution_id).first()
    add_audit_log(
        db=db,
        workflow_id=workflow_id,
        execution_id=execution_id,
        action="execution_queued",
        details={"queue_job_id": job.id, "total_steps": len(ordered_steps)},
    )
    db.commit()

    return {
        "execution_id": execution_id,
        "workflow_id": workflow_id,
        "status": "queued",
        "total_steps": len(ordered_steps),
        "results": [],
        "error": None,
        "queue_job_id": job.id,
        "replayed": False,
    }

# ======================================================
# GET EXECUTION DETAILS
# ======================================================

@router.get("/{execution_id}")
def get_execution(
    execution_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    execution = db.query(Execution).join(Workflow).filter(
        Execution.id == execution_id,
        Workflow.owner_id == current_user.id,
    ).first()

    if not execution:
        raise HTTPException(
            status_code=404,
            detail="Execution not found",
        )

    steps = db.query(WorkflowStep).filter(
        WorkflowStep.execution_id == execution_id
    ).order_by(WorkflowStep.step_number.asc()).all()

    return {
        "execution_id": execution.id,
        "workflow_id": execution.workflow_id,
        "status": execution.status,
        "total_steps": len(steps),
        "results": execution.results or [],
        "steps": [serialize_step(step) for step in steps],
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
    current_user = Depends(get_current_user),
):
    execution = db.query(Execution).join(Workflow).filter(
        Execution.id == execution_id,
        Workflow.owner_id == current_user.id,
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
    current_user = Depends(get_current_user),
):
    step = db.query(WorkflowStep).join(Execution).join(Workflow).filter(
        WorkflowStep.execution_id == execution_id,
        WorkflowStep.step_number == step_number,
        Workflow.owner_id == current_user.id,
    ).first()

    if not step:
        raise HTTPException(
            status_code=404,
            detail="Execution step not found",
        )

    return serialize_step(step)


# ======================================================
# GET EXECUTION AUDIT HISTORY
# ======================================================

@router.get("/{execution_id}/audit")
def get_execution_audit(
    execution_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    execution = db.query(Execution).join(Workflow).filter(
        Execution.id == execution_id,
        Workflow.owner_id == current_user.id,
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
