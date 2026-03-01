"""Data access layer for Budget model."""

import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.budget import Budget


class BudgetRepository:
    """Repository for budget CRUD operations."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize with a database session.

        Args:
            db: Async SQLAlchemy session.
        """
        self._db = db

    async def create(self, **kwargs: object) -> Budget:
        """Create a new budget record.

        Args:
            **kwargs: Budget field values.

        Returns:
            Created Budget instance.
        """
        budget = Budget(**kwargs)
        self._db.add(budget)
        await self._db.flush()
        return budget

    async def get_by_id(
        self, budget_id: uuid.UUID, user_id: uuid.UUID
    ) -> Budget | None:
        """Fetch a budget by ID, scoped to user.

        Args:
            budget_id: Budget primary key.
            user_id: Owner user UUID.

        Returns:
            Budget or None.
        """
        result = await self._db.execute(
            select(Budget).where(
                Budget.id == budget_id,
                Budget.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_user(self, user_id: uuid.UUID) -> list[Budget]:
        """Get all budgets for a user.

        Args:
            user_id: Owner user UUID.

        Returns:
            List of budgets.
        """
        result = await self._db.execute(
            select(Budget)
            .where(Budget.user_id == user_id)
            .order_by(Budget.created_at.desc())
        )
        return list(result.scalars().all())

    async def update_fields(
        self, budget_id: uuid.UUID, user_id: uuid.UUID, **kwargs: object
    ) -> Budget | None:
        """Update specific fields on a budget.

        Args:
            budget_id: Budget primary key.
            user_id: Owner user UUID.
            **kwargs: Fields to update.

        Returns:
            Updated Budget or None if not found.
        """
        budget = await self.get_by_id(budget_id, user_id)
        if budget is None:
            return None
        for key, value in kwargs.items():
            if value is not None and hasattr(budget, key):
                setattr(budget, key, value)
        await self._db.flush()
        return budget

    async def delete(self, budget_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Delete a budget (hard delete).

        Args:
            budget_id: Budget primary key.
            user_id: Owner user UUID.

        Returns:
            True if deleted, False if not found.
        """
        budget = await self.get_by_id(budget_id, user_id)
        if budget is None:
            return False
        await self._db.delete(budget)
        await self._db.flush()
        return True
