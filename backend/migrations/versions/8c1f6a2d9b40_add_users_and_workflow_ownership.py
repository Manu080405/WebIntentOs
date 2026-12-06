"""Add user accounts and workflow ownership."""
from alembic import op
import sqlalchemy as sa

revision = "8c1f6a2d9b40"
down_revision = "4f2a9c7d1e60"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False, server_default="member"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_users_id", "users", ["id"], unique=False)
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.add_column("workflows", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.create_index("ix_workflows_owner_id", "workflows", ["owner_id"], unique=False)


def downgrade():
    op.drop_index("ix_workflows_owner_id", table_name="workflows")
    op.drop_column("workflows", "owner_id")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_id", table_name="users")
    op.drop_table("users")
