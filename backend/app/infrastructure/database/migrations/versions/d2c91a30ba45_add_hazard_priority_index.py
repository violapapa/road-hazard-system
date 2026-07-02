"""add hazard priority index

Revision ID: d2c91a30ba45
Revises: f8b3d0c121ef
Create Date: 2026-06-30
"""

from collections.abc import Sequence
from alembic import op

revision: str = "d2c91a30ba45"
down_revision: str | Sequence[str] | None = "f8b3d0c121ef"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "CREATE INDEX ix_hazards_priority ON hazards (severity_score DESC, detected_at DESC)"
    )


def downgrade() -> None:
    op.drop_index("ix_hazards_priority", table_name="hazards")
