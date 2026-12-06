
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    Boolean,
    String,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Workflow(Base):
    __tablename__ = "workflows"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, nullable=True, index=True)
    objective = Column(Text, nullable=False)
    status = Column(String, default="pending", nullable=False)
    plan = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    executions = relationship(
        "Execution",
        back_populates="workflow",
        cascade="all, delete-orphan",
    )

    audit_logs = relationship(
        "AuditLog",
        back_populates="workflow",
        cascade="all, delete-orphan",
    )


class Execution(Base):
    __tablename__ = "executions"

    __table_args__ = (
        Index(
            "uq_execution_workflow_idempotency_key",
            "workflow_id",
            "idempotency_key",
            unique=True,
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    workflow_id = Column(
        Integer,
        ForeignKey("workflows.id"),
        nullable=False,
        index=True,
    )

    # Nullable to preserve existing execution records.
    idempotency_key = Column(String(255), nullable=True)
    request_hash = Column(String(64), nullable=True)

    status = Column(String, default="pending", nullable=False)
    results = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)

    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    workflow = relationship(
        "Workflow",
        back_populates="executions",
    )

    steps = relationship(
        "WorkflowStep",
        back_populates="execution",
        cascade="all, delete-orphan",
        order_by="WorkflowStep.step_number",
    )

    audit_logs = relationship(
        "AuditLog",
        back_populates="execution",
        cascade="all, delete-orphan",
    )


class WorkflowStep(Base):
    __tablename__ = "workflow_steps"

    __table_args__ = (
        UniqueConstraint(
            "execution_id",
            "step_number",
            name="uq_execution_step_number",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    execution_id = Column(
        Integer,
        ForeignKey("executions.id"),
        nullable=False,
        index=True,
    )

    step_number = Column(Integer, nullable=False)
    dependencies = Column(
    JSON,
    nullable=False,
    default=list,
    server_default="[]",
)
    tool_name = Column(String, nullable=False)

    status = Column(String, default="pending", nullable=False)

    input_data = Column(JSON, nullable=True)
    output_data = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    execution = relationship(
        "Execution",
        back_populates="steps",
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    workflow_id = Column(
        Integer,
        ForeignKey("workflows.id"),
        nullable=True,
        index=True,
    )

    execution_id = Column(
        Integer,
        ForeignKey("executions.id"),
        nullable=True,
        index=True,
    )

    action = Column(String, nullable=False)
    details = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)

    workflow = relationship(
        "Workflow",
        back_populates="audit_logs",
    )

    execution = relationship(
        "Execution",
        back_populates="audit_logs",
    )


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(320), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="member")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)



class BackgroundJob(Base):
    """Persistent queue record for one workflow execution."""
    __tablename__ = "background_jobs"
    __table_args__ = (
        UniqueConstraint("execution_id", name="uq_background_job_execution"),
        Index("ix_background_jobs_status_available", "status", "available_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(Integer, ForeignKey("executions.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(24), nullable=False, default="queued", index=True)
    attempts = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=False, default=3)
    available_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    locked_until = Column(DateTime(timezone=True), nullable=True)
    worker_id = Column(String(128), nullable=True)
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now)
