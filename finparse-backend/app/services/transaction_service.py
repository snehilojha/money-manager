"""Transaction business logic service.

Handles CRUD operations, filtering, and export for transactions.
"""

import uuid
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.transaction_repository import TransactionRepository


class TransactionService:
    """Service layer for transaction operations."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize with database session.

        Args:
            db: Async SQLAlchemy session.
        """
        self._repo = TransactionRepository(db)

    async def list_transactions(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        per_page: int = 20,
        txn_type: str | None = None,
        category_id: uuid.UUID | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        search: str | None = None,
        account_id: uuid.UUID | None = None,
        needs_review: bool | None = None,
    ) -> dict[str, object]:
        """List transactions with filters and pagination.

        Args:
            user_id: Owner user UUID.
            page: Page number.
            per_page: Items per page.
            txn_type: Type filter.
            category_id: Category filter.
            date_from: Start date.
            date_to: End date.
            search: Merchant search string.
            account_id: Account filter.
            needs_review: Review status filter.

        Returns:
            Dict with data list and pagination metadata.
        """
        transactions, total = await self._repo.list_filtered(
            user_id=user_id,
            page=page,
            per_page=per_page,
            txn_type=txn_type,
            category_id=category_id,
            date_from=date_from,
            date_to=date_to,
            search=search,
            account_id=account_id,
            needs_review=needs_review,
        )

        return {
            "data": [
                {
                    "id": t.id,
                    "type": t.type.value if hasattr(t.type, "value") else t.type,
                    "amount": str(t.amount),
                    "currency": t.currency,
                    "merchant": t.merchant,
                    "category_id": t.category_id,
                    "balance_after": str(t.balance_after) if t.balance_after else None,
                    "bank_name": t.bank_name,
                    "transaction_ref": t.transaction_ref,
                    "timestamp": t.timestamp.isoformat() if t.timestamp else None,
                    "confidence_score": t.confidence_score,
                    "needs_review": t.needs_review,
                    "user_verified": t.user_verified,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
                for t in transactions
            ],
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total,
            },
        }

    async def get_transaction(
        self, txn_id: uuid.UUID, user_id: uuid.UUID
    ) -> dict[str, object]:
        """Get a single transaction with raw SMS data.

        Args:
            txn_id: Transaction primary key.
            user_id: Owner user UUID.

        Returns:
            Transaction dict including raw SMS text.

        Raises:
            HTTPException: 404 if not found.
        """
        txn = await self._repo.get_by_id(txn_id, user_id)
        if txn is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Transaction not found"},
            )

        raw_sms = None
        if txn.sms is not None:
            raw_sms = txn.sms.raw_text

        return {
            "id": txn.id,
            "type": txn.type.value if hasattr(txn.type, "value") else txn.type,
            "amount": str(txn.amount),
            "currency": txn.currency,
            "merchant": txn.merchant,
            "category_id": txn.category_id,
            "balance_after": str(txn.balance_after) if txn.balance_after else None,
            "bank_name": txn.bank_name,
            "transaction_ref": txn.transaction_ref,
            "timestamp": txn.timestamp.isoformat() if txn.timestamp else None,
            "confidence_score": txn.confidence_score,
            "needs_review": txn.needs_review,
            "user_verified": txn.user_verified,
            "created_at": txn.created_at.isoformat() if txn.created_at else None,
            "raw_sms": raw_sms,
        }

    async def update_transaction(
        self,
        txn_id: uuid.UUID,
        user_id: uuid.UUID,
        **kwargs: object,
    ) -> dict[str, object]:
        """Update specific fields on a transaction.

        Args:
            txn_id: Transaction primary key.
            user_id: Owner user UUID.
            **kwargs: Fields to update.

        Returns:
            Updated transaction dict.

        Raises:
            HTTPException: 404 if not found.
        """
        txn = await self._repo.update_fields(txn_id, user_id, **kwargs)
        if txn is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Transaction not found"},
            )
        return {"id": txn.id, "updated": True}

    async def delete_transaction(
        self, txn_id: uuid.UUID, user_id: uuid.UUID
    ) -> dict[str, object]:
        """Soft-delete a transaction.

        Args:
            txn_id: Transaction primary key.
            user_id: Owner user UUID.

        Returns:
            Confirmation dict.

        Raises:
            HTTPException: 404 if not found.
        """
        deleted = await self._repo.soft_delete(txn_id, user_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Transaction not found"},
            )
        return {"id": txn_id, "deleted": True}

    async def review_transaction(
        self,
        txn_id: uuid.UUID,
        user_id: uuid.UUID,
        confirmed: bool,
        corrections: dict[str, object] | None = None,
    ) -> dict[str, object]:
        """Review a parsed transaction — confirm or correct.

        Args:
            txn_id: Transaction primary key.
            user_id: Owner user UUID.
            confirmed: Whether the parse result is correct.
            corrections: Optional field corrections if not confirmed.

        Returns:
            Review result dict.

        Raises:
            HTTPException: 404 if not found.
        """
        update_fields: dict[str, object] = {
            "user_verified": True,
            "needs_review": False,
        }

        if not confirmed and corrections:
            update_fields.update(corrections)

        txn = await self._repo.update_fields(txn_id, user_id, **update_fields)
        if txn is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Transaction not found"},
            )
        return {"id": txn.id, "reviewed": True, "confirmed": confirmed}

    async def get_review_queue(
        self, user_id: uuid.UUID
    ) -> list[dict[str, object]]:
        """Get transactions needing review.

        Args:
            user_id: Owner user UUID.

        Returns:
            List of transaction dicts needing review.
        """
        transactions = await self._repo.get_review_queue(user_id)
        return [
            {
                "id": t.id,
                "type": t.type.value if hasattr(t.type, "value") else t.type,
                "amount": str(t.amount),
                "currency": t.currency,
                "merchant": t.merchant,
                "bank_name": t.bank_name,
                "confidence_score": t.confidence_score,
                "timestamp": t.timestamp.isoformat() if t.timestamp else None,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in transactions
        ]
