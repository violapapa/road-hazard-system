"""Registration, login, and refresh endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto.auth import (
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenPairResponse,
)
from app.application.dto.users import UserResponse
from app.application.use_cases.authentication import AuthenticationService
from app.infrastructure.database.repositories import UserRepository
from app.infrastructure.database.repositories.administration_repository import (
    AdministrationRepository,
)
from app.infrastructure.database.session import get_session
from app.infrastructure.security import JWTHandler, PasswordHasher
from app.presentation.api.v1.dependencies import (
    get_jwt_handler,
    get_password_hasher,
    get_user_repository,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def get_authentication_service(
    repository: Annotated[UserRepository, Depends(get_user_repository)],
    password_hasher: Annotated[PasswordHasher, Depends(get_password_hasher)],
    token_handler: Annotated[JWTHandler, Depends(get_jwt_handler)],
) -> AuthenticationService:
    return AuthenticationService(repository, password_hasher, token_handler)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    request: RegisterRequest,
    service: Annotated[AuthenticationService, Depends(get_authentication_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    user = await service.register(**request.model_dump())
    await AdministrationRepository(session).audit(
        user.id, "USER_REGISTERED", "user", user.id, {"role": user.role.value}
    )
    await session.commit()
    return UserResponse.from_entity(user)


@router.post("/login", response_model=TokenPairResponse)
async def login(
    request: LoginRequest,
    service: Annotated[AuthenticationService, Depends(get_authentication_service)],
    repository: Annotated[UserRepository, Depends(get_user_repository)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TokenPairResponse:
    pair = await service.login(str(request.email), request.password)
    user = await repository.get_by_email(str(request.email).strip().lower())
    if user is not None:
        await AdministrationRepository(session).audit(
            user.id, "USER_LOGGED_IN", "user", user.id, {}
        )
        await session.commit()
    return TokenPairResponse(
        access_token=pair.access_token,
        refresh_token=pair.refresh_token,
        expires_in=pair.expires_in,
    )


@router.post("/refresh", response_model=TokenPairResponse)
async def refresh(
    request: RefreshTokenRequest,
    service: Annotated[AuthenticationService, Depends(get_authentication_service)],
) -> TokenPairResponse:
    pair = await service.refresh(request.refresh_token)
    return TokenPairResponse(
        access_token=pair.access_token,
        refresh_token=pair.refresh_token,
        expires_in=pair.expires_in,
    )
