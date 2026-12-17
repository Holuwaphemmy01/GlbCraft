"""Outbound port for password hashing and verification."""

from abc import ABC, abstractmethod


class PasswordHasher(ABC):
    """Abstract interface for hashing and verifying plaintext passwords."""

    @abstractmethod
    def hash(self, plain_password: str) -> str:
        """Hash a plaintext password and return the encoded hash string."""

    @abstractmethod
    def verify(self, plain_password: str, hashed_password: str) -> bool:
        """Return True if plain_password matches hashed_password, False otherwise."""
