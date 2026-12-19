"""Composition root and FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError

from app.adapters.inbound.api.auth_router import router as auth_router
from app.adapters.inbound.api.generation_router import router as generation_router
from app.adapters.inbound.api.health_router import router as health_router
from app.adapters.inbound.api.image_router import router as image_router
from app.infrastructure.config import get_settings
from app.infrastructure.database import mongo_db

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Manage startup and shutdown resources (MongoDB connection)."""
    application.state.mongo_db = mongo_db
    try:
        await mongo_db.connect()
    except (PyMongoError, OSError) as exc:
        logger.warning(
            "MongoDB is not reachable at startup (%s). Continuing without DB connection.",
            exc,
        )
    try:
        yield
    finally:
        await mongo_db.close()


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(title=settings.app_name, lifespan=lifespan)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health_router)
    application.include_router(auth_router)
    application.include_router(image_router)
    application.include_router(generation_router)

    return application


app = create_app()
