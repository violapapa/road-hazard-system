"""Authenticated self-service profile endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.application.dto.users import (
    ChangePasswordRequest,
    UpdateProfileRequest,
    UserResponse,
)
from app.application.dto.preferences import PreferenceResponse, PreferenceUpdateRequest
from app.application.use_cases.users import UserService
from app.domain.entities.user import User
from app.infrastructure.database.repositories import UserRepository
from app.infrastructure.database.repositories import PreferenceRepository
from app.infrastructure.database.repositories.administration_repository import (
    AdministrationRepository,
)
from app.infrastructure.database.session import get_session
from sqlalchemy.ext.asyncio import AsyncSession
from app.infrastructure.security import PasswordHasher
from app.presentation.api.v1.dependencies import (
    get_current_user,
    get_password_hasher,
    get_user_repository,
)

router = APIRouter(prefix="/users", tags=["Users"])


def get_user_service(
    repository: Annotated[UserRepository, Depends(get_user_repository)],
    password_hasher: Annotated[PasswordHasher, Depends(get_password_hasher)],
) -> UserService:
    return UserService(repository, password_hasher)


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    return UserResponse.from_entity(current_user)


@router.put("/me", response_model=UserResponse)
async def update_me(
    request: UpdateProfileRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserService, Depends(get_user_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    changes = request.model_dump(exclude_unset=True)
    if "email" in changes:
        changes["email"] = str(changes["email"])
    user = await service.update_profile(current_user, changes)
    await AdministrationRepository(session).audit(
        current_user.id,
        "PROFILE_UPDATED",
        "user",
        current_user.id,
        {"fields": sorted(changes)},
    )
    await session.commit()
    return UserResponse.from_entity(user)


@router.put("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    request: ChangePasswordRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserService, Depends(get_user_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    await service.change_password(
        current_user, request.current_password, request.new_password
    )
    await AdministrationRepository(session).audit(
        current_user.id, "PASSWORD_CHANGED", "user", current_user.id, {}
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/preferences", response_model=PreferenceResponse)
async def get_preferences(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> PreferenceResponse:
    model = await PreferenceRepository(session).get(current_user.id)
    return PreferenceResponse(
        dark_mode=model.dark_mode,
        default_map_style=model.default_map_style,
        notifications_enabled=model.notifications_enabled,
    )


@router.put("/me/preferences", response_model=PreferenceResponse)
async def update_preferences(
    request: PreferenceUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> PreferenceResponse:
    model = await PreferenceRepository(session).update(
        current_user.id, request.model_dump(exclude_unset=True)
    )
    await AdministrationRepository(session).audit(
        current_user.id,
        "PREFERENCES_UPDATED",
        "user",
        current_user.id,
        {"fields": sorted(request.model_fields_set)},
    )
    await session.commit()
    return PreferenceResponse(
        dark_mode=model.dark_mode,
        default_map_style=model.default_map_style,
        notifications_enabled=model.notifications_enabled,
    )
