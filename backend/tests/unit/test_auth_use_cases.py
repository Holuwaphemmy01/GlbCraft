"""Unit tests for Auth use cases using an in-memory fake UserRepository."""

import asyncio
from datetime import timedelta

import pytest

from app.application.use_cases.auth_use_cases import (
    GetCurrentUserUseCase,
    LoginUserUseCase,
    RegisterUserUseCase,
)
from app.domain.exceptions import (
    InvalidCredentialsError,
    InvalidTokenError,
    TokenExpiredError,
    UserAlreadyExistsError,
)
from app.domain.models.user import User
from app.domain.ports.outbound.user_repository import UserRepository
from app.infrastructure.security.bcrypt_password_hasher import BcryptPasswordHasher
from app.infrastructure.security.jwt_token_provider import JwtTokenProvider


class InMemoryUserRepository(UserRepository):
    """Lightweight in-memory UserRepository fake for fast unit tests."""

    def __init__(self) -> None:
        self._users: dict[str, User] = {}
        self._next_id = 1

    async def create(self, user: User) -> User:
        normalized_email = user.email.strip().lower()
        for existing in self._users.values():
            if existing.email == normalized_email:
                raise UserAlreadyExistsError(
                    f"User with email '{normalized_email}' already exists."
                )

        user_id = str(self._next_id)
        self._next_id += 1
        saved = User(
            id=user_id,
            email=normalized_email,
            password_hash=user.password_hash,
            plan_tier=user.plan_tier,
            credits=user.credits,
            created_at=user.created_at,
        )
        self._users[user_id] = saved
        return saved

    async def get_by_email(self, email: str) -> User | None:
        normalized_email = email.strip().lower()
        for user in self._users.values():
            if user.email == normalized_email:
                return user
        return None

    async def get_by_id(self, user_id: str) -> User | None:
        return self._users.get(user_id)

    async def update_credits(self, user_id: str, credits: int) -> User | None:
        user = self._users.get(user_id)
        if user is None:
            return None
        user.credits = credits
        return user


def _make_security() -> tuple[BcryptPasswordHasher, JwtTokenProvider]:
    hasher = BcryptPasswordHasher()
    tokens = JwtTokenProvider(
        secret_key="unit-test-auth-secret-key-at-least-32-bytes",
        algorithm="HS256",
        default_expire_minutes=60,
    )
    return hasher, tokens


def test_register_user_success_and_duplicate_rejection() -> None:
    async def scenario() -> None:
        repo = InMemoryUserRepository()
        hasher, tokens = _make_security()
        register_uc = RegisterUserUseCase(repo, hasher, tokens)

        user, access_token = await register_uc.execute(
            email="  Creator@GLBcraft.DEV ",
            password="StrongPassword!123",
        )

        assert user.id is not None
        assert user.email == "creator@glbcraft.dev"
        assert user.plan_tier == "free"
        assert user.credits == 5
        assert user.password_hash != "StrongPassword!123"
        assert hasher.verify("StrongPassword!123", user.password_hash) is True

        claims = tokens.verify_access_token(access_token)
        assert claims["sub"] == user.id
        assert claims["email"] == "creator@glbcraft.dev"
        assert claims["plan_tier"] == "free"

        with pytest.raises(UserAlreadyExistsError):
            await register_uc.execute(
                email="CREATOR@glbcraft.dev",
                password="AnotherPassword!456",
            )

    asyncio.run(scenario())


def test_login_user_success_and_invalid_credentials() -> None:
    async def scenario() -> None:
        repo = InMemoryUserRepository()
        hasher, tokens = _make_security()
        register_uc = RegisterUserUseCase(repo, hasher, tokens)
        login_uc = LoginUserUseCase(repo, hasher, tokens)

        created_user, _ = await register_uc.execute(
            email="artist@glbcraft.dev",
            password="StrongPassword!123",
        )

        logged_in_user, login_token = await login_uc.execute(
            email="  ARTIST@GLBCRAFT.DEV ",
            password="StrongPassword!123",
        )
        assert logged_in_user.id == created_user.id
        assert tokens.verify_access_token(login_token)["sub"] == created_user.id

        with pytest.raises(InvalidCredentialsError):
            await login_uc.execute(
                email="artist@glbcraft.dev",
                password="WrongPassword!999",
            )

        with pytest.raises(InvalidCredentialsError):
            await login_uc.execute(
                email="unknown@glbcraft.dev",
                password="StrongPassword!123",
            )

    asyncio.run(scenario())


def test_get_current_user_valid_expired_and_invalid_tokens() -> None:
    async def scenario() -> None:
        repo = InMemoryUserRepository()
        hasher, tokens = _make_security()
        register_uc = RegisterUserUseCase(repo, hasher, tokens)
        me_uc = GetCurrentUserUseCase(repo, tokens)

        created_user, access_token = await register_uc.execute(
            email="studio@glbcraft.dev",
            password="StrongPassword!123",
        )

        resolved = await me_uc.execute(access_token)
        assert resolved.id == created_user.id
        assert resolved.email == "studio@glbcraft.dev"

        expired_token = tokens.create_access_token(
            subject=created_user.id or "",
            expires_delta=timedelta(seconds=-5),
        )
        with pytest.raises(TokenExpiredError):
            await me_uc.execute(expired_token)

        missing_user_token = tokens.create_access_token(subject="999999")
        with pytest.raises(InvalidTokenError):
            await me_uc.execute(missing_user_token)

        with pytest.raises(InvalidTokenError):
            await me_uc.execute("not.a.valid.jwt")

    asyncio.run(scenario())
