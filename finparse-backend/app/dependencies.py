"""FastAPI dependency injection functions.

Provides database sessions, Redis connections, and auth utilities.
"""

import uuid
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings

_settings_cache: Settings | None = None


def get_cached_settings() -> Settings:
    """Return a cached Settings singleton.

    Caches on first call. Override via FastAPI dependency_overrides in tests.
    """
    global _settings_cache  # noqa: PLW0603
    if _settings_cache is None:
        _settings_cache = get_settings()
    return _settings_cache


def reset_settings_cache() -> None:
    """Reset the settings cache. Used in tests."""
    global _settings_cache  # noqa: PLW0603
    _settings_cache = None


# --- Database ---

_engine = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _get_engine(settings: Settings) -> object:
    """Create or return the SQLAlchemy async engine."""
    global _engine  # noqa: PLW0603
    if _engine is None:
        _engine = create_async_engine(
            settings.database_url,
            echo=settings.is_development,
            pool_size=10,
            max_overflow=20,
        )
    return _engine


def _get_session_factory(settings: Settings) -> async_sessionmaker[AsyncSession]:
    """Create or return the async session factory."""
    global _session_factory  # noqa: PLW0603
    if _session_factory is None:
        engine = _get_engine(settings)
        _session_factory = async_sessionmaker(
            bind=engine,  # type: ignore[arg-type]
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def get_db(
    settings: Annotated[Settings, Depends(get_cached_settings)],
) -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session, rolling back on error."""
    factory = _get_session_factory(settings)
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# --- Redis ---

_redis_client: Redis | None = None  # type: ignore[type-arg]


async def get_redis(
    settings: Annotated[Settings, Depends(get_cached_settings)],
) -> Redis:  # type: ignore[type-arg]
    """Return a shared Redis client."""
    global _redis_client  # noqa: PLW0603
    if _redis_client is None:
        _redis_client = Redis.from_url(
            settings.redis_url,
            decode_responses=True,
        )
    return _redis_client


# --- Auth ---

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)
    ],
    settings: Annotated[Settings, Depends(get_cached_settings)],
) -> dict[str, object]:
    """Extract and validate the current user from the JWT bearer token.

    Args:
        credentials: HTTP Bearer token from Authorization header.
        settings: App settings for JWT public key.

    Returns:
        Dict with user_id (UUID) and role (str).

    Raises:
        HTTPException: 401 if token is missing, invalid, or expired.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authorization required"},
        )

    from app.utils.security import decode_token

    try:
        payload = decode_token(credentials.credentials, settings.jwt_public_key)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Invalid or expired token"},
        )

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Not an access token"},
        )

    return {
        "user_id": uuid.UUID(str(payload["sub"])),
        "role": str(payload.get("role", "user")),
    }
