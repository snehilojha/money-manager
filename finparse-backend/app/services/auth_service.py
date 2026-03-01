"""Authentication business logic.

Handles registration, login, token refresh, and logout.
Separates business logic from HTTP concerns (routers).
"""

import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.repositories.user_repository import UserRepository
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_phone,
    hash_token,
    verify_password,
)

logger = logging.getLogger(__name__)


class AuthService:
    """Service layer for authentication operations.

    Orchestrates user repository, password hashing, and JWT operations.
    """

    def __init__(self, db: AsyncSession, settings: Settings) -> None:
        """Initialize with database session and app settings.

        Args:
            db: Async SQLAlchemy session.
            settings: Application configuration.
        """
        self._repo = UserRepository(db)
        self._settings = settings

    async def register(
        self,
        email: str,
        password: str,
        phone: str | None = None,
    ) -> dict[str, object]:
        """Register a new user account.

        Args:
            email: User email address.
            password: Plaintext password (will be hashed).
            phone: Optional phone number (will be hashed for storage).

        Returns:
            Dict with access_token, refresh_token, and user profile.

        Raises:
            HTTPException: 409 if email already exists.
        """
        existing = await self._repo.get_by_email(email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "EMAIL_EXISTS", "message": "Email already registered"},
            )

        phone_hashed = hash_phone(phone) if phone else None
        user = await self._repo.create(
            email=email,
            hashed_password=hash_password(password),
            phone_hash=phone_hashed,
        )

        tokens = await self._create_token_pair(user.id, user.role.value)

        logger.info("User registered: id=%s", user.id)

        return {
            "access_token": tokens["access_token"],
            "refresh_token": tokens["refresh_token"],
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "email": user.email,
                "role": user.role.value,
                "is_active": user.is_active,
                "created_at": user.created_at,
            },
        }

    async def login(self, email: str, password: str) -> dict[str, object]:
        """Authenticate a user with email and password.

        Args:
            email: User email.
            password: Plaintext password.

        Returns:
            Dict with access_token, refresh_token, and user profile.

        Raises:
            HTTPException: 401 if credentials are invalid.
        """
        user = await self._repo.get_by_email(email)
        if user is None or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "code": "INVALID_CREDENTIALS",
                    "message": "Invalid email or password",
                },
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "ACCOUNT_DISABLED", "message": "Account is disabled"},
            )

        tokens = await self._create_token_pair(user.id, user.role.value)

        logger.info("User logged in: id=%s", user.id)

        return {
            "access_token": tokens["access_token"],
            "refresh_token": tokens["refresh_token"],
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "email": user.email,
                "role": user.role.value,
                "is_active": user.is_active,
                "created_at": user.created_at,
            },
        }

    async def refresh(self, refresh_token_str: str) -> dict[str, object]:
        """Refresh an access token using a valid refresh token.

        Implements token rotation: the old refresh token is revoked
        and a new pair is issued.

        Args:
            refresh_token_str: The current refresh token JWT.

        Returns:
            Dict with new access_token and refresh_token.

        Raises:
            HTTPException: 401 if token is invalid/expired/revoked.
        """
        try:
            payload = decode_token(refresh_token_str, self._settings.jwt_public_key)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "INVALID_TOKEN", "message": "Invalid refresh token"},
            )

        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "INVALID_TOKEN", "message": "Not a refresh token"},
            )

        token_hash = hash_token(refresh_token_str)
        stored_token = await self._repo.get_refresh_token_by_hash(token_hash)

        if stored_token is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "code": "TOKEN_REVOKED",
                    "message": "Refresh token has been revoked or expired",
                },
            )

        # Revoke old token (rotation)
        await self._repo.revoke_refresh_token(stored_token.id)

        user_id = uuid.UUID(str(payload["sub"]))
        user = await self._repo.get_by_id(user_id)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "USER_NOT_FOUND", "message": "User not found"},
            )

        tokens = await self._create_token_pair(user.id, user.role.value)

        logger.info("Token refreshed for user: id=%s", user.id)

        return {
            "access_token": tokens["access_token"],
            "refresh_token": tokens["refresh_token"],
            "token_type": "bearer",
        }

    async def logout(self, refresh_token_str: str) -> None:
        """Revoke a refresh token on logout.

        Args:
            refresh_token_str: The refresh token to revoke.
        """
        token_hash = hash_token(refresh_token_str)
        stored_token = await self._repo.get_refresh_token_by_hash(token_hash)
        if stored_token is not None:
            await self._repo.revoke_refresh_token(stored_token.id)
            logger.info("User logged out, token revoked: user_id=%s", stored_token.user_id)

    async def get_current_user(self, user_id: uuid.UUID) -> dict[str, object]:
        """Get the current user's profile.

        Args:
            user_id: UUID from the JWT subject claim.

        Returns:
            User profile dict.

        Raises:
            HTTPException: 404 if user not found.
        """
        user = await self._repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "USER_NOT_FOUND", "message": "User not found"},
            )
        return {
            "id": user.id,
            "email": user.email,
            "role": user.role.value,
            "is_active": user.is_active,
            "created_at": user.created_at,
        }

    async def _create_token_pair(
        self,
        user_id: uuid.UUID,
        role: str,
    ) -> dict[str, str]:
        """Create a new access + refresh token pair.

        Also stores the hashed refresh token in the database.

        Args:
            user_id: User UUID.
            role: User role string.

        Returns:
            Dict with access_token and refresh_token strings.
        """
        access = create_access_token(
            user_id=user_id,
            private_key=self._settings.jwt_private_key,
            expire_minutes=self._settings.jwt_access_token_expire_minutes,
            role=role,
        )
        refresh = create_refresh_token(
            user_id=user_id,
            private_key=self._settings.jwt_private_key,
            expire_days=self._settings.jwt_refresh_token_expire_days,
        )

        # Store hashed refresh token in DB
        expires_at = datetime.now(timezone.utc) + timedelta(
            days=self._settings.jwt_refresh_token_expire_days
        )
        await self._repo.store_refresh_token(
            user_id=user_id,
            token_hash=hash_token(refresh),
            expires_at=expires_at,
        )

        return {"access_token": access, "refresh_token": refresh}
