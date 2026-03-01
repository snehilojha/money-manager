"""Health check endpoint.

Returns 200 with connectivity status for DB and Redis.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_cached_settings, get_db, get_redis

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check(
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],  # type: ignore[type-arg]
    settings: Annotated[object, Depends(get_cached_settings)],
) -> dict[str, object]:
    """Return application health status including DB and Redis connectivity.

    Returns:
        dict with success=True and status of each dependency.
    """
    status: dict[str, object] = {
        "success": True,
        "data": {
            "status": "healthy",
            "environment": settings.environment.value,
            "checks": {},
        },
    }
    checks: dict[str, str] = {}

    # Check PostgreSQL
    try:
        result = await db.execute(text("SELECT 1"))
        result.scalar()
        checks["database"] = "connected"
    except Exception as exc:
        logger.error("Health check — DB failed: %s", exc)
        checks["database"] = "disconnected"
        status["success"] = False

    # Check Redis
    try:
        pong = await redis.ping()
        checks["redis"] = "connected" if pong else "disconnected"
    except Exception as exc:
        logger.error("Health check — Redis failed: %s", exc)
        checks["redis"] = "disconnected"
        status["success"] = False

    # Update the nested checks dict
    data = status["data"]
    if isinstance(data, dict):
        data["checks"] = checks
        if not status["success"]:
            data["status"] = "degraded"

    return status
