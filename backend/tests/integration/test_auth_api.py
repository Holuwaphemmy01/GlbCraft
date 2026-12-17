"""API integration tests for /api/auth/register, /api/auth/login, and /api/auth/me."""

from fastapi.testclient import TestClient

from app.domain.exceptions import UserAlreadyExistsError
from app.domain.models.user import User
from app.domain.ports.outbound.user_repository import UserRepository
from app.infrastructure.dependencies import get_user_repository
from app.main import create_app


class FakeUserRepository(UserRepository):
    """Deterministic in-memory UserRepository for offline API integration tests."""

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


def _make_test_client() -> TestClient:
    fake_repo = FakeUserRepository()
    test_app = create_app()
    test_app.dependency_overrides[get_user_repository] = lambda: fake_repo
    return TestClient(test_app)


def test_register_duplicate_login_and_me_flow() -> None:
    client = _make_test_client()

    # 1. Register returns 201 + JWT + UserResponse without password_hash
    register_resp = client.post(
        "/api/auth/register",
        json={
            "email": "Creator@GLBcraft.dev",
            "password": "StrongPassword!123",
        },
    )
    assert register_resp.status_code == 201
    register_data = register_resp.json()
    assert register_data["token_type"] == "bearer"
    assert isinstance(register_data["access_token"], str)
    assert register_data["access_token"]
    assert register_data["user"]["email"] == "creator@glbcraft.dev"
    assert register_data["user"]["plan_tier"] == "free"
    assert register_data["user"]["credits"] == 5
    assert "password_hash" not in register_data["user"]

    # 2. Duplicate registration returns 409 Conflict
    duplicate_resp = client.post(
        "/api/auth/register",
        json={
            "email": "creator@glbcraft.dev",
            "password": "AnotherPassword!456",
        },
    )
    assert duplicate_resp.status_code == 409

    # 3. Login with valid credentials returns 200 + JWT
    login_resp = client.post(
        "/api/auth/login",
        json={
            "email": "creator@glbcraft.dev",
            "password": "StrongPassword!123",
        },
    )
    assert login_resp.status_code == 200
    login_data = login_resp.json()
    assert login_data["token_type"] == "bearer"
    assert login_data["user"]["email"] == "creator@glbcraft.dev"
    assert "password_hash" not in login_data["user"]
    token = login_data["access_token"]

    # 4. Login with wrong password returns 401
    wrong_pw_resp = client.post(
        "/api/auth/login",
        json={
            "email": "creator@glbcraft.dev",
            "password": "WrongPassword!999",
        },
    )
    assert wrong_pw_resp.status_code == 401

    # 5. GET /api/auth/me with valid Bearer token returns 200
    me_resp = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    me_data = me_resp.json()
    assert me_data["id"] == register_data["user"]["id"]
    assert me_data["email"] == "creator@glbcraft.dev"
    assert me_data["plan_tier"] == "free"
    assert me_data["credits"] == 5
    assert "password_hash" not in me_data

    # 6. GET /api/auth/me without token or with invalid token returns 401
    missing_token_resp = client.get("/api/auth/me")
    assert missing_token_resp.status_code == 401

    invalid_token_resp = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert invalid_token_resp.status_code == 401
