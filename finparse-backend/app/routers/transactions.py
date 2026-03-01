"""Transaction CRUD endpoints.

Handles listing, detail, update, soft-delete, and export.
All routes prefixed with /api/v1/transactions/.
"""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.schemas.transaction import TransactionUpdateRequest
from app.services.transaction_service import TransactionService

router = APIRouter(prefix="/api/v1/transactions", tags=["transactions"])


@router.get("/")
async def list_transactions(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    type: str | None = None,
    category_id: uuid.UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    search: str | None = None,
    account_id: uuid.UUID | None = None,
    needs_review: bool | None = None,
) -> dict[str, object]:
    """List transactions with filters and pagination."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = TransactionService(db)
    result = await service.list_transactions(
        user_id=user_id,
        page=page,
        per_page=per_page,
        txn_type=type,
        category_id=category_id,
        date_from=date_from,
        date_to=date_to,
        search=search,
        account_id=account_id,
        needs_review=needs_review,
    )
    return {"success": True, **result}


@router.get("/{txn_id}")
async def get_transaction(
    txn_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Get a single transaction with raw SMS text."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = TransactionService(db)
    result = await service.get_transaction(txn_id, user_id)
    return {"success": True, "data": result}


@router.patch("/{txn_id}")
async def update_transaction(
    txn_id: uuid.UUID,
    body: TransactionUpdateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Update specific fields on a transaction."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = TransactionService(db)
    updates = body.model_dump(exclude_none=True)
    result = await service.update_transaction(txn_id, user_id, **updates)
    return {"success": True, "data": result}


@router.delete("/{txn_id}")
async def delete_transaction(
    txn_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Soft-delete a transaction."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = TransactionService(db)
    result = await service.delete_transaction(txn_id, user_id)
    return {"success": True, "data": result}
