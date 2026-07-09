from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.domain.enums import SeverityLevel


class HazardResponse(BaseModel):
    id: UUID
    video_id: UUID
    frame_timestamp_seconds: float
    class_code: str
    class_label: str
    confidence_score: float
    bbox_x: float
    bbox_y: float
    bbox_width: float
    bbox_height: float
    severity_score: float
    severity_level: SeverityLevel
    latitude: float | None
    longitude: float | None
    zone_id: UUID | None = None
    zone_name: str | None = None
    detected_at: datetime
    resolved_at: datetime | None = None
    resolved_by_user_id: UUID | None = None


class HazardListResponse(BaseModel):
    items: list[HazardResponse]
    total: int = Field(ge=0)


class ZoneCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    type: Literal["Polygon"] = "Polygon"
    coordinates: list[list[list[float]]]

    @field_validator("coordinates")
    @classmethod
    def validate_polygon(
        cls, value: list[list[list[float]]]
    ) -> list[list[list[float]]]:
        if len(value) != 1 or len(value[0]) < 4:
            raise ValueError(
                "A single polygon ring with at least four positions is required."
            )
        ring = value[0]
        if ring[0] != ring[-1] or any(len(position) != 2 for position in ring):
            raise ValueError(
                "Polygon ring must be closed and positions must be [longitude, latitude]."
            )
        if any(
            not (-180 <= position[0] <= 180 and -90 <= position[1] <= 90)
            for position in ring
        ):
            raise ValueError("Polygon coordinates are outside WGS84 bounds.")
        return value


class ZoneUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class ZoneResponse(BaseModel):
    id: UUID
    name: str
    created_by_user_id: UUID
    coordinates: list[list[list[float]]]
    created_at: datetime
