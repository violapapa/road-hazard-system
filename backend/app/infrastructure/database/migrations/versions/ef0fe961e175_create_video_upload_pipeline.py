"""create video upload pipeline

Revision ID: ef0fe961e175
Revises: 092c1b2802cc
Create Date: 2026-06-30 01:45:44.943010
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = "ef0fe961e175"
down_revision: str | Sequence[str] | None = "092c1b2802cc"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VIDEO_STATUS_ENUM = postgresql.ENUM(
    "PENDING",
    "EXTRACTING",
    "INFERENCE",
    "COMPLETED",
    "FAILED",
    name="video_status",
    create_type=False,
)


def upgrade() -> None:
    """Apply this revision."""
    op.create_table(
        "vehicles",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("operator_id", sa.UUID(), nullable=False),
        sa.Column("plate_number", sa.String(length=20), nullable=False),
        sa.Column(
            "camera_mount_height_m", sa.Numeric(precision=5, scale=2), nullable=False
        ),
        sa.Column(
            "camera_tilt_angle_deg", sa.Numeric(precision=5, scale=2), nullable=False
        ),
        sa.Column(
            "camera_horizontal_fov_deg",
            sa.Numeric(precision=5, scale=2),
            nullable=False,
        ),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "camera_horizontal_fov_deg > 0 AND camera_horizontal_fov_deg <= 180",
            name=op.f("ck_vehicles_horizontal_fov_range"),
        ),
        sa.CheckConstraint(
            "camera_mount_height_m > 0", name=op.f("ck_vehicles_mount_height_positive")
        ),
        sa.CheckConstraint(
            "camera_tilt_angle_deg BETWEEN -90 AND 90",
            name=op.f("ck_vehicles_tilt_angle_range"),
        ),
        sa.ForeignKeyConstraint(
            ["operator_id"],
            ["users.id"],
            name=op.f("fk_vehicles_operator_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vehicles")),
        sa.UniqueConstraint("plate_number", name=op.f("uq_vehicles_plate_number")),
    )
    op.create_index(
        op.f("ix_vehicles_operator_id"), "vehicles", ["operator_id"], unique=False
    )
    op.create_table(
        "video_uploads",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("operator_id", sa.UUID(), nullable=False),
        sa.Column("vehicle_id", sa.UUID(), nullable=True),
        sa.Column("video_file_path", sa.String(length=500), nullable=False),
        sa.Column("telemetry_file_path", sa.String(length=500), nullable=True),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("has_gps", sa.Boolean(), nullable=False),
        sa.Column(
            "current_status",
            VIDEO_STATUS_ENUM,
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column(
            "is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "file_size_bytes <= 524288000",
            name=op.f("ck_video_uploads_file_size_max_500_mib"),
        ),
        sa.CheckConstraint(
            "file_size_bytes > 0", name=op.f("ck_video_uploads_file_size_positive")
        ),
        sa.ForeignKeyConstraint(
            ["operator_id"],
            ["users.id"],
            name=op.f("fk_video_uploads_operator_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["vehicle_id"],
            ["vehicles.id"],
            name=op.f("fk_video_uploads_vehicle_id_vehicles"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_video_uploads")),
    )
    op.create_index(
        "ix_video_uploads_operator_uploaded",
        "video_uploads",
        ["operator_id", "uploaded_at"],
        unique=False,
    )
    op.create_table(
        "processing_tasks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("video_upload_id", sa.UUID(), nullable=False),
        sa.Column(
            "attempt_number", sa.SmallInteger(), server_default="1", nullable=False
        ),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "status", VIDEO_STATUS_ENUM, server_default="PENDING", nullable=False
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "attempt_number >= 1",
            name=op.f("ck_processing_tasks_attempt_number_positive"),
        ),
        sa.ForeignKeyConstraint(
            ["video_upload_id"],
            ["video_uploads.id"],
            name=op.f("fk_processing_tasks_video_upload_id_video_uploads"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_processing_tasks")),
    )
    op.create_index(
        op.f("ix_processing_tasks_video_upload_id"),
        "processing_tasks",
        ["video_upload_id"],
        unique=False,
    )
    op.create_index(
        "uq_processing_tasks_one_active_per_video",
        "processing_tasks",
        ["video_upload_id"],
        unique=True,
        postgresql_where=sa.text("is_active"),
    )


def downgrade() -> None:
    """Revert this revision."""
    op.drop_index(
        "uq_processing_tasks_one_active_per_video",
        table_name="processing_tasks",
        postgresql_where=sa.text("is_active"),
    )
    op.drop_index(
        op.f("ix_processing_tasks_video_upload_id"), table_name="processing_tasks"
    )
    op.drop_table("processing_tasks")
    op.drop_index("ix_video_uploads_operator_uploaded", table_name="video_uploads")
    op.drop_table("video_uploads")
    op.drop_index(op.f("ix_vehicles_operator_id"), table_name="vehicles")
    op.drop_table("vehicles")
