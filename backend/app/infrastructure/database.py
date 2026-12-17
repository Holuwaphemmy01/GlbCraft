"""MongoDB async connection lifecycle and index management."""

import logging
from typing import Any

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.infrastructure.config import get_settings

logger = logging.getLogger(__name__)


class MongoDatabase:
    """Manages an AsyncMongoClient connection, database handle, and required indexes."""

    def __init__(self) -> None:
        self._client: AsyncMongoClient[dict[str, Any]] | None = None
        self._db: AsyncDatabase[dict[str, Any]] | None = None
        self._connected: bool = False

    @property
    def is_connected(self) -> bool:
        return self._connected and self._db is not None

    @property
    def database(self) -> AsyncDatabase[dict[str, Any]]:
        if self._db is None:
            raise RuntimeError("MongoDB is not connected. Call connect() first.")
        return self._db

    async def connect(
        self,
        uri: str | None = None,
        db_name: str | None = None,
        server_selection_timeout_ms: int = 2000,
    ) -> AsyncDatabase[dict[str, Any]]:
        """Connect to MongoDB, verify with ping, and ensure required indexes."""
        settings = get_settings()
        target_uri = uri or settings.mongodb_uri
        target_db = db_name or settings.mongodb_db_name

        client: AsyncMongoClient[dict[str, Any]] = AsyncMongoClient(
            target_uri,
            tz_aware=True,
            serverSelectionTimeoutMS=server_selection_timeout_ms,
        )
        try:
            await client.admin.command("ping")
            db = client[target_db]
            await db["users"].create_index("email", unique=True, name="uq_users_email")
        except Exception:
            await client.close()
            raise

        self._client = client
        self._db = db
        self._connected = True
        logger.info("Connected to MongoDB database '%s'.", target_db)
        return db

    async def close(self) -> None:
        """Close the MongoDB client cleanly."""
        if self._client is not None:
            await self._client.close()
        self._client = None
        self._db = None
        self._connected = False


mongo_db = MongoDatabase()
