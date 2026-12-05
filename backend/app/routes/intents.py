
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Workflow
from app.services.planner import create_plan
from app.services.permissions import validate_plan

router = APIRouter(prefix="/intents", tags=["Intents"])


class IntentRequest(BaseModel):
    objective: str = Field(min_length=5, max_length=2000)


@router.post("/")
def submit_intent(
    request: IntentRequest,
    db: Session = Depends(get_db)
):
    plan = create_plan(request.objective)

    if plan["status"] != "planned":
        raise HTTPException(
            status_code=422,
            detail=plan["message"]
        )

    validation = validate_plan(plan)

    if not validation["allowed"]:
        raise HTTPException(
            status_code=403,
            detail=validation["errors"]
        )

    workflow = Workflow(
        objective=request.objective,
        status="pending_approval",
        plan=plan
    )

    db.add(workflow)
    db.commit()
    db.refresh(workflow)

    return {
        "workflow_id": workflow.id,
        "status": workflow.status,
        "plan": workflow.plan
    }
