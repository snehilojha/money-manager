"""Data access layer for Transaction and SmsRaw models."""

import uuid
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import Select, and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sms_raw import SmsRaw
from app.models.transaction import Transaction, TransactionType


class TransactionRepository:
    """Repository for transaction CRUD and query operations."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize with a database session.

        Args:
            db: Async SQLAlchemy session.
        """
        self._db = db

    async def create(self, **kwargs: object) -> Transaction:
        """Create a new transaction record.

        Args:
            **kwargs: Transaction field values.

        Returns:
            Created Transaction instance.
        """
        txn = Transaction(**kwargs)
        self._db.add(txn)
        await self._db.flush()
        return txn

    async def get_by_id(
        self, txn_id: uuid.UUID, user_id: uuid.UUID
    ) -> Transaction | None:
        """Fetch a single transaction by ID, scoped to user.

        Args:
            txn_id: Transaction primary key.
            user_id: Owner user UUID.

        Returns:
            Transaction or None.
        """
        result = await self._db.execute(
            select(Transaction).where(
                Transaction.id == txn_id,
                Transaction.user_id == user_id,
                Transaction.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def list_filtered(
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
    ) -> tuple[list[Transaction], int]:
        """List transactions with filters and pagination.

        Args:
            user_id: Owner user UUID.
            page: Page number (1-indexed).
            per_page: Items per page.
            txn_type: Filter by transaction type.
            category_id: Filter by category.
            date_from: Start date filter.
            date_to: End date filter.
            search: Search merchant name.
            account_id: Filter by account.
            needs_review: Filter by review status.

        Returns:
            Tuple of (transaction list, total count).
        """
        query: Select[tuple[Transaction]] = select(Transaction).where(
            Transaction.user_id == user_id,
            Transaction.is_deleted.is_(False),
        )

        if txn_type:
            query = query.where(Transaction.type == txn_type)
        if category_id:
            query = query.where(Transaction.category_id == category_id)
        if date_from:
            query = query.where(Transaction.timestamp >= date_from)
        if date_to:
            query = query.where(Transaction.timestamp <= date_to)
        if search:
            query = query.where(
                or_(
                    Transaction.merchant.ilike(f"%{search}%"),
                    Transaction.merchant_normalized.ilike(f"%{search}%"),
                )
            )
        if account_id:
            query = query.where(Transaction.account_id == account_id)
        if needs_review is not None:
            query = query.where(Transaction.needs_review == needs_review)

        # Count
        count_result = await self._db.execute(
            select(func.count()).select_from(query.subquery())
        )
        total = count_result.scalar() or 0

        # Paginate
        offset = (page - 1) * per_page
        query = query.order_by(Transaction.timestamp.desc())
        query = query.offset(offset).limit(per_page)

        result = await self._db.execute(query)
        transactions = list(result.scalars().all())

        return transactions, total

    async def soft_delete(
        self, txn_id: uuid.UUID, user_id: uuid.UUID
    ) -> bool:
        """Soft-delete a transaction.

        Args:
            txn_id: Transaction primary key.
            user_id: Owner user UUID.

        Returns:
            True if a row was updated, False if not found.
        """
        result = await self._db.execute(
            update(Transaction)
            .where(
                Transaction.id == txn_id,
                Transaction.user_id == user_id,
                Transaction.is_deleted.is_(False),
            )
            .values(is_deleted=True)
        )
        return result.rowcount > 0  # type: ignore[union-attr]

    async def update_fields(
        self, txn_id: uuid.UUID, user_id: uuid.UUID, **kwargs: object
    ) -> Transaction | None:
        """Update specific fields on a transaction.

        Args:
            txn_id: Transaction primary key.
            user_id: Owner user UUID.
            **kwargs: Fields to update.

        Returns:
            Updated Transaction or None if not found.
        """
        txn = await self.get_by_id(txn_id, user_id)
        if txn is None:
            return None
        for key, value in kwargs.items():
            if value is not None and hasattr(txn, key):
                setattr(txn, key, value)
        await self._db.flush()
        return txn

    async def check_duplicate(
        self,
        user_id: uuid.UUID,
        amount: Decimal,
        account_number: str | None,
        timestamp: datetime,
    ) -> bool:
        """Check if a duplicate transaction exists.

        A duplicate is: same user + same amount + same account +
        timestamp within 60 seconds.

        Args:
            user_id: Owner user UUID.
            amount: Transaction amount.
            account_number: Masked account number.
            timestamp: Transaction timestamp.

        Returns:
            True if a duplicate exists.
        """
        window_start = timestamp - timedelta(seconds=60)
        window_end = timestamp + timedelta(seconds=60)

        query = select(func.count()).select_from(Transaction).where(
            Transaction.user_id == user_id,
            Transaction.amount == amount,
            Transaction.timestamp.between(window_start, window_end),
            Transaction.is_deleted.is_(False),
        )

        result = await self._db.execute(query)
        count = result.scalar() or 0
        return count > 0

    async def store_raw_sms(self, **kwargs: object) -> SmsRaw:
        """Store a raw SMS record.

        Args:
            **kwargs: SmsRaw field values.

        Returns:
            Created SmsRaw instance.
        """
        sms = SmsRaw(**kwargs)
        self._db.add(sms)
        await self._db.flush()
        return sms

    async def get_review_queue(
        self, user_id: uuid.UUID
    ) -> list[Transaction]:
        """Get transactions needing review for a user.

        Args:
            user_id: Owner user UUID.

        Returns:
            List of unverified transactions needing review.
        """
        result = await self._db.execute(
            select(Transaction)
            .where(
                Transaction.user_id == user_id,
                Transaction.needs_review.is_(True),
                Transaction.user_verified.is_(False),
                Transaction.is_deleted.is_(False),
            )
            .order_by(Transaction.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_user_transactions_for_period(
        self,
        user_id: uuid.UUID,
        date_from: datetime,
        date_to: datetime,
        category_id: uuid.UUID | None = None,
    ) -> list[Transaction]:
        """Get transactions for analytics aggregation.

        Args:
            user_id: Owner user UUID.
            date_from: Period start.
            date_to: Period end.
            category_id: Optional category filter.

        Returns:
            List of transactions in the period.
        """
        query = select(Transaction).where(
            Transaction.user_id == user_id,
            Transaction.is_deleted.is_(False),
            Transaction.timestamp.between(date_from, date_to),
        )
        if category_id:
            query = query.where(Transaction.category_id == category_id)

        result = await self._db.execute(query)
        return list(result.scalars().all())
