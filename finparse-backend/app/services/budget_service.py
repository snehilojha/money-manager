"""Budget business logic service.

Handles CRUD, spending evaluation, and alert threshold logic.
"""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.budget import BudgetPeriod
from app.repositories.budget_repository import BudgetRepository
from app.repositories.transaction_repository import TransactionRepository


class BudgetService:
    """Service layer for budget operations."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize with database session.

        Args:
            db: Async SQLAlchemy session.
        """
        self._budget_repo = BudgetRepository(db)
        self._txn_repo = TransactionRepository(db)

    async def list_budgets(self, user_id: uuid.UUID) -> list[dict[str, object]]:
        """List all budgets with current spend and percent used.

        Args:
            user_id: Owner user UUID.

        Returns:
            List of budget dicts with spending info.
        """
        budgets = await self._budget_repo.list_for_user(user_id)
        result: list[dict[str, object]] = []

        for b in budgets:
            spent = await self._calculate_spent(user_id, b.category_id, b.period.value)
            percent = float(spent / b.amount * 100) if b.amount > 0 else 0.0

            result.append({
                "id": b.id,
                "category_id": b.category_id,
                "amount": str(b.amount),
                "period": b.period.value,
                "alert_at_percent": b.alert_at_percent,
                "is_active": b.is_active,
                "current_spend": str(spent),
                "percent_used": round(percent, 1),
                "created_at": b.created_at.isoformat() if b.created_at else None,
                "updated_at": b.updated_at.isoformat() if b.updated_at else None,
            })

        return result

    async def create_budget(
        self,
        user_id: uuid.UUID,
        category_id: uuid.UUID,
        amount: Decimal,
        period: str,
        alert_at_percent: int = 80,
    ) -> dict[str, object]:
        """Create a new budget.

        Args:
            user_id: Owner user UUID.
            category_id: Category to budget for.
            amount: Budget amount limit.
            period: "weekly" or "monthly".
            alert_at_percent: Alert threshold percentage.

        Returns:
            Created budget dict.
        """
        budget = await self._budget_repo.create(
            user_id=user_id,
            category_id=category_id,
            amount=amount,
            period=period,
            alert_at_percent=alert_at_percent,
        )
        return {
            "id": budget.id,
            "category_id": budget.category_id,
            "amount": str(budget.amount),
            "period": budget.period.value if hasattr(budget.period, "value") else budget.period,
            "alert_at_percent": budget.alert_at_percent,
            "is_active": budget.is_active,
        }

    async def update_budget(
        self, budget_id: uuid.UUID, user_id: uuid.UUID, **kwargs: object
    ) -> dict[str, object]:
        """Update a budget.

        Args:
            budget_id: Budget primary key.
            user_id: Owner user UUID.
            **kwargs: Fields to update.

        Returns:
            Updated budget dict.

        Raises:
            HTTPException: 404 if not found.
        """
        budget = await self._budget_repo.update_fields(budget_id, user_id, **kwargs)
        if budget is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Budget not found"},
            )
        return {"id": budget.id, "updated": True}

    async def delete_budget(
        self, budget_id: uuid.UUID, user_id: uuid.UUID
    ) -> dict[str, object]:
        """Delete a budget.

        Args:
            budget_id: Budget primary key.
            user_id: Owner user UUID.

        Returns:
            Confirmation dict.

        Raises:
            HTTPException: 404 if not found.
        """
        deleted = await self._budget_repo.delete(budget_id, user_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Budget not found"},
            )
        return {"id": budget_id, "deleted": True}

    async def get_budget_status(
        self, budget_id: uuid.UUID, user_id: uuid.UUID
    ) -> dict[str, object]:
        """Get detailed budget status with transaction breakdown.

        Args:
            budget_id: Budget primary key.
            user_id: Owner user UUID.

        Returns:
            Budget status with spending details.

        Raises:
            HTTPException: 404 if not found.
        """
        budget = await self._budget_repo.get_by_id(budget_id, user_id)
        if budget is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Budget not found"},
            )

        period_val = budget.period.value if hasattr(budget.period, "value") else budget.period
        date_from, date_to = self._get_period_range(period_val)
        transactions = await self._txn_repo.get_user_transactions_for_period(
            user_id=user_id,
            date_from=date_from,
            date_to=date_to,
            category_id=budget.category_id,
        )

        # Sum only debit transactions
        spent = sum(
            t.amount for t in transactions
            if (t.type.value if hasattr(t.type, "value") else t.type) == "debit"
        )
        remaining = max(budget.amount - spent, Decimal("0"))
        percent = float(spent / budget.amount * 100) if budget.amount > 0 else 0.0

        return {
            "budget": {
                "id": budget.id,
                "category_id": budget.category_id,
                "amount": str(budget.amount),
                "period": period_val,
                "alert_at_percent": budget.alert_at_percent,
                "is_active": budget.is_active,
            },
            "spent": str(spent),
            "remaining": str(remaining),
            "percent": round(percent, 1),
            "transactions": [
                {
                    "id": t.id,
                    "amount": str(t.amount),
                    "merchant": t.merchant,
                    "timestamp": t.timestamp.isoformat() if t.timestamp else None,
                }
                for t in transactions[:20]
            ],
        }

    async def _calculate_spent(
        self,
        user_id: uuid.UUID,
        category_id: uuid.UUID,
        period: str,
    ) -> Decimal:
        """Calculate total debit spending for a category in the current period.

        Args:
            user_id: Owner user UUID.
            category_id: Category to sum.
            period: "weekly" or "monthly".

        Returns:
            Total debit amount in the period.
        """
        date_from, date_to = self._get_period_range(period)
        transactions = await self._txn_repo.get_user_transactions_for_period(
            user_id=user_id,
            date_from=date_from,
            date_to=date_to,
            category_id=category_id,
        )
        return sum(
            t.amount for t in transactions
            if (t.type.value if hasattr(t.type, "value") else t.type) == "debit"
        )

    @staticmethod
    def _get_period_range(period: str) -> tuple[datetime, datetime]:
        """Get the start and end datetime for the current period.

        Args:
            period: "weekly" or "monthly".

        Returns:
            Tuple of (start_date, end_date).
        """
        now = datetime.now(timezone.utc)
        if period == "weekly":
            # Start of current week (Monday)
            start = now - timedelta(days=now.weekday())
            start = start.replace(hour=0, minute=0, second=0, microsecond=0)
        else:
            # Start of current month
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, now
