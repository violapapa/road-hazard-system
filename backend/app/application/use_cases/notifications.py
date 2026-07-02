from uuid import UUID

from app.application.exceptions import NotFoundError
from app.domain.entities.notification import Notification
from app.domain.interfaces.notification import INotificationRepository


class NotificationService:
    def __init__(self, repository: INotificationRepository) -> None:
        self.repository = repository

    async def list_for_user(
        self, user_id: UUID, *, unread_only: bool, offset: int, limit: int
    ) -> tuple[list[Notification], int]:
        return await self.repository.list_for_user(
            user_id, unread_only=unread_only, offset=offset, limit=limit
        )

    async def mark_read(self, notification_id: UUID, user_id: UUID) -> Notification:
        notification = await self.repository.mark_read(notification_id, user_id)
        if notification is None:
            raise NotFoundError("Notification not found.")
        await self.repository.commit()
        return notification
