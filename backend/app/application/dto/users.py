"""Validated user profile and administration API contracts."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.application.dto.auth import (
    EmailAddress,
    Password,
    validate_bcrypt_length,
)
from app.domain.entities.user import User
from app.domain.enums import AccountStatus, UserRole

OptionalName = Annotated[
    str | None, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class UserResponse(BaseModel):
    id: UUID
    name: str
    surname: str
    email: EmailAddress
    role: UserRole
    is_active: bool
    account_status: AccountStatus
    created_at: datetime
    last_login_at: datetime | None
    department: str | None

    @classmethod
    def from_entity(cls, user: User) -> "UserResponse":
        return cls(
            id=user.id,
            name=user.name,
            surname=user.surname,
            email=user.email,
            role=user.role,
            is_active=user.is_active,
            account_status=(
                AccountStatus.DEACTIVATED
                if user.is_deactivated
                else AccountStatus.ACTIVE
                if user.is_active
                else AccountStatus.SUSPENDED
            ),
            created_at=user.created_at,
            last_login_at=user.last_login_at,
            department=user.department,
        )


class UpdateProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: OptionalName = None
    surname: OptionalName = None
    email: EmailAddress | None = None
    department: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=150)
    ] = None

    @model_validator(mode="after")
    def require_change(self) -> "UpdateProfileRequest":
        if not self.model_fields_set:
            raise ValueError("At least one profile field must be supplied.")
        for field in ("name", "surname", "email"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        return self


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    new_password: Password

    _validate_new_password = field_validator("new_password")(validate_bcrypt_length)


class UpdateUserStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: AccountStatus


class UpdateUserRoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: UserRole


class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)
