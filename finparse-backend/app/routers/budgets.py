"""Budget CRUD endpoints.

Handles listing, creation, update, delete, and status.
All routes prefixed with /api/v1/budgets/.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.schemas.budget import BudgetCreateRequest, BudgetUpdateRequest
from app.services.budget_service import BudgetService

router = APIRouter(prefix="/api/v1/budgets", tags=["budgets"])


@router.get("/")
async def list_budgets(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Get all budgets with current spend and percent used."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = BudgetService(db)
    result = await service.list_budgets(user_id)
    return {"success": True, "data": result}


@router.post("/")
async def create_budget(
    body: BudgetCreateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Create a new budget for a category."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = BudgetService(db)
    result = await service.create_budget(
        user_id=user_id,
        category_id=body.category_id,
        amount=body.amount,
        period=body.period,
        alert_at_percent=body.alert_at_percent,
    )
    return {"success": True, "data": result}


@router.patch("/{budget_id}")
async def update_budget(
    budget_id: uuid.UUID,
    body: BudgetUpdateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Update a budget's amount, period, or alert threshold."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = BudgetService(db)
    updates = body.model_dump(exclude_none=True)
    result = await service.update_budget(budget_id, user_id, **updates)
    return {"success": True, "data": result}


@router.delete("/{budget_id}")
async def delete_budget(
    budget_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Delete a budget."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = BudgetService(db)
    result = await service.delete_budget(budget_id, user_id)
    return {"success": True, "data": result}


@router.get("/{budget_id}/status")
async def get_budget_status(
    budget_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Get detailed budget status with spending breakdown."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = BudgetService(db)
    result = await service.get_budget_status(budget_id, user_id)
    return {"success": True, "data": result}
