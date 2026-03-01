"""Data access layer for net worth models.

Handles CRUD for assets, snapshots, asset types, and bank account
balance queries used in the net worth summary.
"""

import uuid
from datetime import datetime

from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.account import Account
from app.models.asset import Asset
from app.models.asset_snapshot import AssetSnapshot
from app.models.asset_type import AssetType
from app.models.transaction import Transaction


class NetWorthRepository:
    """Repository for net worth asset and snapshot operations."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize with a database session.

        Args:
            db: Async SQLAlchemy session.
        """
        self._db = db

    # ------------------------------------------------------------------
    # Asset Type queries
    # ------------------------------------------------------------------

    async def list_asset_types(self) -> list[AssetType]:
        """Return all active system asset types.

        Returns:
            Ordered list of AssetType rows.
        """
        result = await self._db.execute(
            select(AssetType)
            .where(AssetType.is_active.is_(True))
            .order_by(AssetType.category, AssetType.name)
        )
        return list(result.scalars().all())

    async def get_asset_type_by_id(
        self, asset_type_id: uuid.UUID
    ) -> AssetType | None:
        """Fetch a single asset type by primary key.

        Args:
            asset_type_id: AssetType primary key.

        Returns:
            AssetType or None.
        """
        result = await self._db.execute(
            select(AssetType).where(AssetType.id == asset_type_id)
        )
        return result.scalar_one_or_none()

    # ------------------------------------------------------------------
    # Asset queries
    # ------------------------------------------------------------------

    async def create_asset(self, **kwargs: object) -> Asset:
        """Create a new asset record.

        Args:
            **kwargs: Asset field values.

        Returns:
            Created Asset instance (with asset_type loaded).
        """
        asset = Asset(**kwargs)
        self._db.add(asset)
        await self._db.flush()
        # Reload with asset_type relationship populated
        await self._db.refresh(asset, ["asset_type"])
        return asset

    async def get_asset_by_id(
        self, asset_id: uuid.UUID, user_id: uuid.UUID
    ) -> Asset | None:
        """Fetch a single active asset by ID, scoped to user.

        Args:
            asset_id: Asset primary key.
            user_id: Owner user UUID.

        Returns:
            Asset or None.
        """
        result = await self._db.execute(
            select(Asset)
            .options(selectinload(Asset.asset_type))
            .where(
                Asset.id == asset_id,
                Asset.user_id == user_id,
                Asset.is_active.is_(True),
            )
        )
        return result.scalar_one_or_none()

    async def list_active_assets(self, user_id: uuid.UUID) -> list[Asset]:
        """List all active assets for a user, with asset_type eagerly loaded.

        Args:
            user_id: Owner user UUID.

        Returns:
            List of active Asset instances.
        """
        result = await self._db.execute(
            select(Asset)
            .options(selectinload(Asset.asset_type))
            .where(
                Asset.user_id == user_id,
                Asset.is_active.is_(True),
            )
            .order_by(Asset.created_at.asc())
        )
        return list(result.scalars().all())

    async def update_asset_fields(
        self, asset_id: uuid.UUID, user_id: uuid.UUID, **kwargs: object
    ) -> Asset | None:
        """Update mutable fields on an asset.

        Args:
            asset_id: Asset primary key.
            user_id: Owner user UUID.
            **kwargs: Fields to update.

        Returns:
            Updated Asset or None if not found.
        """
        asset = await self.get_asset_by_id(asset_id, user_id)
        if asset is None:
            return None
        for key, value in kwargs.items():
            if hasattr(asset, key):
                setattr(asset, key, value)
        await self._db.flush()
        return asset

    async def soft_delete_asset(
        self, asset_id: uuid.UUID, user_id: uuid.UUID
    ) -> bool:
        """Soft-delete an asset by setting is_active=False.

        Args:
            asset_id: Asset primary key.
            user_id: Owner user UUID.

        Returns:
            True if found and deactivated, False otherwise.
        """
        asset = await self.get_asset_by_id(asset_id, user_id)
        if asset is None:
            return False
        asset.is_active = False  # type: ignore[assignment]
        await self._db.flush()
        return True

    # ------------------------------------------------------------------
    # Snapshot queries
    # ------------------------------------------------------------------

    async def create_snapshot(self, **kwargs: object) -> AssetSnapshot:
        """Insert a new snapshot row (append-only).

        Args:
            **kwargs: AssetSnapshot field values.

        Returns:
            Created AssetSnapshot instance.
        """
        snapshot = AssetSnapshot(**kwargs)
        self._db.add(snapshot)
        await self._db.flush()
        return snapshot

    async def get_snapshot_by_id(
        self, snapshot_id: uuid.UUID, user_id: uuid.UUID
    ) -> AssetSnapshot | None:
        """Fetch a single snapshot scoped to user.

        Args:
            snapshot_id: AssetSnapshot primary key.
            user_id: Owner user UUID.

        Returns:
            AssetSnapshot or None.
        """
        result = await self._db.execute(
            select(AssetSnapshot).where(
                AssetSnapshot.id == snapshot_id,
                AssetSnapshot.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_asset_history(
        self,
        asset_id: uuid.UUID,
        user_id: uuid.UUID,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[AssetSnapshot]:
        """Retrieve all snapshots for an asset, newest first.

        Args:
            asset_id: Asset primary key.
            user_id: Owner user UUID.
            date_from: Optional start filter on recorded_at.
            date_to: Optional end filter on recorded_at.

        Returns:
            List of snapshots ordered by recorded_at descending.
        """
        query = select(AssetSnapshot).where(
            AssetSnapshot.asset_id == asset_id,
            AssetSnapshot.user_id == user_id,
        )
        if date_from:
            query = query.where(AssetSnapshot.recorded_at >= date_from)
        if date_to:
            query = query.where(AssetSnapshot.recorded_at <= date_to)
        query = query.order_by(desc(AssetSnapshot.recorded_at))
        result = await self._db.execute(query)
        return list(result.scalars().all())

    async def get_latest_snapshot(
        self, asset_id: uuid.UUID
    ) -> AssetSnapshot | None:
        """Return the most recent snapshot for an asset.

        Args:
            asset_id: Asset primary key.

        Returns:
            Latest AssetSnapshot or None if none exist.
        """
        result = await self._db.execute(
            select(AssetSnapshot)
            .where(AssetSnapshot.asset_id == asset_id)
            .order_by(desc(AssetSnapshot.recorded_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_second_latest_snapshot(
        self, asset_id: uuid.UUID
    ) -> AssetSnapshot | None:
        """Return the second-most recent snapshot (for computing change).

        Args:
            asset_id: Asset primary key.

        Returns:
            Second-latest AssetSnapshot or None.
        """
        result = await self._db.execute(
            select(AssetSnapshot)
            .where(AssetSnapshot.asset_id == asset_id)
            .order_by(desc(AssetSnapshot.recorded_at))
            .offset(1)
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def count_snapshots_for_asset(self, asset_id: uuid.UUID) -> int:
        """Count total snapshots for an asset.

        Args:
            asset_id: Asset primary key.

        Returns:
            Number of snapshot rows.
        """
        result = await self._db.execute(
            select(func.count()).select_from(AssetSnapshot).where(
                AssetSnapshot.asset_id == asset_id
            )
        )
        return result.scalar() or 0

    async def delete_snapshot(self, snapshot_id: uuid.UUID) -> bool:
        """Hard-delete a single snapshot row.

        Should only be called after verifying it is NOT the sole snapshot
        for its asset (enforced at service layer).

        Args:
            snapshot_id: AssetSnapshot primary key.

        Returns:
            True if deleted, False if not found.
        """
        snapshot = await self._db.execute(
            select(AssetSnapshot).where(AssetSnapshot.id == snapshot_id)
        )
        row = snapshot.scalar_one_or_none()
        if row is None:
            return False
        await self._db.delete(row)
        await self._db.flush()
        return True

    # ------------------------------------------------------------------
    # Bank account balance queries (for net worth summary merge)
    # ------------------------------------------------------------------

    async def get_latest_bank_balances(
        self, user_id: uuid.UUID
    ) -> list[dict[str, object]]:
        """Return the latest known balance for each tracked bank account.

        Pulls the most recent balance_after from the transactions table
        for each account the user has. These are auto-populated by the
        SMS parser and should not be double-counted with manual assets.

        Args:
            user_id: Owner user UUID.

        Returns:
            List of dicts with account_id, bank_name, masked_number,
            account_type, and latest_balance.
        """
        # Subquery: max transaction timestamp per account
        latest_ts_subq = (
            select(
                Transaction.account_id,
                func.max(Transaction.timestamp).label("max_ts"),
            )
            .where(
                Transaction.user_id == user_id,
                Transaction.is_deleted.is_(False),
                Transaction.account_id.is_not(None),
                Transaction.balance_after.is_not(None),
            )
            .group_by(Transaction.account_id)
            .subquery()
        )

        # Join back to get the balance_after at that timestamp
        result = await self._db.execute(
            select(
                Account.id,
                Account.bank_name,
                Account.masked_number,
                Account.account_type,
                Transaction.balance_after,
            )
            .join(
                latest_ts_subq,
                and_(
                    Transaction.account_id == latest_ts_subq.c.account_id,
                    Transaction.timestamp == latest_ts_subq.c.max_ts,
                ),
            )
            .join(Account, Account.id == Transaction.account_id)
            .where(
                Account.user_id == user_id,
                Account.is_active.is_(True),
            )
            .order_by(Account.bank_name)
        )

        rows = result.all()
        return [
            {
                "account_id": row[0],
                "bank_name": row[1],
                "masked_number": row[2],
                "account_type": row[3].value if hasattr(row[3], "value") else row[3],
                "latest_balance": row[4],
            }
            for row in rows
        ]

    async def get_all_snapshots_in_range(
        self,
        user_id: uuid.UUID,
        date_from: datetime,
        date_to: datetime,
    ) -> list[AssetSnapshot]:
        """Fetch all snapshots for a user within a date range.

        Used for computing the net worth history time series.

        Args:
            user_id: Owner user UUID.
            date_from: Range start (inclusive).
            date_to: Range end (inclusive).

        Returns:
            All snapshots in the range ordered by recorded_at.
        """
        result = await self._db.execute(
            select(AssetSnapshot)
            .options(
                selectinload(AssetSnapshot.asset).selectinload(Asset.asset_type)
            )
            .where(
                AssetSnapshot.user_id == user_id,
                AssetSnapshot.recorded_at.between(date_from, date_to),
            )
            .order_by(AssetSnapshot.recorded_at.asc())
        )
        return list(result.scalars().all())
