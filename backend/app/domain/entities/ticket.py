from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.enums import TicketStatus


@dataclass(frozen=True, slots=True)
class SupportTicket:
    id: UUID
    reporter_id: UUID
    subject: str
    description: str
    status: TicketStatus
    attachment_path: str | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime
