"""AI configuration, frame metadata, and geospatial hazard models."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from geoalchemy2 import Geography
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    func,
    desc,
    true,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import SeverityLevel
from app.infrastructure.database.base import Base
from app.infrastructure.database.types import SEVERITY_LEVEL_DB_ENUM

if TYPE_CHECKING:
    from app.infrastructure.database.models.user import UserModel
    from app.infrastructure.database.models.video import ProcessingTaskModel


class HazardClassModel(Base):
    __tablename__ = "hazard_classes"
    __table_args__ = (CheckConstraint("weight BETWEEN 0 AND 1", name="weight_range"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    label_sq: Mapped[str] = mapped_column(String(100), nullable=False)
    weight: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_by_user_id: Mapped[UUID | None] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    updated_by: Mapped["UserModel | None"] = relationship()
    hazards: Mapped[list["HazardModel"]] = relationship(back_populates="hazard_class")


class SystemConfigModel(Base):
    __tablename__ = "system_config"
    __table_args__ = (
        CheckConstraint("id = 1", name="singleton"),
        CheckConstraint(
            "confidence_threshold BETWEEN 0 AND 1", name="confidence_range"
        ),
        CheckConstraint(
            "severity_low_max >= 0 AND severity_low_max < severity_medium_max",
            name="severity_threshold_order",
        ),
        CheckConstraint("severity_medium_max <= 1", name="severity_medium_range"),
        CheckConstraint("video_retention_days > 0", name="retention_positive"),
        CheckConstraint("max_video_upload_size_mb = 500", name="upload_limit_500"),
        CheckConstraint("hazard_dedup_distance_m > 0", name="dedup_distance_positive"),
    )

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, default=1)
    confidence_threshold: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
    severity_low_max: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
    severity_medium_max: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
    video_retention_days: Mapped[int] = mapped_column(Integer, nullable=False)
    max_video_upload_size_mb: Mapped[int] = mapped_column(Integer, nullable=False)
    hazard_dedup_distance_m: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_by_user_id: Mapped[UUID | None] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )


class VideoFrameModel(Base):
    __tablename__ = "video_frames"
    __table_args__ = (
        CheckConstraint("frame_number >= 0", name="frame_number_nonnegative"),
        CheckConstraint("frame_timestamp_seconds >= 0", name="timestamp_nonnegative"),
        Index(
            "uq_video_frames_task_frame",
            "processing_task_id",
            "frame_number",
            unique=True,
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4
    )
    processing_task_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("processing_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    frame_number: Mapped[int] = mapped_column(Integer, nullable=False)
    frame_timestamp_seconds: Mapped[Decimal] = mapped_column(
        Numeric(10, 3), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    processing_task: Mapped["ProcessingTaskModel"] = relationship(
        back_populates="frames"
    )
    hazards: Mapped[list["HazardModel"]] = relationship(back_populates="frame")


class HazardModel(Base):
    __tablename__ = "hazards"
    __table_args__ = (
        CheckConstraint("confidence_score BETWEEN 0 AND 1", name="confidence_range"),
        CheckConstraint("bbox_width > 0 AND bbox_height > 0", name="bbox_positive"),
        CheckConstraint("severity_score BETWEEN 0 AND 1", name="severity_range"),
        Index("ix_hazards_severity_detected", "severity_level", "detected_at"),
        Index("ix_hazards_priority", desc("severity_score"), desc("detected_at")),
        Index("ix_hazards_location_gist", "location_point", postgresql_using="gist"),
    )

    id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4
    )
    frame_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("video_frames.id", ondelete="CASCADE"),
        nullable=False,
    )
    processing_task_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("processing_tasks.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    hazard_class_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("hazard_classes.id", ondelete="RESTRICT"),
        nullable=False,
    )
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
    bbox_x: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    bbox_y: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    bbox_width: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    bbox_height: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    severity_score: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
    severity_level: Mapped[SeverityLevel] = mapped_column(
        SEVERITY_LEVEL_DB_ENUM, nullable=False
    )
    location_point: Mapped[object | None] = mapped_column(
        Geography("POINT", srid=4326, spatial_index=False), nullable=True
    )
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    resolved_by_user_id: Mapped[UUID | None] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    frame: Mapped[VideoFrameModel] = relationship(back_populates="hazards")
    processing_task: Mapped["ProcessingTaskModel"] = relationship(
        back_populates="hazards"
    )
    hazard_class: Mapped[HazardClassModel] = relationship(back_populates="hazards")
