from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from jose import jwt
from pydantic import PostgresDsn, SecretStr

from app.application.exceptions import AuthenticationError
from app.core.config import Settings
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.infrastructure.security import JWTHandler, PasswordHasher
from app.infrastructure.security.jwt_handler import TOKEN_AUDIENCE, TOKEN_ISSUER

SECRET = "unit-test-secret-key-that-is-long-enough"


def make_settings() -> Settings:
    return Settings(
        database_url=PostgresDsn(
            "postgresql+asyncpg://user:password@localhost/database"
        ),
        jwt_secret_key=SecretStr(SECRET),
        _env_file=None,
    )


def test_password_hasher_round_trip_and_wrong_password() -> None:
    hasher = PasswordHasher()
    password_hash = hasher.hash("RoadSafety!2026")

    assert password_hash.startswith("$2b$")
    assert hasher.verify("RoadSafety!2026", password_hash)
    assert not hasher.verify("wrong-password", password_hash)
    assert not hasher.verify("RoadSafety!2026", "not-a-password-hash")


def test_jwt_handler_issues_typed_access_and_refresh_tokens() -> None:
    handler = JWTHandler(make_settings())
    user_id = uuid4()
    user = User(
        id=user_id,
        name="Ada",
        surname="Admin",
        email="ada@example.test",
        password_hash="irrelevant",
        role=UserRole.ADMIN,
        is_active=True,
        created_at=datetime.now(UTC),
    )

    pair = handler.create_token_pair(user)

    assert handler.decode(pair.access_token, "access").subject == user_id
    assert handler.decode(pair.access_token, "access").role is UserRole.ADMIN
    assert handler.decode(pair.refresh_token, "refresh").subject == user_id
    with pytest.raises(AuthenticationError):
        handler.decode(pair.refresh_token, "access")


def test_expired_jwt_is_rejected() -> None:
    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": str(uuid4()),
            "type": "access",
            "role": "OPERATOR",
            "iss": TOKEN_ISSUER,
            "aud": TOKEN_AUDIENCE,
            "iat": now - timedelta(minutes=2),
            "exp": now - timedelta(minutes=1),
            "jti": str(uuid4()),
        },
        SECRET,
        algorithm="HS256",
    )

    with pytest.raises(AuthenticationError):
        JWTHandler(make_settings()).decode(expired, "access")
