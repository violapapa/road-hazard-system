"""Vehicle, video-upload, and processing-task persistence models."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    false,
    func,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import VideoStatus
from app.infrastructure.database.base import Base
from app.infrastructure.database.types import VIDEO_STATUS_DB_ENUM

if TYPE_CHECKING:
    from app.infrastructure.database.models.ai import HazardModel, VideoFrameModel
    from app.infrastructure.database.models.user import UserModel


class VehicleModel(Base):
    """Dashcam calibration metadata owned by one Operator."""

    __tablename__ = "vehicles"
    __table_args__ = (
        CheckConstraint("camera_mount_height_m > 0", name="mount_height_positive"),
        CheckConstraint(
            "camera_tilt_angle_deg BETWEEN -90 AND 90",
            name="tilt_angle_range",
        ),
        CheckConstraint(
            "camera_horizontal_fov_deg > 0 AND camera_horizontal_fov_deg <= 180",
            name="horizontal_fov_range",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4
    )
    operator_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    plate_number: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    camera_mount_height_m: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )
    camera_tilt_angle_deg: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )
    camera_horizontal_fov_deg: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    operator: Mapped["UserModel"] = relationship(back_populates="vehicles")
    video_uploads: Mapped[list["VideoUploadModel"]] = relationship(
        back_populates="vehicle"
    )


class VideoUploadModel(Base):
    """Stored dashcam video and optional telemetry metadata."""

    __tablename__ = "video_uploads"
    __table_args__ = (
        CheckConstraint("file_size_bytes > 0", name="file_size_positive"),
        CheckConstraint("file_size_bytes <= 524288000", name="file_size_max_500_mib"),
        Index("ix_video_uploads_operator_uploaded", "operator_id", "uploaded_at"),
    )

    id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4
    )
    operator_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    vehicle_id: Mapped[UUID | None] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="SET NULL"),
        nullable=True,
    )
    video_file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    telemetry_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    has_gps: Mapped[bool] = mapped_column(Boolean, nullable=False)
    current_status: Mapped[VideoStatus] = mapped_column(
        VIDEO_STATUS_DB_ENUM,
        nullable=False,
        default=VideoStatus.PENDING,
        server_default=VideoStatus.PENDING.value,
    )
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    operator: Mapped["UserModel"] = relationship(back_populates="video_uploads")
    vehicle: Mapped[VehicleModel | None] = relationship(back_populates="video_uploads")
    processing_tasks: Mapped[list["ProcessingTaskModel"]] = relationship(
        back_populates="video_upload", order_by="ProcessingTaskModel.attempt_number"
    )


class ProcessingTaskModel(Base):
    """Persistent lifecycle of one asynchronous video-processing attempt."""

    __tablename__ = "processing_tasks"
    __table_args__ = (
        CheckConstraint("attempt_number >= 1", name="attempt_number_positive"),
        Index(
            "uq_processing_tasks_one_active_per_video",
            "video_upload_id",
            unique=True,
            postgresql_where=text("is_active"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4
    )
    video_upload_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("video_uploads.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attempt_number: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, server_default="1"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    status: Mapped[VideoStatus] = mapped_column(
        VIDEO_STATUS_DB_ENUM,
        nullable=False,
        default=VideoStatus.PENDING,
        server_default=VideoStatus.PENDING.value,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    video_upload: Mapped[VideoUploadModel] = relationship(
        back_populates="processing_tasks"
    )
    frames: Mapped[list["VideoFrameModel"]] = relationship(
        back_populates="processing_task"
    )
    hazards: Mapped[list["HazardModel"]] = relationship(
        back_populates="processing_task"
    )
