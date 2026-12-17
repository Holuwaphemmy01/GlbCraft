"""FastAPI dependency injection factories and Bearer auth dependency."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.adapters.outbound.persistence.mongo_user_repository import MongoUserRepository
from app.application.use_cases.auth_use_cases import (
    GetCurrentUserUseCase,
    LoginUserUseCase,
    RegisterUserUseCase,
)
from app.domain.exceptions import InvalidTokenError, TokenExpiredError
from app.domain.models.user import User
from app.domain.ports.outbound.password_hasher import PasswordHasher
from app.domain.ports.outbound.token_provider import TokenProvider
from app.domain.ports.outbound.user_repository import UserRepository
from app.infrastructure.database import mongo_db
from app.infrastructure.security.bcrypt_password_hasher import BcryptPasswordHasher
from app.infrastructure.security.jwt_token_provider import JwtTokenProvider

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_repository() -> UserRepository:
    """Return a MongoUserRepository bound to the active MongoDB database."""
    if not mongo_db.is_connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is unavailable.",
        )
    return MongoUserRepository(mongo_db.database)


def get_password_hasher() -> PasswordHasher:
    """Return the bcrypt PasswordHasher implementation."""
    return BcryptPasswordHasher()


def get_token_provider() -> TokenProvider:
    """Return the PyJWT TokenProvider implementation."""
    return JwtTokenProvider()


def get_register_user_use_case(
    user_repository: UserRepository = Depends(get_user_repository),
    password_hasher: PasswordHasher = Depends(get_password_hasher),
    token_provider: TokenProvider = Depends(get_token_provider),
) -> RegisterUserUseCase:
    return RegisterUserUseCase(
        user_repository=user_repository,
        password_hasher=password_hasher,
        token_provider=token_provider,
    )


def get_login_user_use_case(
    user_repository: UserRepository = Depends(get_user_repository),
    password_hasher: PasswordHasher = Depends(get_password_hasher),
    token_provider: TokenProvider = Depends(get_token_provider),
) -> LoginUserUseCase:
    return LoginUserUseCase(
        user_repository=user_repository,
        password_hasher=password_hasher,
        token_provider=token_provider,
    )


def get_current_user_use_case(
    user_repository: UserRepository = Depends(get_user_repository),
    token_provider: TokenProvider = Depends(get_token_provider),
) -> GetCurrentUserUseCase:
    return GetCurrentUserUseCase(
        user_repository=user_repository,
        token_provider=token_provider,
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    use_case: GetCurrentUserUseCase = Depends(get_current_user_use_case),
) -> User:
    """Extract Bearer JWT, validate it, and return the authenticated User entity."""
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return await use_case.execute(credentials.credentials)
    except TokenExpiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
