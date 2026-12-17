"""Domain exceptions (framework-agnostic)."""


class DomainError(Exception):
    """Base exception for domain-level errors."""


class UserAlreadyExistsError(DomainError):
    """Raised when attempting to create a user with an already-registered email."""


class UserNotFoundError(DomainError):
    """Raised when a requested user cannot be found."""


class InvalidCredentialsError(DomainError):
    """Raised when login credentials (email or password) are invalid."""


class InvalidTokenError(DomainError):
    """Raised when an access token is malformed, tampered with, or otherwise invalid."""


class TokenExpiredError(DomainError):
    """Raised when an access token has expired."""
