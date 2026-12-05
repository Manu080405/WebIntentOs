
"""Add workflow step dependencies."""

from alembic import op
import sqlalchemy as sa


revision = "4f2a9c7d1e60"
down_revision = "dccb553f933d"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "workflow_steps",
        sa.Column(
            "dependencies",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'"),
        ),
    )


def downgrade():
    op.drop_column(
        "workflow_steps",
        "dependencies",
    )
