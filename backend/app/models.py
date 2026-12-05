
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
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
