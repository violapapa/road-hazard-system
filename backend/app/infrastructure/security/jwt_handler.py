"""Signed JSON Web Token adapter."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from jose import JWTError, jwt

from app.application.exceptions import AuthenticationError
from app.core.config import Settings
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.domain.interfaces.security import ITokenHandler
from app.domain.value_objects.auth import TokenClaims, TokenPair

TOKEN_ISSUER = "road-hazard-system"
TOKEN_AUDIENCE = "road-hazard-api"


class JWTHandler(ITokenHandler):
    def __init__(self, settings: Settings) -> None:
        self._secret = settings.jwt_secret_key.get_secret_value()
        self._algorithm = settings.jwt_algorithm
        self._access_lifetime = timedelta(minutes=settings.access_token_expire_minutes)
        self._refresh_lifetime = timedelta(days=settings.refresh_token_expire_days)

    def create_token_pair(self, user: User) -> TokenPair:
        now = datetime.now(UTC)
        access_token = self._encode(
            subject=user.id,
            token_type="access",
            expires_at=now + self._access_lifetime,
            now=now,
            role=user.role,
        )
        refresh_token = self._encode(
            subject=user.id,
            token_type="refresh",
            expires_at=now + self._refresh_lifetime,
            now=now,
        )
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=int(self._access_lifetime.total_seconds()),
        )

    def decode(self, token: str, expected_type: str) -> TokenClaims:
        try:
            payload = jwt.decode(
                token,
                self._secret,
                algorithms=[self._algorithm],
                issuer=TOKEN_ISSUER,
                audience=TOKEN_AUDIENCE,
                options={
                    "require_exp": True,
                    "require_iat": True,
                    "require_sub": True,
                    "require_jti": True,
                },
            )
            if payload.get("type") != expected_type:
                raise AuthenticationError("The token type is invalid.")
            subject = UUID(payload["sub"])
            role_value = payload.get("role")
            role = UserRole(role_value) if role_value is not None else None
        except AuthenticationError:
            raise
        except (JWTError, KeyError, TypeError, ValueError) as exc:
            raise AuthenticationError("The token is invalid or expired.") from exc

        return TokenClaims(subject=subject, token_type=expected_type, role=role)

    def _encode(
        self,
        *,
        subject: UUID,
        token_type: str,
        expires_at: datetime,
        now: datetime,
        role: UserRole | None = None,
    ) -> str:
        payload: dict[str, object] = {
            "sub": str(subject),
            "type": token_type,
            "iss": TOKEN_ISSUER,
            "aud": TOKEN_AUDIENCE,
            "iat": now,
            "exp": expires_at,
            "jti": str(uuid4()),
        }
        if role is not None:
            payload["role"] = role.value
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)
