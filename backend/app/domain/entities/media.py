"""Media-pipeline domain entities."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.domain.enums import VideoStatus


@dataclass(frozen=True, slots=True)
class Vehicle:
    id: UUID
    operator_id: UUID
    plate_number: str
    camera_mount_height_m: Decimal
    camera_tilt_angle_deg: Decimal
    camera_horizontal_fov_deg: Decimal
    is_active: bool
    created_at: datetime


@dataclass(frozen=True, slots=True)
class VideoUpload:
    id: UUID
    operator_id: UUID
    vehicle_id: UUID | None
    video_file_path: str
    telemetry_file_path: str | None
    original_filename: str
    file_size_bytes: int
    has_gps: bool
    current_status: VideoStatus
    is_deleted: bool
    deleted_at: datetime | None
    uploaded_at: datetime


@dataclass(frozen=True, slots=True)
class ProcessingTask:
    id: UUID
    video_upload_id: UUID
    attempt_number: int
    is_active: bool
    status: VideoStatus
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None
    created_at: datetime
