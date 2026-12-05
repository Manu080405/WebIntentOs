
"""Add execution idempotency

Revision ID: dccb553f933d
Revises: 7b9ab7a533de
Create Date: 2026-12-05 15:00:47.463077
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers.
revision: str = "dccb553f933d"
down_revision: Union[str, Sequence[str], None] = "7b9ab7a533de"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add idempotency support to executions."""

    # Add nullable columns without rebuilding the table.
    op.add_column(
        "executions",
        sa.Column(
            "idempotency_key",
            sa.String(length=255),
            nullable=True,
        ),
    )

    op.add_column(
        "executions",
        sa.Column(
            "request_hash",
            sa.String(length=64),
            nullable=True,
        ),
    )

    # Enforce uniqueness for each workflow/idempotency-key pair.
    op.create_index(
        "uq_execution_workflow_idempotency_key",
        "executions",
        ["workflow_id", "idempotency_key"],
        unique=True,
    )


def downgrade() -> None:
    """Remove execution idempotency support."""

    op.drop_index(
        "uq_execution_workflow_idempotency_key",
        table_name="executions",
    )

    op.drop_column(
        "executions",
        "request_hash",
    )

    op.drop_column(
        "executions",
        "idempotency_key",
    )
