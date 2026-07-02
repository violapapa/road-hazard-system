"""Bcrypt password hashing adapter."""

from passlib.context import CryptContext
from passlib.exc import UnknownHashError

from app.domain.interfaces.security import IPasswordHasher

BCRYPT_MAX_PASSWORD_BYTES = 72


class PasswordHasher(IPasswordHasher):
    """Hash passwords using bcrypt with an automatically generated salt."""

    def __init__(self) -> None:
        self._context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    def hash(self, password: str) -> str:
        if len(password.encode("utf-8")) > BCRYPT_MAX_PASSWORD_BYTES:
            raise ValueError("Password exceeds bcrypt's 72-byte limit.")
        return self._context.hash(password)

    def verify(self, password: str, password_hash: str) -> bool:
        try:
            if len(password.encode("utf-8")) > BCRYPT_MAX_PASSWORD_BYTES:
                return False
            return self._context.verify(password, password_hash)
        except (TypeError, ValueError, UnknownHashError):
            return False
