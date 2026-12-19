"""FastAPI dependency injection factories and Bearer auth dependency."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.adapters.outbound.ai_providers.colab_mesh_generator import (
    ColabMeshGenerator,
)
from app.adapters.outbound.ai_providers.hf_space_mesh_generator import (
    HfSpaceMeshGenerator,
)
from app.adapters.outbound.image_processing.rembg_background_remover import (
    RembgBackgroundRemover,
)
from app.adapters.outbound.persistence.mongo_user_repository import MongoUserRepository
from app.adapters.outbound.storage.local_file_storage import LocalFileStorage
from app.application.use_cases.auth_use_cases import (
    GetCurrentUserUseCase,
    LoginUserUseCase,
    RegisterUserUseCase,
)
from app.application.use_cases.generate_mesh_use_case import GenerateMeshUseCase
from app.application.use_cases.remove_background_use_case import RemoveBackgroundUseCase
from app.domain.exceptions import InvalidTokenError, TokenExpiredError
from app.domain.models.user import User
from app.domain.ports.outbound.background_remover import BackgroundRemover
from app.domain.ports.outbound.file_storage import FileStorage
from app.domain.ports.outbound.mesh_generator import MeshGenerator
from app.domain.ports.outbound.password_hasher import PasswordHasher
from app.domain.ports.outbound.token_provider import TokenProvider
from app.domain.ports.outbound.user_repository import UserRepository
from app.infrastructure.config import get_settings
from app.infrastructure.database import mongo_db
from app.infrastructure.security.bcrypt_password_hasher import BcryptPasswordHasher
from app.infrastructure.security.jwt_token_provider import JwtTokenProvider

bearer_scheme = HTTPBearer(auto_error=False)
_background_remover_singleton = RembgBackgroundRemover()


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


def require_bearer_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    """Validate that a Bearer token is present before touching downstream repositories."""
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
    return credentials.credentials


async def get_current_user(
    token: str = Depends(require_bearer_token),
    use_case: GetCurrentUserUseCase = Depends(get_current_user_use_case),
) -> User:
    """Validate the Bearer JWT and return the authenticated User entity."""
    try:
        return await use_case.execute(token)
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


def get_background_remover() -> BackgroundRemover:
    """Return the singleton RembgBackgroundRemover so u2netp stays cached in memory."""
    return _background_remover_singleton


def get_file_storage() -> FileStorage:
    """Return a LocalFileStorage bound to the configured workspace directory."""
    return LocalFileStorage(get_settings().workspace_dir)


def get_remove_background_use_case(
    background_remover: BackgroundRemover = Depends(get_background_remover),
    file_storage: FileStorage = Depends(get_file_storage),
) -> RemoveBackgroundUseCase:
    return RemoveBackgroundUseCase(
        background_remover=background_remover,
        file_storage=file_storage,
    )


def get_mesh_generator() -> MeshGenerator:
    """Return the Hugging Face Spaces MeshGenerator adapter."""
    return HfSpaceMeshGenerator()


def get_colab_mesh_generator() -> MeshGenerator:
    """Return the Google Colab T4 GPU MeshGenerator adapter."""
    return ColabMeshGenerator()


def get_mesh_generators(
    colab_generator: MeshGenerator = Depends(get_colab_mesh_generator),
    hf_generator: MeshGenerator = Depends(get_mesh_generator),
) -> dict[str, MeshGenerator]:
    """Return the mapping of GPU mode -> MeshGenerator implementation."""
    return {
        "colab": colab_generator,
        "hf_space": hf_generator,
    }


def get_generate_mesh_use_case(
    file_storage: FileStorage = Depends(get_file_storage),
    mesh_generators: dict[str, MeshGenerator] = Depends(get_mesh_generators),
) -> GenerateMeshUseCase:
    return GenerateMeshUseCase(
        file_storage=file_storage,
        mesh_generators=mesh_generators,
    )
