"""Health check inbound HTTP adapter."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.infrastructure.config import Settings, get_settings

router = APIRouter(prefix="/api", tags=["Health"])


class HealthResponse(BaseModel):
    status: str
    service: str
    environment: str


@router.get("/health", response_model=HealthResponse)
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return basic service health and environment status."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
    )
