"""create ai pipeline and hazards

Revision ID: 578649f93560
Revises: ef0fe961e175
Create Date: 2026-06-30 02:04:18.406494
"""

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = "578649f93560"
down_revision: str | Sequence[str] | None = "ef0fe961e175"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SEVERITY_LEVEL_ENUM = postgresql.ENUM(
    "LOW", "MEDIUM", "HIGH", name="severity_level", create_type=False
)


def upgrade() -> None:
    """Apply this revision."""
    op.create_table(
        "hazard_classes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label_sq", sa.String(length=100), nullable=False),
        sa.Column("weight", sa.Numeric(precision=4, scale=3), nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("updated_by_user_id", sa.UUID(), nullable=True),
        sa.CheckConstraint(
            "weight BETWEEN 0 AND 1", name=op.f("ck_hazard_classes_weight_range")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_user_id"],
            ["users.id"],
            name=op.f("fk_hazard_classes_updated_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_hazard_classes")),
        sa.UniqueConstraint("code", name=op.f("uq_hazard_classes_code")),
    )
    op.create_table(
        "system_config",
        sa.Column("id", sa.SmallInteger(), nullable=False),
        sa.Column(
            "confidence_threshold", sa.Numeric(precision=4, scale=3), nullable=False
        ),
        sa.Column("severity_low_max", sa.Numeric(precision=4, scale=3), nullable=False),
        sa.Column(
            "severity_medium_max", sa.Numeric(precision=4, scale=3), nullable=False
        ),
        sa.Column("video_retention_days", sa.Integer(), nullable=False),
        sa.Column("max_video_upload_size_mb", sa.Integer(), nullable=False),
        sa.Column(
            "hazard_dedup_distance_m", sa.Numeric(precision=6, scale=2), nullable=False
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("updated_by_user_id", sa.UUID(), nullable=True),
        sa.CheckConstraint(
            "confidence_threshold BETWEEN 0 AND 1",
            name=op.f("ck_system_config_confidence_range"),
        ),
        sa.CheckConstraint(
            "hazard_dedup_distance_m > 0",
            name=op.f("ck_system_config_dedup_distance_positive"),
        ),
        sa.CheckConstraint("id = 1", name=op.f("ck_system_config_singleton")),
        sa.CheckConstraint(
            "max_video_upload_size_mb = 500",
            name=op.f("ck_system_config_upload_limit_500"),
        ),
        sa.CheckConstraint(
            "severity_low_max >= 0 AND severity_low_max < severity_medium_max",
            name=op.f("ck_system_config_severity_threshold_order"),
        ),
        sa.CheckConstraint(
            "severity_medium_max <= 1",
            name=op.f("ck_system_config_severity_medium_range"),
        ),
        sa.CheckConstraint(
            "video_retention_days > 0", name=op.f("ck_system_config_retention_positive")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_user_id"],
            ["users.id"],
            name=op.f("fk_system_config_updated_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_system_config")),
    )
    op.create_table(
        "video_frames",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("processing_task_id", sa.UUID(), nullable=False),
        sa.Column("frame_number", sa.Integer(), nullable=False),
        sa.Column(
            "frame_timestamp_seconds", sa.Numeric(precision=10, scale=3), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "frame_number >= 0", name=op.f("ck_video_frames_frame_number_nonnegative")
        ),
        sa.CheckConstraint(
            "frame_timestamp_seconds >= 0",
            name=op.f("ck_video_frames_timestamp_nonnegative"),
        ),
        sa.ForeignKeyConstraint(
            ["processing_task_id"],
            ["processing_tasks.id"],
            name=op.f("fk_video_frames_processing_task_id_processing_tasks"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_video_frames")),
    )
    op.create_index(
        op.f("ix_video_frames_processing_task_id"),
        "video_frames",
        ["processing_task_id"],
        unique=False,
    )
    op.create_index(
        "uq_video_frames_task_frame",
        "video_frames",
        ["processing_task_id", "frame_number"],
        unique=True,
    )
    op.create_geospatial_table(
        "hazards",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("frame_id", sa.UUID(), nullable=False),
        sa.Column("processing_task_id", sa.UUID(), nullable=False),
        sa.Column("hazard_class_id", sa.Integer(), nullable=False),
        sa.Column("confidence_score", sa.Numeric(precision=4, scale=3), nullable=False),
        sa.Column("bbox_x", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("bbox_y", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("bbox_width", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("bbox_height", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("severity_score", sa.Numeric(precision=4, scale=3), nullable=False),
        sa.Column("severity_level", SEVERITY_LEVEL_ENUM, nullable=False),
        sa.Column(
            "location_point",
            geoalchemy2.types.Geography(
                geometry_type="POINT",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeogFromText",
                name="geography",
            ),
            nullable=True,
        ),
        sa.Column(
            "detected_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "bbox_width > 0 AND bbox_height > 0", name=op.f("ck_hazards_bbox_positive")
        ),
        sa.CheckConstraint(
            "confidence_score BETWEEN 0 AND 1", name=op.f("ck_hazards_confidence_range")
        ),
        sa.CheckConstraint(
            "severity_score BETWEEN 0 AND 1", name=op.f("ck_hazards_severity_range")
        ),
        sa.ForeignKeyConstraint(
            ["frame_id"],
            ["video_frames.id"],
            name=op.f("fk_hazards_frame_id_video_frames"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["hazard_class_id"],
            ["hazard_classes.id"],
            name=op.f("fk_hazards_hazard_class_id_hazard_classes"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["processing_task_id"],
            ["processing_tasks.id"],
            name=op.f("fk_hazards_processing_task_id_processing_tasks"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_hazards")),
    )
    op.create_geospatial_index(
        "ix_hazards_location_gist",
        "hazards",
        ["location_point"],
        unique=False,
        postgresql_using="gist",
        postgresql_ops={},
    )
    op.create_index(
        op.f("ix_hazards_processing_task_id"),
        "hazards",
        ["processing_task_id"],
        unique=False,
    )
    op.create_index(
        "ix_hazards_severity_detected",
        "hazards",
        ["severity_level", "detected_at"],
        unique=False,
    )
    hazard_classes = sa.table(
        "hazard_classes",
        sa.column("code", sa.String),
        sa.column("label_sq", sa.String),
        sa.column("weight", sa.Numeric),
        sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(
        hazard_classes,
        [
            {"code": "pothole", "label_sq": "Gropë", "weight": 0.7, "is_active": True},
            {
                "code": "debris",
                "label_sq": "Mbeturina",
                "weight": 0.3,
                "is_active": True,
            },
            {
                "code": "pedestrian_at_risk",
                "label_sq": "Këmbësor në rrezik",
                "weight": 0.8,
                "is_active": True,
            },
            {
                "code": "flood",
                "label_sq": "Përmbytje",
                "weight": 0.9,
                "is_active": True,
            },
        ],
    )
    system_config = sa.table(
        "system_config",
        sa.column("id", sa.SmallInteger),
        sa.column("confidence_threshold", sa.Numeric),
        sa.column("severity_low_max", sa.Numeric),
        sa.column("severity_medium_max", sa.Numeric),
        sa.column("video_retention_days", sa.Integer),
        sa.column("max_video_upload_size_mb", sa.Integer),
        sa.column("hazard_dedup_distance_m", sa.Numeric),
    )
    op.bulk_insert(
        system_config,
        [
            {
                "id": 1,
                "confidence_threshold": 0.5,
                "severity_low_max": 0.3,
                "severity_medium_max": 0.6,
                "video_retention_days": 30,
                "max_video_upload_size_mb": 500,
                "hazard_dedup_distance_m": 5.0,
            }
        ],
    )


def downgrade() -> None:
    """Revert this revision."""
    op.drop_index("ix_hazards_severity_detected", table_name="hazards")
    op.drop_index(op.f("ix_hazards_processing_task_id"), table_name="hazards")
    op.drop_geospatial_index(
        "ix_hazards_location_gist",
        table_name="hazards",
        postgresql_using="gist",
        column_name="location_point",
    )
    op.drop_geospatial_table("hazards")
    op.drop_index("uq_video_frames_task_frame", table_name="video_frames")
    op.drop_index(op.f("ix_video_frames_processing_task_id"), table_name="video_frames")
    op.drop_table("video_frames")
    op.drop_table("system_config")
    op.drop_table("hazard_classes")
