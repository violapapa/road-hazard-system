"""Validated authentication API contracts."""

from typing import Annotated, Literal
from email_validator import EmailNotValidError, validate_email
from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from app.domain.enums import UserRole

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Password = Annotated[str, StringConstraints(min_length=12, max_length=72)]


def normalize_email(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("Email must be a string.")
    try:
        result = validate_email(
            value,
            check_deliverability=False,
            test_environment=True,
        )
    except EmailNotValidError as exc:
        raise ValueError(str(exc)) from exc
    return result.normalized


EmailAddress = Annotated[
    str,
    BeforeValidator(normalize_email),
    StringConstraints(max_length=255),
]


def validate_bcrypt_length(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password must not exceed 72 UTF-8 bytes.")
    return value


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    surname: Name
    email: EmailAddress
    password: Password
    role: Literal[UserRole.OPERATOR]
    department: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=150)
    ] = None

    _validate_password = field_validator("password")(validate_bcrypt_length)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailAddress
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class RefreshTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    refresh_token: Annotated[str, StringConstraints(min_length=1, max_length=4096)]


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(gt=0)
