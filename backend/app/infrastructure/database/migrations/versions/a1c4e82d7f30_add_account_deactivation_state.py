"""Add a terminal account-deactivation state.

Revision ID: a1c4e82d7f30
Revises: d2c91a30ba45
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a1c4e82d7f30"
down_revision: str | Sequence[str] | None = "d2c91a30ba45"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_deactivated",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "is_deactivated")
