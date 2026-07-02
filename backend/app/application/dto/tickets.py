from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import TicketStatus, UserRole


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    reporter_id: UUID
    reporter_name: str
    reporter_role: UserRole
    subject: str
    description: str
    status: TicketStatus
    has_attachment: bool
    is_archived: bool
    created_at: datetime
    updated_at: datetime


class TicketStatusUpdate(BaseModel):
    status: TicketStatus


class TicketListResponse(BaseModel):
    items: list[TicketResponse]
    total: int = Field(ge=0)
