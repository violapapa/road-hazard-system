from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class HazardClassConfig(BaseModel):
    id: int
    code: str
    label_sq: str
    weight: Decimal
    is_active: bool


class SystemConfigResponse(BaseModel):
    confidence_threshold: Decimal
    severity_low_max: Decimal
    severity_medium_max: Decimal
    video_retention_days: int
    hazard_dedup_distance_m: Decimal
    classes: list[HazardClassConfig]


class SystemConfigUpdate(BaseModel):
    confidence_threshold: Decimal = Field(ge=0, le=1)
    severity_low_max: Decimal = Field(ge=0, le=1)
    severity_medium_max: Decimal = Field(ge=0, le=1)
    video_retention_days: int = Field(gt=0, le=3650)
    hazard_dedup_distance_m: Decimal = Field(gt=0, le=100)
    class_weights: dict[str, Decimal]

    @model_validator(mode="after")
    def validate_thresholds(self):
        if self.severity_low_max >= self.severity_medium_max:
            raise ValueError("Low severity maximum must be below medium maximum.")
        if any(weight < 0 or weight > 1 for weight in self.class_weights.values()):
            raise ValueError("Class weights must be between 0 and 1.")
        return self


class AuditLogResponse(BaseModel):
    id: UUID
    user_id: UUID | None
    action: str
    entity_type: str | None
    entity_id: UUID | None
    details: dict
    created_at: datetime


class AuditLogListResponse(BaseModel):
    items: list[AuditLogResponse]
    total: int
