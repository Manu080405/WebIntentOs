
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Workflow, User, AuditLog
from app.services.auth import get_current_user
from app.services.planner import create_plan
from app.services.permissions import validate_plan

router = APIRouter(prefix="/intents", tags=["Intents"])


class IntentRequest(BaseModel):
    objective: str = Field(min_length=5, max_length=2000)


@router.post("/")
def submit_intent(
    request: IntentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. Generate workflow plan
    plan = create_plan(request.objective)

    if plan["status"] != "planned":
        raise HTTPException(
            status_code=422,
            detail=plan.get(
                "message",
                "Unable to generate a valid workflow.",
            ),
        )

    # 2. Validate the complete plan
    validation = validate_plan(plan)

    if not validation["allowed"]:
        raise HTTPException(
            status_code=403,
            detail=validation["errors"],
        )

    # 3. Persist the complete workflow, including parameters
    workflow = Workflow(
        owner_id=current_user.id,
        objective=request.objective,
        status="pending_approval",
        plan=plan,
    )

    try:
        db.add(workflow)
        db.flush()
        db.add(AuditLog(
            workflow_id=workflow.id,
            action="workflow_created",
            details={"actor_user_id": current_user.id, "planner": plan.get("planner", "unknown")},
        ))
        db.commit()
        db.refresh(workflow)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save workflow.",
        )

    # 4. Return planner information and structured steps
    return {
        "workflow_id": workflow.id,
        "status": workflow.status,
        "planner": plan.get("planner", "unknown"),
        "total_steps": plan.get("total_steps", 0),
        "steps": plan.get("steps", []),
        "plan": workflow.plan,
    }
