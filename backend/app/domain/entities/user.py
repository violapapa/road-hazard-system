"""User entities independent of persistence and web frameworks."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.enums import UserRole


@dataclass(frozen=True, slots=True)
class NewUser:
    name: str
    surname: str
    email: str
    password_hash: str
    role: UserRole
    department: str | None = None


@dataclass(frozen=True, slots=True)
class User:
    id: UUID
    name: str
    surname: str
    email: str
    password_hash: str
    role: UserRole
    is_active: bool
    created_at: datetime
    is_deactivated: bool = False
    last_login_at: datetime | None = None
    department: str | None = None
