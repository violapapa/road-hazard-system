"""Create users, role profiles, preferences, and shared enums.

Revision ID: 092c1b2802cc
Revises:
Create Date: 2026-06-29 21:28:01.253640
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "092c1b2802cc"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

USER_ROLE_ENUM = postgresql.ENUM(
    "OPERATOR",
    "PLANNER",
    "ADMIN",
    name="user_role",
    create_type=False,
)
VIDEO_STATUS_ENUM = postgresql.ENUM(
    "PENDING",
    "EXTRACTING",
    "INFERENCE",
    "COMPLETED",
    "FAILED",
    name="video_status",
    create_type=False,
)
SEVERITY_LEVEL_ENUM = postgresql.ENUM(
    "LOW",
    "MEDIUM",
    "HIGH",
    name="severity_level",
    create_type=False,
)
TICKET_STATUS_ENUM = postgresql.ENUM(
    "OPEN",
    "IN_REVIEW",
    "RESOLVED",
    name="ticket_status",
    create_type=False,
)
MAP_STYLE_ENUM = postgresql.ENUM(
    "SATELLITE",
    "TOPOGRAPHIC",
    name="map_style",
    create_type=False,
)

DATABASE_ENUMS = (
    USER_ROLE_ENUM,
    VIDEO_STATUS_ENUM,
    SEVERITY_LEVEL_ENUM,
    TICKET_STATUS_ENUM,
    MAP_STYLE_ENUM,
)


def upgrade() -> None:
    """Create the complete FAZA B user schema."""

    bind = op.get_bind()
    for database_enum in DATABASE_ENUMS:
        database_enum.create(bind, checkfirst=False)

    op.create_table(
        "users",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("surname", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", USER_ROLE_ENUM, nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_table(
        "admin_profiles",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("last_audit_date", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_admin_profiles_user_id_users"),
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_admin_profiles")),
    )
    op.create_table(
        "operator_profiles",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("department", sa.String(length=150), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_operator_profiles_user_id_users"),
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_operator_profiles")),
    )
    op.create_table(
        "planner_profiles",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("coverage_zone_id", sa.UUID(), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_planner_profiles_user_id_users"),
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_planner_profiles")),
    )
    op.create_table(
        "user_preferences",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column(
            "dark_mode",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "default_map_style",
            MAP_STYLE_ENUM,
            server_default="TOPOGRAPHIC",
            nullable=True,
        ),
        sa.Column(
            "notifications_enabled",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_preferences_user_id_users"),
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_user_preferences")),
    )


def downgrade() -> None:
    """Remove the complete FAZA B user schema."""

    op.drop_table("user_preferences")
    op.drop_table("planner_profiles")
    op.drop_table("operator_profiles")
    op.drop_table("admin_profiles")
    op.drop_table("users")

    bind = op.get_bind()
    for database_enum in reversed(DATABASE_ENUMS):
        database_enum.drop(bind, checkfirst=False)
