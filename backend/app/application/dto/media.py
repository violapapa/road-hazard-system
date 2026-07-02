"""Vehicle and video-upload API contracts."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.domain.entities.media import Vehicle, VideoUpload
from app.domain.enums import VideoStatus

PlateNumber = Annotated[
    str,
    BeforeValidator(
        lambda value: value.strip().upper() if isinstance(value, str) else value
    ),
    StringConstraints(
        min_length=2,
        max_length=20,
        pattern=r"^[A-Z0-9 -]+$",
    ),
]


class VehicleCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plate_number: PlateNumber
    camera_mount_height_m: Decimal = Field(gt=0, max_digits=5, decimal_places=2)
    camera_tilt_angle_deg: Decimal = Field(
        ge=-90, le=90, max_digits=5, decimal_places=2
    )
    camera_horizontal_fov_deg: Decimal = Field(
        gt=0, le=180, max_digits=5, decimal_places=2
    )


class VehicleUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plate_number: PlateNumber | None = None
    camera_mount_height_m: Decimal | None = Field(
        default=None, gt=0, max_digits=5, decimal_places=2
    )
    camera_tilt_angle_deg: Decimal | None = Field(
        default=None, ge=-90, le=90, max_digits=5, decimal_places=2
    )
    camera_horizontal_fov_deg: Decimal | None = Field(
        default=None, gt=0, le=180, max_digits=5, decimal_places=2
    )
    is_active: bool | None = None

    @model_validator(mode="after")
    def require_change(self) -> "VehicleUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one vehicle field must be supplied.")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Vehicle update fields cannot be null.")
        return self


class VehicleResponse(BaseModel):
    id: UUID
    operator_id: UUID
    plate_number: str
    camera_mount_height_m: Decimal
    camera_tilt_angle_deg: Decimal
    camera_horizontal_fov_deg: Decimal
    is_active: bool
    created_at: datetime

    @classmethod
    def from_entity(cls, vehicle: Vehicle) -> "VehicleResponse":
        return cls(**{field: getattr(vehicle, field) for field in cls.model_fields})


class VideoResponse(BaseModel):
    id: UUID
    vehicle_id: UUID | None
    original_filename: str
    file_size_bytes: int
    has_gps: bool
    current_status: VideoStatus
    uploaded_at: datetime

    @classmethod
    def from_entity(cls, video: VideoUpload) -> "VideoResponse":
        return cls(**{field: getattr(video, field) for field in cls.model_fields})


class VideoUploadAcceptedResponse(VideoResponse):
    processing_task_id: UUID
    status_url: str
    warning: str | None = None


class VideoListResponse(BaseModel):
    items: list[VideoResponse]
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)
