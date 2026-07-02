"""Self-service profile and administrative user-management use cases."""

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from app.application.exceptions import (
    AuthenticationError,
    ConflictError,
    InvalidOperationError,
    NotFoundError,
)
from app.domain.entities.user import User
from app.domain.enums import AccountStatus, UserRole
from app.domain.interfaces.security import IPasswordHasher
from app.domain.interfaces.user_repository import IUserRepository


class UserService:
    def __init__(
        self,
        repository: IUserRepository,
        password_hasher: IPasswordHasher,
    ) -> None:
        self._repository = repository
        self._password_hasher = password_hasher

    async def update_profile(
        self, current_user: User, changes: Mapping[str, Any]
    ) -> User:
        changes = dict(changes)
        if "email" in changes:
            normalized_email = changes["email"].strip().lower()
            owner = await self._repository.get_by_email(normalized_email)
            if owner is not None and owner.id != current_user.id:
                raise ConflictError("An account with this email already exists.")
            changes["email"] = normalized_email

        if "department" in changes and current_user.role is not UserRole.OPERATOR:
            raise InvalidOperationError("Only Operator profiles contain a department.")
        try:
            user = await self._repository.update_profile(current_user.id, changes)
            await self._repository.commit()
            return user
        except ConflictError:
            await self._repository.rollback()
            raise

    async def change_password(
        self, current_user: User, current_password: str, new_password: str
    ) -> None:
        if not self._password_hasher.verify(
            current_password, current_user.password_hash
        ):
            raise AuthenticationError("The current password is incorrect.")
        if current_password == new_password:
            raise InvalidOperationError(
                "The new password must differ from the current password."
            )
        await self._repository.update_password(
            current_user.id, self._password_hasher.hash(new_password)
        )
        await self._repository.commit()

    async def list_users(self, *, offset: int, limit: int) -> tuple[list[User], int]:
        return await self._repository.list(offset=offset, limit=limit)

    async def set_status(
        self, actor: User, user_id: UUID, status: AccountStatus
    ) -> User:
        if actor.id == user_id and status is not AccountStatus.ACTIVE:
            raise InvalidOperationError("Administrators cannot suspend themselves.")
        existing = await self._repository.get_by_id(user_id)
        if existing is None:
            raise NotFoundError("User not found.")
        if existing.is_deactivated and status is not AccountStatus.DEACTIVATED:
            raise InvalidOperationError("Deactivated accounts cannot be reactivated.")
        user = await self._repository.set_status(user_id, status)
        await self._repository.commit()
        return user

    async def change_role(self, actor: User, user_id: UUID, role: UserRole) -> User:
        if actor.id == user_id and actor.role is not role:
            raise InvalidOperationError("Administrators cannot change their own role.")
        existing = await self._repository.get_by_id(user_id)
        if existing is None:
            raise NotFoundError("User not found.")
        if existing.role is role:
            return existing
        user = await self._repository.change_role(user_id, role)
        await self._repository.commit()
        return user
