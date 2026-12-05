
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Workflow
from app.services.permissions import validate_plan

router = APIRouter(prefix="/workflows", tags=["Workflows"])


@router.post("/{workflow_id}/approve")
def approve_workflow(
    workflow_id: int,
    db: Session = Depends(get_db)
):
    workflow = db.query(Workflow).filter(
        Workflow.id == workflow_id
    ).first()

    if not workflow:
        raise HTTPException(404, "Workflow not found")

    if workflow.status != "pending_approval":
        raise HTTPException(409, "Workflow cannot be approved")

    validation = validate_plan(workflow.plan)

    if not validation["allowed"]:
        raise HTTPException(403, detail=validation["errors"])

    workflow.status = "approved"

    db.commit()
    db.refresh(workflow)

    return {
        "workflow_id": workflow.id,
        "status": workflow.status,
        "message": "Workflow approved successfully"
    }
