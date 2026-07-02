from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.notification import Notification
from app.domain.interfaces.notification import INotificationRepository
from app.infrastructure.database.models import NotificationModel


class NotificationRepository(INotificationRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_user(
        self, user_id: UUID, *, unread_only: bool, offset: int, limit: int
    ) -> tuple[list[Notification], int]:
        filters = [NotificationModel.user_id == user_id]
        if unread_only:
            filters.append(NotificationModel.is_read.is_(False))
        total = await self.session.scalar(
            select(func.count()).select_from(NotificationModel).where(*filters)
        )
        models = (
            await self.session.scalars(
                select(NotificationModel)
                .where(*filters)
                .order_by(NotificationModel.created_at.desc())
                .offset(offset)
                .limit(limit)
            )
        ).all()
        return [self._entity(model) for model in models], int(total or 0)

    async def mark_read(
        self, notification_id: UUID, user_id: UUID
    ) -> Notification | None:
        model = await self.session.scalar(
            select(NotificationModel).where(
                NotificationModel.id == notification_id,
                NotificationModel.user_id == user_id,
            )
        )
        if model is None:
            return None
        model.is_read = True
        await self.session.flush()
        return self._entity(model)

    async def commit(self) -> None:
        await self.session.commit()

    @staticmethod
    def _entity(model: NotificationModel) -> Notification:
        return Notification(
            model.id,
            model.user_id,
            model.type,
            model.message,
            model.related_entity_type,
            model.related_entity_id,
            model.is_read,
            model.created_at,
        )
