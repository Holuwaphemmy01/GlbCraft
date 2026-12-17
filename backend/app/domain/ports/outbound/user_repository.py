"""Outbound repository port for User persistence."""

from abc import ABC, abstractmethod

from app.domain.models.user import User


class UserRepository(ABC):
    """Abstract persistence interface for User entities."""

    @abstractmethod
    async def create(self, user: User) -> User:
        """Persist a new user and return the saved entity with its assigned ID."""

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None:
        """Retrieve a user by email address, or None if not found."""

    @abstractmethod
    async def get_by_id(self, user_id: str) -> User | None:
        """Retrieve a user by its string identifier, or None if not found."""

    @abstractmethod
    async def update_credits(self, user_id: str, credits: int) -> User | None:
        """Update a user's credit balance and return the updated entity, or None if not found."""
