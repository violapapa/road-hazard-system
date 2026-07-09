"""Add soft resolution lifecycle to hazards.

Revision ID: f4b8c2d91a07
Revises: e6a4c8d21f90
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f4b8c2d91a07"
down_revision: str | None = "e6a4c8d21f90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "hazards", sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "hazards",
        sa.Column("resolved_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_hazards_resolved_by_user_id_users",
        "hazards",
        "users",
        ["resolved_by_user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_hazards_resolved_at", "hazards", ["resolved_at"])


def downgrade() -> None:
    op.drop_index("ix_hazards_resolved_at", table_name="hazards")
    op.drop_constraint(
        "fk_hazards_resolved_by_user_id_users", "hazards", type_="foreignkey"
    )
    op.drop_column("hazards", "resolved_by_user_id")
    op.drop_column("hazards", "resolved_at")
