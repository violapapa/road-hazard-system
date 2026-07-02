"""Security ports consumed by application use cases."""

from abc import ABC, abstractmethod

from app.domain.entities.user import User
from app.domain.value_objects.auth import TokenClaims, TokenPair


class IPasswordHasher(ABC):
    @abstractmethod
    def hash(self, password: str) -> str:
        """Return a one-way password hash."""

    @abstractmethod
    def verify(self, password: str, password_hash: str) -> bool:
        """Safely compare a password with a stored hash."""


class ITokenHandler(ABC):
    @abstractmethod
    def create_token_pair(self, user: User) -> TokenPair:
        """Issue access and refresh tokens for a user."""

    @abstractmethod
    def decode(self, token: str, expected_type: str) -> TokenClaims:
        """Validate a JWT and return its trusted claims."""
