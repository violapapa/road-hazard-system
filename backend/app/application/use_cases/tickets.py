from uuid import UUID

from app.application.exceptions import InvalidOperationError, NotFoundError
from app.domain.entities.ticket import SupportTicket
from app.domain.enums import TicketStatus
from app.domain.interfaces.ticket import ITicketRepository


class TicketService:
    def __init__(self, repository: ITicketRepository) -> None:
        self._repository = repository

    async def create(
        self,
        reporter_id: UUID,
        subject: str,
        description: str,
        attachment_path: str | None,
    ) -> SupportTicket:
        ticket = await self._repository.create(
            reporter_id, subject.strip(), description.strip(), attachment_path
        )
        await self._repository.commit()
        return ticket

    async def list_all(self, include_archived: bool = False) -> list[SupportTicket]:
        return await self._repository.list_all(include_archived=include_archived)

    async def update_status(
        self, ticket_id: UUID, status: TicketStatus
    ) -> SupportTicket:
        ticket = await self._repository.update_status(ticket_id, status)
        if ticket is None:
            raise NotFoundError("Support ticket not found.")
        transitions = {
            TicketStatus.OPEN: {TicketStatus.IN_REVIEW},
            TicketStatus.IN_REVIEW: {TicketStatus.RESOLVED},
            TicketStatus.RESOLVED: set(),
        }
        if status != ticket.status and status not in transitions[ticket.status]:
            raise InvalidOperationError("Invalid support-ticket status transition.")
        await self._repository.commit()
        return ticket

    async def archive(self, ticket_id: UUID) -> SupportTicket:
        existing = await self._repository.get(ticket_id)
        if existing is None:
            raise NotFoundError("Support ticket not found.")
        if existing.status is not TicketStatus.RESOLVED:
            raise InvalidOperationError(
                "Only resolved support tickets can be archived."
            )
        ticket = await self._repository.archive(ticket_id)
        if ticket is None:
            raise NotFoundError("Support ticket not found.")
        await self._repository.commit()
        return ticket
