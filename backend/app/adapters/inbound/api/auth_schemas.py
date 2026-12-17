"""Pydantic request and response DTOs for authentication endpoints."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.domain.models.user import User


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: str
    email: str
    plan_tier: str
    credits: int
    created_at: datetime

    @classmethod
    def from_domain(cls, user: User) -> "UserResponse":
        if user.id is None:
            raise ValueError("Cannot serialize a User without an id.")
        return cls(
            id=user.id,
            email=user.email,
            plan_tier=user.plan_tier,
            credits=user.credits,
            created_at=user.created_at,
        )


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
