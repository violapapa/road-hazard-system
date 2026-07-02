"""User persistence port."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any
from uuid import UUID

from app.domain.entities.user import NewUser, User
from app.domain.enums import AccountStatus, UserRole


class IUserRepository(ABC):
    @abstractmethod
    async def get_by_id(self, user_id: UUID) -> User | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    async def create(self, new_user: NewUser) -> User: ...

    @abstractmethod
    async def list(self, *, offset: int, limit: int) -> tuple[list[User], int]: ...

    @abstractmethod
    async def update_profile(
        self, user_id: UUID, changes: Mapping[str, Any]
    ) -> User: ...

    @abstractmethod
    async def update_password(self, user_id: UUID, password_hash: str) -> None: ...

    @abstractmethod
    async def record_login(self, user_id: UUID) -> None: ...

    @abstractmethod
    async def set_status(self, user_id: UUID, status: AccountStatus) -> User: ...

    @abstractmethod
    async def change_role(self, user_id: UUID, role: UserRole) -> User: ...

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...
