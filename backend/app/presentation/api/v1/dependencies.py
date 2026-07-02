"""Authentication and authorization dependencies for API v1."""

from collections.abc import Awaitable, Callable
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.exceptions import AuthenticationError
from app.core.config import Settings, get_settings
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.infrastructure.database.repositories import UserRepository
from app.infrastructure.database.session import get_session
from app.infrastructure.security import JWTHandler, PasswordHasher

bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache
def get_password_hasher() -> PasswordHasher:
    return PasswordHasher()


def get_jwt_handler(settings: Annotated[Settings, Depends(get_settings)]) -> JWTHandler:
    return JWTHandler(settings)


def get_user_repository(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserRepository:
    return UserRepository(session)


async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Security(bearer_scheme)
    ],
    repository: Annotated[UserRepository, Depends(get_user_repository)],
    token_handler: Annotated[JWTHandler, Depends(get_jwt_handler)],
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication credentials are invalid or missing.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized
    try:
        claims = token_handler.decode(credentials.credentials, expected_type="access")
    except AuthenticationError as exc:
        raise unauthorized from exc
    user = await repository.get_by_id(claims.subject)
    if user is None or not user.is_active:
        raise unauthorized
    return user


def require_role(
    allowed_roles: set[UserRole],
) -> Callable[..., Awaitable[User]]:
    async def role_dependency(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This action is not permitted for the current role.",
            )
        return current_user

    return role_dependency


require_admin = require_role({UserRole.ADMIN})
require_operator = require_role({UserRole.OPERATOR})
