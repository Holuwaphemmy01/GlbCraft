"""Integration tests for MongoUserRepository against a live MongoDB instance."""

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any

from bson import ObjectId
from pymongo.errors import PyMongoError
import pytest

from app.adapters.outbound.persistence.mongo_user_repository import MongoUserRepository
from app.domain.exceptions import UserAlreadyExistsError
from app.domain.models.user import User
from app.infrastructure.config import get_settings
from app.infrastructure.database import MongoDatabase


def _run_with_repo(
    test_coro: Callable[[MongoUserRepository], Coroutine[Any, Any, None]],
) -> None:
    """Connect to an isolated test DB, run test_coro, or skip if MongoDB is unreachable."""

    async def _runner() -> None:
        settings = get_settings()
        test_db_name = f"{settings.mongodb_db_name}_test"
        mongo = MongoDatabase()
        try:
            db = await mongo.connect(
                uri=settings.mongodb_uri,
                db_name=test_db_name,
                server_selection_timeout_ms=1500,
            )
        except (PyMongoError, OSError) as exc:
            pytest.skip(
                f"MongoDB not reachable at '{settings.mongodb_uri}' ({exc}); "
                "skipping MongoUserRepository integration tests."
            )

        try:
            await db["users"].delete_many({})
            repo = MongoUserRepository(db)
            await test_coro(repo)
        finally:
            await db["users"].delete_many({})
            await mongo.close()

    asyncio.run(_runner())


def test_mongo_user_repository_crud_and_duplicate_rejection() -> None:
    async def scenario(repo: MongoUserRepository) -> None:
        # 1. Create user with mixed-case/whitespace email
        created = await repo.create(
            User(
                email="  Artist@GLBcraft.DEV  ",
                password_hash="hashed-pw-1",
            )
        )
        assert created.id is not None
        assert created.email == "artist@glbcraft.dev"
        assert created.plan_tier == "free"
        assert created.credits == 5

        # 2. Duplicate email (case-insensitive) raises domain UserAlreadyExistsError
        with pytest.raises(UserAlreadyExistsError):
            await repo.create(
                User(
                    email="ARTIST@glbcraft.dev",
                    password_hash="hashed-pw-2",
                )
            )

        # 3. Lookup by email (case-insensitive) and unknown email
        by_email = await repo.get_by_email("  ARTIST@GLBCRAFT.DEV ")
        assert by_email is not None
        assert by_email.id == created.id
        assert by_email.email == "artist@glbcraft.dev"
        assert await repo.get_by_email("missing@glbcraft.dev") is None

        # 4. Lookup by ID, invalid ObjectId, and unknown ObjectId
        by_id = await repo.get_by_id(created.id)
        assert by_id is not None
        assert by_id.email == "artist@glbcraft.dev"
        assert await repo.get_by_id("not-a-valid-object-id") is None
        assert await repo.get_by_id(str(ObjectId())) is None

        # 5. Update credits and handle invalid/unknown IDs safely
        updated = await repo.update_credits(created.id, 12)
        assert updated is not None
        assert updated.credits == 12

        reloaded = await repo.get_by_id(created.id)
        assert reloaded is not None
        assert reloaded.credits == 12

        assert await repo.update_credits("invalid-id", 99) is None
        assert await repo.update_credits(str(ObjectId()), 99) is None

    _run_with_repo(scenario)
