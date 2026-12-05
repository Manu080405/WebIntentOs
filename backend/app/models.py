
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    JSON,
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
        cascade="all, delete-orphan"
    )

    audit_logs = relationship(
        "AuditLog",
        back_populates="workflow",
        cascade="all, delete-orphan"
    )


class Execution(Base):
    __tablename__ = "executions"

    id = Column(Integer, primary_key=True, index=True)

    workflow_id = Column(
        Integer,
        ForeignKey("workflows.id"),
        nullable=False
    )

    status = Column(String, default="pending", nullable=False)
    results = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)

    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    workflow = relationship(
        "Workflow",
        back_populates="executions"
    )

    audit_logs = relationship(
        "AuditLog",
        back_populates="execution",
        cascade="all, delete-orphan"
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    workflow_id = Column(
        Integer,
        ForeignKey("workflows.id"),
        nullable=True
    )

    execution_id = Column(
        Integer,
        ForeignKey("executions.id"),
        nullable=True,
        index=True
    )

    action = Column(String, nullable=False)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    workflow = relationship(
        "Workflow",
        back_populates="audit_logs"
    )

    execution = relationship(
        "Execution",
        back_populates="audit_logs"
    )
