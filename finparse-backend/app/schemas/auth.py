"""Pydantic schemas for authentication endpoints.

All request bodies use extra='forbid' to reject unknown fields.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    """User registration request body."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(default=None, max_length=20)


class LoginRequest(BaseModel):
    """User login request body."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    """Token refresh request body."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str


class LogoutRequest(BaseModel):
    """Logout request body — revokes the refresh token."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str


class UserResponse(BaseModel):
    """User profile in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT token pair response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class AuthEnvelope(BaseModel):
    """Standard API success envelope for auth responses."""

    success: bool = True
    data: TokenResponse | UserResponse


class MessageResponse(BaseModel):
    """Simple message response for logout etc."""

    success: bool = True
    data: dict[str, str] = Field(default_factory=lambda: {"message": "ok"})
