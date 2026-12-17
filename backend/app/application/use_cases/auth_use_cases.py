"""Application use cases for user registration, login, and current-user resolution."""

from app.domain.exceptions import InvalidCredentialsError, InvalidTokenError
from app.domain.models.user import User
from app.domain.ports.outbound.password_hasher import PasswordHasher
from app.domain.ports.outbound.token_provider import TokenProvider
from app.domain.ports.outbound.user_repository import UserRepository


class RegisterUserUseCase:
    """Register a new user account and issue an initial JWT access token."""

    def __init__(
        self,
        user_repository: UserRepository,
        password_hasher: PasswordHasher,
        token_provider: TokenProvider,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher
        self._token_provider = token_provider

    async def execute(self, email: str, password: str) -> tuple[User, str]:
        normalized_email = email.strip().lower()
        password_hash = self._password_hasher.hash(password)
        new_user = User(
            email=normalized_email,
            password_hash=password_hash,
        )
        created_user = await self._user_repository.create(new_user)
        if created_user.id is None:
            raise RuntimeError("Persisted user is missing an identifier.")

        access_token = self._token_provider.create_access_token(
            subject=created_user.id,
            extra_claims={
                "email": created_user.email,
                "plan_tier": created_user.plan_tier,
            },
        )
        return created_user, access_token


class LoginUserUseCase:
    """Authenticate an existing user by email/password and issue a JWT access token."""

    def __init__(
        self,
        user_repository: UserRepository,
        password_hasher: PasswordHasher,
        token_provider: TokenProvider,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher
        self._token_provider = token_provider

    async def execute(self, email: str, password: str) -> tuple[User, str]:
        normalized_email = email.strip().lower()
        user = await self._user_repository.get_by_email(normalized_email)
        if (
            user is None
            or user.id is None
            or not self._password_hasher.verify(password, user.password_hash)
        ):
            raise InvalidCredentialsError("Invalid email or password.")

        access_token = self._token_provider.create_access_token(
            subject=user.id,
            extra_claims={
                "email": user.email,
                "plan_tier": user.plan_tier,
            },
        )
        return user, access_token


class GetCurrentUserUseCase:
    """Resolve the currently authenticated user from a bearer JWT access token."""

    def __init__(
        self,
        user_repository: UserRepository,
        token_provider: TokenProvider,
    ) -> None:
        self._user_repository = user_repository
        self._token_provider = token_provider

    async def execute(self, token: str) -> User:
        payload = self._token_provider.verify_access_token(token)
        subject = payload.get("sub")
        if not isinstance(subject, str) or not subject.strip():
            raise InvalidTokenError("Token subject is missing.")

        user = await self._user_repository.get_by_id(subject)
        if user is None:
            raise InvalidTokenError("User associated with token no longer exists.")
        return user
