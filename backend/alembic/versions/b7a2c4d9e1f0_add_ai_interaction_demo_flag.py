"""Add demo ownership flag to AI audit interactions.

Revision ID: b7a2c4d9e1f0
Revises: 8d78a2ef7c1f
"""
from alembic import op
import sqlalchemy as sa

revision = "b7a2c4d9e1f0"
down_revision = "8d78a2ef7c1f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "ai_interactions",
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.alter_column("ai_interactions", "is_demo", server_default=None)


def downgrade() -> None:
    op.drop_column("ai_interactions", "is_demo")
