"""Remove per-planner coverage-zone assignment.

Revision ID: b7d93e5f4a21
Revises: a1c4e82d7f30
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7d93e5f4a21"
down_revision: str | Sequence[str] | None = "a1c4e82d7f30"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_column("planner_profiles", "coverage_zone_id")


def downgrade() -> None:
    op.add_column(
        "planner_profiles",
        sa.Column("coverage_zone_id", sa.UUID(), nullable=True),
    )
