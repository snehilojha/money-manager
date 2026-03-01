"""Net worth endpoints.

Covers asset types (read-only), asset CRUD, snapshot management,
net worth summary, and historical time series.
All routes prefixed with /api/v1/networth/.
"""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.schemas.networth import (
    AssetCreateRequest,
    AssetUpdateRequest,
    SnapshotCreateRequest,
)
from app.services.networth_service import NetWorthService

router = APIRouter(prefix="/api/v1/networth", tags=["networth"])


# ---------------------------------------------------------------------------
# Asset Types — read-only, system-seeded
# ---------------------------------------------------------------------------


@router.get("/asset-types")
async def list_asset_types(
    db: Annotated[AsyncSession, Depends(get_db)],
    _current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Return all system-defined asset types with icons and categories."""
    service = NetWorthService(db)
    result = await service.list_asset_types()
    return {"success": True, "data": result}


# ---------------------------------------------------------------------------
# Assets — user portfolio items
# ---------------------------------------------------------------------------


@router.get("/assets")
async def list_assets(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """List all active assets with latest snapshot value and change."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = NetWorthService(db)
    result = await service.list_assets(user_id)
    return {"success": True, "data": result}


@router.post("/assets")
async def create_asset(
    body: AssetCreateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Create a new asset and its first value snapshot in one call."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = NetWorthService(db)
    result = await service.create_asset(
        user_id=user_id,
        name=body.name,
        asset_type_id=body.asset_type_id,
        initial_value=body.initial_value,
        notes=body.notes,
        recorded_at=body.recorded_at,
    )
    return {"success": True, "data": result}


@router.patch("/assets/{asset_id}")
async def update_asset(
    asset_id: uuid.UUID,
    body: AssetUpdateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Update asset name, notes, or active status."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = NetWorthService(db)
    updates = body.model_dump(exclude_none=True)
    result = await service.update_asset(asset_id, user_id, **updates)
    return {"success": True, "data": result}


@router.delete("/assets/{asset_id}")
async def delete_asset(
    asset_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Soft-delete an asset (is_active=False). All snapshots are preserved."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = NetWorthService(db)
    result = await service.delete_asset(asset_id, user_id)
    return {"success": True, "data": result}


# ---------------------------------------------------------------------------
# Snapshots — value update history (append-only)
# ---------------------------------------------------------------------------


@router.get("/assets/{asset_id}/history")
async def get_asset_history(
    asset_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
) -> dict[str, object]:
    """Get all snapshots for an asset ordered newest-first."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = NetWorthService(db)
    result = await service.get_asset_history(
        asset_id, user_id, date_from, date_to
    )
    return {"success": True, "data": result}


@router.post("/assets/{asset_id}/snapshot")
async def add_snapshot(
    asset_id: uuid.UUID,
    body: SnapshotCreateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Add a new value snapshot to an existing asset."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = NetWorthService(db)
    result = await service.add_snapshot(
        asset_id=asset_id,
        user_id=user_id,
        value=body.value,
        note=body.note,
        recorded_at=body.recorded_at,
    )
    return {"success": True, "data": result}


@router.delete("/snapshots/{snapshot_id}")
async def delete_snapshot(
    snapshot_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Hard-delete a single snapshot.

    Refused if it is the sole snapshot for that asset.
    """
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = NetWorthService(db)
    result = await service.delete_snapshot(snapshot_id, user_id)
    return {"success": True, "data": result}


# ---------------------------------------------------------------------------
# Net Worth Summary and History
# ---------------------------------------------------------------------------


@router.get("/summary")
async def get_summary(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Return total net worth, category breakdown, and bank account totals."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = NetWorthService(db)
    result = await service.get_net_worth_summary(user_id)
    return {"success": True, "data": result}


@router.get("/history")
async def get_history(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
    period: str = Query(
        default="30d", pattern="^(30d|90d|1y|all)$"
    ),
    group_by: str = Query(
        default="day", pattern="^(day|week|month)$"
    ),
) -> dict[str, object]:
    """Return net worth time series for the specified period."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = NetWorthService(db)
    result = await service.get_net_worth_history(user_id, period, group_by)
    return {"success": True, "data": result}
