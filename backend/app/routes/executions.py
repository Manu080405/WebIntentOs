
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
):
    # 1. Load workflow.
    workflow = db.query(Workflow).filter(
        Workflow.id == workflow_id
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

    # Map dependency status using stable step numbers.
    step_statuses = {}

    results = []

    # 5. Execute in topological order.
    for planned_step in ordered_steps:
        step_number = planned_step["step"]
        dependencies = planned_step["depends_on"]

        step_record = db.query(WorkflowStep).filter(
            WorkflowStep.execution_id == execution_id,
            WorkflowStep.step_number == step_number,
        ).first()

        if step_record is None:
            raise HTTPException(
                status_code=500,
                detail=f"Execution step {step_number} could not be loaded.",
            )

        tool_name = step_record.tool_name
        parameters = step_record.input_data or {}

        # --------------------------------------------------
        # Check prerequisite completion.
        # --------------------------------------------------

        unsuccessful_dependencies = [
            dependency
            for dependency in dependencies
            if step_statuses.get(dependency) != "completed"
        ]

        if unsuccessful_dependencies:
            reason = (
                "Blocked because prerequisite steps did not complete: "
                + ", ".join(map(str, unsuccessful_dependencies))
            )

            step_record.status = "blocked"
            step_record.error = reason
            step_record.completed_at = utc_now()

            step_statuses[step_number] = "blocked"

            step_result = {
                "step": step_number,
                "tool": tool_name,
                "status": "blocked",
                "dependencies": dependencies,
                "error": reason,
            }

            results.append(step_result)

            execution = db.query(Execution).filter(
                Execution.id == execution_id
            ).first()

            execution.results = list(results)

            add_audit_log(
                db=db,
                workflow_id=workflow_id,
                execution_id=execution_id,
                action="operation_blocked",
                details={
                    "step": step_number,
                    "tool": tool_name,
                    "dependencies": dependencies,
                    "unsuccessful_dependencies": unsuccessful_dependencies,
                },
            )

            db.commit()
            continue

        # --------------------------------------------------
        # Start operation.
        # --------------------------------------------------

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
                "dependencies": dependencies,
                "step_record_id": step_record.id,
            },
        )

        db.commit()

        try:
            result = execute_tool(
                tool_name,
                parameters=parameters,
            )

            step_record.status = "completed"
            step_record.output_data = result
            step_record.error = None
            step_record.completed_at = utc_now()

            step_statuses[step_number] = "completed"

            step_result = {
                "step": step_number,
                "tool": tool_name,
                "status": "completed",
                "dependencies": dependencies,
                "result": result,
            }

            results.append(step_result)

            execution = db.query(Execution).filter(
                Execution.id == execution_id
            ).first()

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
            db.rollback()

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
                    detail="Could not reload execution state after failure.",
                )

            error_message = str(exc)

            step_record.status = "failed"
            step_record.error = error_message
            step_record.completed_at = utc_now()

            step_statuses[step_number] = "failed"

            step_result = {
                "step": step_number,
                "tool": tool_name,
                "status": "failed",
                "dependencies": dependencies,
                "error": error_message,
            }

            results.append(step_result)

            execution.results = list(results)
            execution.error = error_message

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

            db.commit()

            # Do not stop here.
            # Independent branches may still execute.

    # --------------------------------------------------
    # 6. Determine final execution state.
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

    failed_steps = [
        step_number
        for step_number, status in step_statuses.items()
        if status == "failed"
    ]

    blocked_steps = [
        step_number
        for step_number, status in step_statuses.items()
        if status == "blocked"
    ]

    if failed_steps or blocked_steps:
        execution.status = "failed"
        workflow.status = "failed"

        if failed_steps:
            execution.error = (
                f"Execution failed at steps: {failed_steps}. "
                f"Blocked steps: {blocked_steps}."
            )
        else:
            execution.error = (
                f"Execution contains blocked steps: {blocked_steps}."
            )

        final_action = "execution_failed"

    else:
        execution.status = "completed"
        workflow.status = "completed"
        execution.error = None

        final_action = "execution_completed"

    execution.results = list(results)
    execution.completed_at = utc_now()

    add_audit_log(
        db=db,
        workflow_id=workflow_id,
        execution_id=execution_id,
        action=final_action,
        details={
            "total_steps": len(ordered_steps),
            "completed_steps": sum(
                1 for status in step_statuses.values()
                if status == "completed"
            ),
            "failed_steps": failed_steps,
            "blocked_steps": blocked_steps,
        },
    )

    db.commit()

    return {
        "execution_id": execution_id,
        "workflow_id": workflow_id,
        "status": execution.status,
        "total_steps": len(ordered_steps),
        "results": results,
        "error": execution.error,
        "replayed": False,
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
# GET EXECUTION AUDIT HISTORY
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
