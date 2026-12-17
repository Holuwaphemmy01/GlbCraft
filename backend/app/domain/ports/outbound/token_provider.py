"""Outbound port for access token creation and verification."""

from abc import ABC, abstractmethod
from datetime import timedelta
from typing import Any


class TokenProvider(ABC):
    """Abstract interface for issuing and verifying signed access tokens."""

    @abstractmethod
    def create_access_token(
        self,
        subject: str,
        extra_claims: dict[str, Any] | None = None,
        expires_delta: timedelta | None = None,
    ) -> str:
        """Create and sign an access token for the given subject."""

    @abstractmethod
    def verify_access_token(self, token: str) -> dict[str, Any]:
        """Validate a token and return its decoded claims payload."""
