from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.ticket import SupportTicket
from app.domain.enums import TicketStatus
from app.infrastructure.database.models.ticket import SupportTicketModel


class TicketRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        reporter_id: UUID,
        subject: str,
        description: str,
        attachment_path: str | None,
    ) -> SupportTicket:
        model = SupportTicketModel(
            reporter_id=reporter_id,
            subject=subject,
            description=description,
            attachment_path=attachment_path,
        )
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self._entity(model)

    async def get(self, ticket_id: UUID) -> SupportTicket | None:
        model = await self.session.get(SupportTicketModel, ticket_id)
        return self._entity(model) if model is not None else None

    async def list_all(self, *, include_archived: bool) -> list[SupportTicket]:
        statement = select(SupportTicketModel).order_by(
            SupportTicketModel.created_at.desc()
        )
        if not include_archived:
            statement = statement.where(SupportTicketModel.is_archived.is_(False))
        return [
            self._entity(item) for item in (await self.session.scalars(statement)).all()
        ]

    async def update_status(
        self, ticket_id: UUID, status: TicketStatus
    ) -> SupportTicket | None:
        model = await self.session.get(SupportTicketModel, ticket_id)
        if model is None:
            return None
        current = self._entity(model)
        transitions = {
            TicketStatus.OPEN: {TicketStatus.IN_REVIEW},
            TicketStatus.IN_REVIEW: {TicketStatus.RESOLVED},
            TicketStatus.RESOLVED: set(),
        }
        if status == current.status or status in transitions[current.status]:
            model.status = status
            await self.session.flush()
            await self.session.refresh(model)
            return self._entity(model)
        return current

    async def archive(self, ticket_id: UUID) -> SupportTicket | None:
        model = await self.session.get(SupportTicketModel, ticket_id)
        if model is None:
            return None
        model.is_archived = True
        await self.session.flush()
        await self.session.refresh(model)
        return self._entity(model)

    async def commit(self) -> None:
        await self.session.commit()

    @staticmethod
    def _entity(model: SupportTicketModel) -> SupportTicket:
        return SupportTicket(
            model.id,
            model.reporter_id,
            model.subject,
            model.description,
            model.status,
            model.attachment_path,
            model.is_archived,
            model.created_at,
            model.updated_at,
        )
