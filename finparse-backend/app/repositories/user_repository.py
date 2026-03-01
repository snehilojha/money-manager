"""Data access layer for User and RefreshToken models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import RefreshToken, User


class UserRepository:
    """Repository for user CRUD operations.

    Encapsulates all database queries related to users and refresh tokens.
    """

    def __init__(self, db: AsyncSession) -> None:
        """Initialize with a database session.

        Args:
            db: Async SQLAlchemy session.
        """
        self._db = db

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        """Fetch a user by their UUID.

        Args:
            user_id: User primary key.

        Returns:
            User instance or None if not found.
        """
        result = await self._db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        """Fetch a user by email address.

        Args:
            email: User email (case-sensitive lookup).

        Returns:
            User instance or None if not found.
        """
        result = await self._db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        email: str,
        hashed_password: str,
        phone_hash: str | None = None,
    ) -> User:
        """Create a new user record.

        Args:
            email: User email address.
            hashed_password: Bcrypt-hashed password.
            phone_hash: SHA-256 hash of phone number (optional).

        Returns:
            Created User instance.
        """
        user = User(
            email=email,
            hashed_password=hashed_password,
            phone_hash=phone_hash,
        )
        self._db.add(user)
        await self._db.flush()
        return user

    async def store_refresh_token(
        self,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshToken:
        """Store a hashed refresh token in the database.

        Args:
            user_id: Owner user UUID.
            token_hash: SHA-256 hash of the refresh token.
            expires_at: Token expiration timestamp.

        Returns:
            Created RefreshToken instance.
        """
        rt = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self._db.add(rt)
        await self._db.flush()
        return rt

    async def get_refresh_token_by_hash(
        self, token_hash: str
    ) -> RefreshToken | None:
        """Find an active (non-revoked, non-expired) refresh token by hash.

        Args:
            token_hash: SHA-256 hash to look up.

        Returns:
            RefreshToken instance or None.
        """
        now = datetime.now(timezone.utc)
        result = await self._db.execute(
            select(RefreshToken).where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.revoked.is_(False),
                RefreshToken.expires_at > now,
            )
        )
        return result.scalar_one_or_none()

    async def revoke_refresh_token(self, token_id: uuid.UUID) -> None:
        """Revoke a refresh token by setting revoked=True.

        Args:
            token_id: RefreshToken primary key.
        """
        await self._db.execute(
            update(RefreshToken)
            .where(RefreshToken.id == token_id)
            .values(revoked=True)
        )

    async def revoke_all_user_tokens(self, user_id: uuid.UUID) -> None:
        """Revoke all refresh tokens for a user (e.g. on password change).

        Args:
            user_id: User UUID.
        """
        await self._db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked.is_(False),
            )
            .values(revoked=True)
        )
