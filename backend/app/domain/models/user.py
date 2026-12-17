"""Core User domain entity (zero framework or database imports)."""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class User:
    """Represents a registered GLBcraft user with monetization-ready fields."""

    email: str
    password_hash: str
    id: str | None = None
    plan_tier: str = "free"
    credits: int = 5
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
