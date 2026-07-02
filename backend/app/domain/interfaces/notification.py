from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.notification import Notification


class INotificationRepository(ABC):
    @abstractmethod
    async def list_for_user(
        self, user_id: UUID, *, unread_only: bool, offset: int, limit: int
    ) -> tuple[list[Notification], int]: ...

    @abstractmethod
    async def mark_read(
        self, notification_id: UUID, user_id: UUID
    ) -> Notification | None: ...

    @abstractmethod
    async def commit(self) -> None: ...
