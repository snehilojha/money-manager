"""Analytics endpoints.

Provides summary, heatmap, trends, merchant rankings, and recurring detection.
All routes prefixed with /api/v1/analytics/.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/summary")
async def get_summary(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
    period: str = Query(default="30d", pattern="^(7d|30d|90d|12m)$"),
) -> dict[str, object]:
    """Get spending summary: income, expense, net, top categories/merchants."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = AnalyticsService(db)
    result = await service.get_summary(user_id, period)
    return {"success": True, "data": result}


@router.get("/heatmap")
async def get_heatmap(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
    year: int = Query(...),
    month: int | None = Query(default=None, ge=1, le=12),
) -> dict[str, object]:
    """Get GitHub-style spending heatmap for a year or month."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = AnalyticsService(db)
    result = await service.get_heatmap(user_id, year, month)
    return {"success": True, "data": result}


@router.get("/trends")
async def get_trends(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
    period: str = Query(default="30d", pattern="^(7d|30d|90d|12m)$"),
    group_by: str = Query(default="day", pattern="^(day|week|month)$"),
) -> dict[str, object]:
    """Get income vs expense trend data over time."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = AnalyticsService(db)
    result = await service.get_trends(user_id, period, group_by)
    return {"success": True, "data": result}


@router.get("/merchants")
async def get_merchants(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
    period: str = Query(default="30d", pattern="^(7d|30d|90d|12m)$"),
    limit: int = Query(default=10, ge=1, le=50),
) -> dict[str, object]:
    """Get top merchants ranked by spending."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = AnalyticsService(db)
    result = await service.get_merchant_rankings(user_id, period, limit)
    return {"success": True, "data": result}


@router.get("/recurring")
async def get_recurring(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Detect recurring payments from transaction history."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = AnalyticsService(db)
    result = await service.get_recurring(user_id)
    return {"success": True, "data": result}
