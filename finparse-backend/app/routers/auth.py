"""Authentication endpoints.

Handles user registration, login, token refresh, and logout.
All routes prefixed with /api/v1/auth/.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_cached_settings, get_current_user, get_db
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
)
from app.services.auth_service import AuthService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register")
async def register(
    body: RegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_cached_settings)],
) -> dict[str, object]:
    """Register a new user account.

    Returns access token, refresh token, and user profile.
    """
    service = AuthService(db, settings)
    result = await service.register(
        email=body.email,
        password=body.password,
        phone=body.phone,
    )
    return {"success": True, "data": result}


@router.post("/login")
async def login(
    body: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_cached_settings)],
) -> dict[str, object]:
    """Authenticate with email and password.

    Returns access token, refresh token, and user profile.
    """
    service = AuthService(db, settings)
    result = await service.login(email=body.email, password=body.password)
    return {"success": True, "data": result}


@router.post("/refresh")
async def refresh(
    body: RefreshRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_cached_settings)],
) -> dict[str, object]:
    """Refresh an access token using a valid refresh token.

    Implements token rotation: old token is revoked, new pair issued.
    """
    service = AuthService(db, settings)
    result = await service.refresh(refresh_token_str=body.refresh_token)
    return {"success": True, "data": result}


@router.post("/logout")
async def logout(
    body: LogoutRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_cached_settings)],
) -> MessageResponse:
    """Revoke a refresh token on logout."""
    service = AuthService(db, settings)
    await service.logout(refresh_token_str=body.refresh_token)
    return MessageResponse(data={"message": "Logged out successfully"})


@router.get("/me")
async def get_me(
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_cached_settings)],
) -> dict[str, object]:
    """Get the current authenticated user's profile."""
    import uuid

    service = AuthService(db, settings)
    user_id = current_user["user_id"]
    if not isinstance(user_id, uuid.UUID):
        user_id = uuid.UUID(str(user_id))
    result = await service.get_current_user(user_id)
    return {"success": True, "data": result}
