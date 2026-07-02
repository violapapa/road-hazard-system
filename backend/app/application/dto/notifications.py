from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.domain.entities.notification import Notification


class NotificationResponse(BaseModel):
    id: UUID
    type: str
    message: str
    related_entity_type: str | None
    related_entity_id: UUID | None
    is_read: bool
    created_at: datetime

    @classmethod
    def from_entity(cls, value: Notification) -> "NotificationResponse":
        return cls(**{field: getattr(value, field) for field in cls.model_fields})


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)
