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


class InvalidImageError(DomainError):
    """Raised when an uploaded image has an unsupported format or cannot be decoded."""


class ImageTooLargeError(DomainError):
    """Raised when an uploaded image exceeds the maximum allowed byte size."""


class CutoutNotFoundError(DomainError):
    """Raised when the preprocessed cutout for a job_id cannot be found."""


class GpuProviderBusyError(DomainError):
    """Raised when a free cloud GPU provider is busy, queued, rate-limited, or timed out."""


class MeshGenerationError(DomainError):
    """Raised when upstream 3D mesh generation fails unexpectedly."""


class InvalidGpuUrlError(DomainError):
    """Raised when a custom Colab/worker GPU URL is missing or malformed."""
