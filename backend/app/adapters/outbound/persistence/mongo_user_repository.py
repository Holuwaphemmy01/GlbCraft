"""MongoDB outbound adapter implementing the UserRepository port."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.domain.exceptions import UserAlreadyExistsError
from app.domain.models.user import User
from app.domain.ports.outbound.user_repository import UserRepository


class MongoUserRepository(UserRepository):
    """Concrete UserRepository backed by a MongoDB 'users' collection."""

    def __init__(self, db: AsyncDatabase[dict[str, Any]]) -> None:
        self._collection = db["users"]

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()

    @staticmethod
    def _parse_object_id(user_id: str) -> ObjectId | None:
        try:
            return ObjectId(user_id)
        except (InvalidId, TypeError):
            return None

    @staticmethod
    def _to_domain(document: dict[str, Any]) -> User:
        created_at = document.get("created_at")
        if isinstance(created_at, datetime) and created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        elif not isinstance(created_at, datetime):
            created_at = datetime.now(timezone.utc)

        return User(
            id=str(document["_id"]),
            email=document["email"],
            password_hash=document["password_hash"],
            plan_tier=document.get("plan_tier", "free"),
            credits=document.get("credits", 5),
            created_at=created_at,
        )

    async def create(self, user: User) -> User:
        normalized_email = self._normalize_email(user.email)
        created_at = (
            user.created_at.replace(tzinfo=timezone.utc)
            if user.created_at.tzinfo is None
            else user.created_at.astimezone(timezone.utc)
        )
        document: dict[str, Any] = {
            "email": normalized_email,
            "password_hash": user.password_hash,
            "plan_tier": user.plan_tier,
            "credits": user.credits,
            "created_at": created_at,
        }

        try:
            result = await self._collection.insert_one(document)
        except DuplicateKeyError as exc:
            raise UserAlreadyExistsError(
                f"User with email '{normalized_email}' already exists."
            ) from exc

        return User(
            id=str(result.inserted_id),
            email=normalized_email,
            password_hash=user.password_hash,
            plan_tier=user.plan_tier,
            credits=user.credits,
            created_at=created_at,
        )

    async def get_by_email(self, email: str) -> User | None:
        normalized_email = self._normalize_email(email)
        document = await self._collection.find_one({"email": normalized_email})
        if document is None:
            return None
        return self._to_domain(document)

    async def get_by_id(self, user_id: str) -> User | None:
        object_id = self._parse_object_id(user_id)
        if object_id is None:
            return None
        document = await self._collection.find_one({"_id": object_id})
        if document is None:
            return None
        return self._to_domain(document)

    async def update_credits(self, user_id: str, credits: int) -> User | None:
        object_id = self._parse_object_id(user_id)
        if object_id is None:
            return None
        document = await self._collection.find_one_and_update(
            {"_id": object_id},
            {"$set": {"credits": credits}},
            return_document=ReturnDocument.AFTER,
        )
        if document is None:
            return None
        return self._to_domain(document)
