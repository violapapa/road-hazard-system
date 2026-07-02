"""Authentication values shared through inward-facing interfaces."""

from dataclasses import dataclass
from uuid import UUID

from app.domain.enums import UserRole


@dataclass(frozen=True, slots=True)
class TokenClaims:
    subject: UUID
    token_type: str
    role: UserRole | None = None


@dataclass(frozen=True, slots=True)
class TokenPair:
    access_token: str
    refresh_token: str
    expires_in: int
