"""Registration, login, and token-refresh use cases."""

from app.application.exceptions import (
    AuthenticationError,
    ConflictError,
    InactiveAccountError,
)
from app.domain.entities.user import NewUser, User
from app.domain.enums import UserRole
from app.domain.interfaces.security import IPasswordHasher, ITokenHandler
from app.domain.interfaces.user_repository import IUserRepository
from app.domain.value_objects.auth import TokenPair


class AuthenticationService:
    def __init__(
        self,
        repository: IUserRepository,
        password_hasher: IPasswordHasher,
        token_handler: ITokenHandler,
    ) -> None:
        self._repository = repository
        self._password_hasher = password_hasher
        self._token_handler = token_handler

    async def register(
        self,
        *,
        name: str,
        surname: str,
        email: str,
        password: str,
        role: UserRole,
        department: str | None,
    ) -> User:
        normalized_email = email.strip().lower()
        if await self._repository.get_by_email(normalized_email) is not None:
            raise ConflictError("An account with this email already exists.")

        new_user = NewUser(
            name=name.strip(),
            surname=surname.strip(),
            email=normalized_email,
            password_hash=self._password_hasher.hash(password),
            role=role,
            department=department.strip() if department else None,
        )
        try:
            user = await self._repository.create(new_user)
            await self._repository.commit()
            return user
        except ConflictError:
            await self._repository.rollback()
            raise

    async def login(self, email: str, password: str) -> TokenPair:
        user = await self._repository.get_by_email(email.strip().lower())
        if user is None or not self._password_hasher.verify(
            password, user.password_hash
        ):
            raise AuthenticationError("Invalid email or password.")
        if not user.is_active:
            raise InactiveAccountError("This account is inactive.")

        await self._repository.record_login(user.id)
        await self._repository.commit()
        return self._token_handler.create_token_pair(user)

    async def refresh(self, refresh_token: str) -> TokenPair:
        claims = self._token_handler.decode(refresh_token, expected_type="refresh")
        user = await self._repository.get_by_id(claims.subject)
        if user is None:
            raise AuthenticationError("The token subject no longer exists.")
        if not user.is_active:
            raise InactiveAccountError("This account is inactive.")
        return self._token_handler.create_token_pair(user)
