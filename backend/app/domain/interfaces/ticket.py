from typing import Protocol
from uuid import UUID

from app.domain.entities.ticket import SupportTicket
from app.domain.enums import TicketStatus


class ITicketRepository(Protocol):
    async def get(self, ticket_id: UUID) -> SupportTicket | None: ...
    async def create(
        self,
        reporter_id: UUID,
        subject: str,
        description: str,
        attachment_path: str | None,
    ) -> SupportTicket: ...
    async def list_all(self, *, include_archived: bool) -> list[SupportTicket]: ...
    async def update_status(
        self, ticket_id: UUID, status: TicketStatus
    ) -> SupportTicket | None: ...
    async def archive(self, ticket_id: UUID) -> SupportTicket | None: ...
    async def commit(self) -> None: ...
