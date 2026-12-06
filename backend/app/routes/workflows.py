
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Workflow, User, AuditLog
from app.services.auth import get_current_user
from app.services.permissions import validate_plan

router = APIRouter(prefix="/workflows", tags=["Workflows"])


@router.post("/{workflow_id}/approve")
def approve_workflow(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = db.query(Workflow).filter(
        Workflow.id == workflow_id,
        Workflow.owner_id == current_user.id
    ).first()

    if not workflow:
        raise HTTPException(404, "Workflow not found")

    if workflow.status != "pending_approval":
        raise HTTPException(409, "Workflow cannot be approved")

    validation = validate_plan(workflow.plan)

    if not validation["allowed"]:
        raise HTTPException(403, detail=validation["errors"])

    workflow.status = "approved"
    db.add(AuditLog(
        workflow_id=workflow.id,
        action="workflow_approved",
        details={"approver_user_id": current_user.id, "approver_role": current_user.role},
    ))

    db.commit()
    db.refresh(workflow)

    return {
        "workflow_id": workflow.id,
        "status": workflow.status,
        "message": "Workflow approved successfully"
    }
