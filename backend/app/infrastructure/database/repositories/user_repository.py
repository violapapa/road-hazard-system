"""SQLAlchemy implementation of the user persistence port."""

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.application.exceptions import ConflictError, NotFoundError
from app.domain.entities.user import NewUser, User
from app.domain.enums import AccountStatus, MapStyle, UserRole
from app.domain.interfaces.user_repository import IUserRepository
from app.infrastructure.database.models import (
    AdminProfileModel,
    OperatorProfileModel,
    PlannerProfileModel,
    UserModel,
    UserPreferenceModel,
)

PROFILE_LOADERS = (
    selectinload(UserModel.operator_profile),
    selectinload(UserModel.planner_profile),
    selectinload(UserModel.admin_profile),
)


class UserRepository(IUserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: UUID) -> User | None:
        model = await self._session.scalar(
            select(UserModel).options(*PROFILE_LOADERS).where(UserModel.id == user_id)
        )
        return self._to_entity(model) if model is not None else None

    async def get_by_email(self, email: str) -> User | None:
        model = await self._session.scalar(
            select(UserModel).options(*PROFILE_LOADERS).where(UserModel.email == email)
        )
        return self._to_entity(model) if model is not None else None

    async def create(self, new_user: NewUser) -> User:
        model = UserModel(
            name=new_user.name,
            surname=new_user.surname,
            email=new_user.email,
            password_hash=new_user.password_hash,
            role=new_user.role,
        )
        self._session.add(model)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            raise ConflictError("An account with this email already exists.") from exc

        self._session.add(self._profile_for(new_user.role, model.id, new_user))
        self._session.add(
            UserPreferenceModel(
                user_id=model.id,
                dark_mode=False,
                default_map_style=MapStyle.TOPOGRAPHIC,
                notifications_enabled=True,
            )
        )
        await self._session.flush()
        created = await self.get_by_id(model.id)
        if created is None:  # pragma: no cover - defensive invariant
            raise RuntimeError("The newly created user could not be reloaded.")
        return created

    async def list(self, *, offset: int, limit: int) -> tuple[list[User], int]:
        total = await self._session.scalar(select(func.count()).select_from(UserModel))
        models = (
            await self._session.scalars(
                select(UserModel)
                .options(*PROFILE_LOADERS)
                .order_by(UserModel.created_at.desc(), UserModel.id)
                .offset(offset)
                .limit(limit)
            )
        ).all()
        return [self._to_entity(model) for model in models], int(total or 0)

    async def update_profile(self, user_id: UUID, changes: Mapping[str, Any]) -> User:
        model = await self._get_model(user_id)
        for field in ("name", "surname", "email"):
            if field in changes:
                setattr(model, field, changes[field])

        if "department" in changes and model.operator_profile is not None:
            model.operator_profile.department = changes["department"]
        try:
            await self._session.flush()
        except IntegrityError as exc:
            raise ConflictError("An account with this email already exists.") from exc
        updated = await self.get_by_id(user_id)
        if updated is None:  # pragma: no cover
            raise RuntimeError("The updated user could not be reloaded.")
        return updated

    async def update_password(self, user_id: UUID, password_hash: str) -> None:
        model = await self._get_model(user_id)
        model.password_hash = password_hash
        await self._session.flush()

    async def record_login(self, user_id: UUID) -> None:
        from datetime import UTC, datetime

        model = await self._get_model(user_id)
        model.last_login_at = datetime.now(UTC)
        await self._session.flush()

    async def set_status(self, user_id: UUID, status: AccountStatus) -> User:
        model = await self._get_model(user_id)
        model.is_active = status is AccountStatus.ACTIVE
        model.is_deactivated = status is AccountStatus.DEACTIVATED
        await self._session.flush()
        updated = await self.get_by_id(user_id)
        if updated is None:  # pragma: no cover
            raise RuntimeError("The updated user could not be reloaded.")
        return updated

    async def change_role(self, user_id: UUID, role: UserRole) -> User:
        model = await self._get_model(user_id)
        profile_types = (
            OperatorProfileModel,
            PlannerProfileModel,
            AdminProfileModel,
        )
        for profile_type in profile_types:
            await self._session.execute(
                delete(profile_type).where(profile_type.user_id == user_id)
            )
        model.role = role
        self._session.add(self._profile_for(role, user_id))
        await self._session.flush()
        self._session.expire(model)
        updated = await self.get_by_id(user_id)
        if updated is None:  # pragma: no cover
            raise RuntimeError("The role-updated user could not be reloaded.")
        return updated

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()

    async def _get_model(self, user_id: UUID) -> UserModel:
        model = await self._session.scalar(
            select(UserModel).options(*PROFILE_LOADERS).where(UserModel.id == user_id)
        )
        if model is None:
            raise NotFoundError("User not found.")
        return model

    @staticmethod
    def _profile_for(
        role: UserRole, user_id: UUID, new_user: NewUser | None = None
    ) -> OperatorProfileModel | PlannerProfileModel | AdminProfileModel:
        if role is UserRole.OPERATOR:
            return OperatorProfileModel(
                user_id=user_id,
                department=new_user.department if new_user else None,
            )
        if role is UserRole.PLANNER:
            return PlannerProfileModel(user_id=user_id)
        return AdminProfileModel(user_id=user_id)

    @staticmethod
    def _to_entity(model: UserModel) -> User:
        return User(
            id=model.id,
            name=model.name,
            surname=model.surname,
            email=model.email,
            password_hash=model.password_hash,
            role=model.role,
            is_active=model.is_active,
            is_deactivated=model.is_deactivated,
            created_at=model.created_at,
            last_login_at=model.last_login_at,
            department=(
                model.operator_profile.department
                if model.operator_profile is not None
                else None
            ),
        )
