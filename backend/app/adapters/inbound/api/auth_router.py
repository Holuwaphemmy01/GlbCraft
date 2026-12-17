"""Authentication inbound HTTP adapter (/api/auth/*)."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.adapters.inbound.api.auth_schemas import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    UserResponse,
)
from app.application.use_cases.auth_use_cases import (
    LoginUserUseCase,
    RegisterUserUseCase,
)
from app.domain.exceptions import InvalidCredentialsError, UserAlreadyExistsError
from app.domain.models.user import User
from app.infrastructure.dependencies import (
    get_current_user,
    get_login_user_use_case,
    get_register_user_use_case,
)

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=AuthResponse,
)
async def register(
    payload: RegisterRequest,
    use_case: RegisterUserUseCase = Depends(get_register_user_use_case),
) -> AuthResponse:
    """Register a new user account and return a JWT access token."""
    try:
        user, access_token = await use_case.execute(
            email=str(payload.email),
            password=payload.password,
        )
    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        ) from exc

    return AuthResponse(
        access_token=access_token,
        user=UserResponse.from_domain(user),
    )


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=AuthResponse,
)
async def login(
    payload: LoginRequest,
    use_case: LoginUserUseCase = Depends(get_login_user_use_case),
) -> AuthResponse:
    """Authenticate an existing user and return a JWT access token."""
    try:
        user, access_token = await use_case.execute(
            email=str(payload.email),
            password=payload.password,
        )
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return AuthResponse(
        access_token=access_token,
        user=UserResponse.from_domain(user),
    )


@router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=UserResponse,
)
async def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the currently authenticated user's profile."""
    return UserResponse.from_domain(current_user)
