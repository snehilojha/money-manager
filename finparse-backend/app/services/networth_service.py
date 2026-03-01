"""Net worth business logic service.

Handles asset CRUD, snapshot management, summary aggregation,
and bank balance merging for the net worth feature.
"""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.networth_repository import NetWorthRepository

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# DECISION: Duplicate detection uses bank_name similarity (lowercase contains)
# between the asset name and the bank account's bank_name field.
# This is intentionally conservative — only flag, never auto-merge.
_BANK_KEYWORDS = [
    "hdfc", "sbi", "icici", "axis", "kotak", "pnb", "bob", "yes bank",
    "idbi", "au small", "paytm", "phonepe", "amazon pay",
]


class NetWorthService:
    """Service layer for net worth operations."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize with database session.

        Args:
            db: Async SQLAlchemy session.
        """
        self._repo = NetWorthRepository(db)

    # ------------------------------------------------------------------
    # Asset Type operations
    # ------------------------------------------------------------------

    async def list_asset_types(self) -> list[dict[str, object]]:
        """Return all active system-defined asset types.

        Returns:
            List of asset type dicts with id, name, icon, category.
        """
        types = await self._repo.list_asset_types()
        return [
            {
                "id": t.id,
                "name": t.name,
                "icon": t.icon,
                "category": t.category.value if hasattr(t.category, "value") else t.category,
                "is_active": t.is_active,
            }
            for t in types
        ]

    # ------------------------------------------------------------------
    # Asset operations
    # ------------------------------------------------------------------

    async def list_assets(self, user_id: uuid.UUID) -> list[dict[str, object]]:
        """List all active assets with latest value and change since previous.

        Args:
            user_id: Owner user UUID.

        Returns:
            List of asset dicts with current_value, previous_value, value_change.
        """
        assets = await self._repo.list_active_assets(user_id)
        bank_balances = await self._repo.get_latest_bank_balances(user_id)

        result: list[dict[str, object]] = []
        for asset in assets:
            latest = await self._repo.get_latest_snapshot(asset.id)
            previous = await self._repo.get_second_latest_snapshot(asset.id)

            current_value = Decimal(str(latest.value)) if latest else Decimal("0")
            prev_value = Decimal(str(previous.value)) if previous else None
            change = (current_value - prev_value) if prev_value is not None else None

            asset_type = asset.asset_type
            category = (
                asset_type.category.value
                if hasattr(asset_type.category, "value")
                else asset_type.category
            )

            possible_dup = _check_possible_duplicate(
                asset.name, category, bank_balances
            )

            result.append({
                "id": asset.id,
                "name": asset.name,
                "asset_type_id": asset.asset_type_id,
                "asset_type_name": asset_type.name,
                "asset_type_icon": asset_type.icon,
                "category": category,
                "notes": asset.notes,
                "is_active": asset.is_active,
                "current_value": current_value,
                "previous_value": prev_value,
                "value_change": change,
                "last_updated": latest.recorded_at if latest else None,
                "created_at": asset.created_at,
                "possible_duplicate": possible_dup,
            })

        return result

    async def create_asset(
        self,
        user_id: uuid.UUID,
        name: str,
        asset_type_id: uuid.UUID,
        initial_value: Decimal,
        notes: str | None = None,
        recorded_at: datetime | None = None,
    ) -> dict[str, object]:
        """Create an asset and its first snapshot in a single operation.

        Args:
            user_id: Owner user UUID.
            name: Human-readable asset name.
            asset_type_id: Reference to a system asset type.
            initial_value: Starting value for the asset.
            notes: Optional free-text notes.
            recorded_at: Optional backdated timestamp; defaults to now.

        Returns:
            Created asset dict with current_value.

        Raises:
            HTTPException: 404 if asset_type_id is invalid.
        """
        asset_type = await self._repo.get_asset_type_by_id(asset_type_id)
        if asset_type is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "code": "NOT_FOUND",
                    "message": "Asset type not found",
                },
            )

        asset = await self._repo.create_asset(
            user_id=user_id,
            asset_type_id=asset_type_id,
            name=name,
            notes=notes,
        )

        snap_time = recorded_at or datetime.now(timezone.utc)
        await self._repo.create_snapshot(
            asset_id=asset.id,
            user_id=user_id,
            value=initial_value,
            recorded_at=snap_time,
        )

        category = (
            asset_type.category.value
            if hasattr(asset_type.category, "value")
            else asset_type.category
        )

        return {
            "id": asset.id,
            "name": asset.name,
            "asset_type_id": asset.asset_type_id,
            "asset_type_name": asset_type.name,
            "asset_type_icon": asset_type.icon,
            "category": category,
            "notes": asset.notes,
            "is_active": asset.is_active,
            "current_value": initial_value,
            "created_at": asset.created_at,
        }

    async def update_asset(
        self,
        asset_id: uuid.UUID,
        user_id: uuid.UUID,
        **kwargs: object,
    ) -> dict[str, object]:
        """Update mutable metadata on an asset.

        Args:
            asset_id: Asset primary key.
            user_id: Owner user UUID.
            **kwargs: Fields to update (name, notes, is_active).

        Returns:
            Updated asset dict.

        Raises:
            HTTPException: 404 if not found.
        """
        asset = await self._repo.update_asset_fields(asset_id, user_id, **kwargs)
        if asset is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Asset not found"},
            )
        return {"id": asset.id, "updated": True}

    async def delete_asset(
        self, asset_id: uuid.UUID, user_id: uuid.UUID
    ) -> dict[str, object]:
        """Soft-delete an asset (is_active=False). Snapshots are preserved.

        Args:
            asset_id: Asset primary key.
            user_id: Owner user UUID.

        Returns:
            Confirmation dict.

        Raises:
            HTTPException: 404 if not found.
        """
        deleted = await self._repo.soft_delete_asset(asset_id, user_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Asset not found"},
            )
        return {"id": asset_id, "deleted": True}

    # ------------------------------------------------------------------
    # Snapshot operations
    # ------------------------------------------------------------------

    async def get_asset_history(
        self,
        asset_id: uuid.UUID,
        user_id: uuid.UUID,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[dict[str, object]]:
        """Retrieve snapshot history for a single asset.

        Args:
            asset_id: Asset primary key.
            user_id: Owner user UUID.
            date_from: Optional start filter.
            date_to: Optional end filter.

        Returns:
            List of snapshot dicts ordered newest first.

        Raises:
            HTTPException: 404 if asset does not exist / belong to user.
        """
        asset = await self._repo.get_asset_by_id(asset_id, user_id)
        if asset is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Asset not found"},
            )

        snapshots = await self._repo.get_asset_history(
            asset_id, user_id, date_from, date_to
        )
        return [
            {
                "id": s.id,
                "asset_id": s.asset_id,
                "value": Decimal(str(s.value)),
                "note": s.note,
                "recorded_at": s.recorded_at,
                "created_at": s.created_at,
            }
            for s in snapshots
        ]

    async def add_snapshot(
        self,
        asset_id: uuid.UUID,
        user_id: uuid.UUID,
        value: Decimal,
        note: str | None = None,
        recorded_at: datetime | None = None,
    ) -> dict[str, object]:
        """Add a new value snapshot to an existing asset.

        Args:
            asset_id: Asset primary key.
            user_id: Owner user UUID.
            value: New value reading.
            note: Optional annotation.
            recorded_at: Optional backdated timestamp; defaults to now.

        Returns:
            Created snapshot dict.

        Raises:
            HTTPException: 404 if asset not found.
        """
        asset = await self._repo.get_asset_by_id(asset_id, user_id)
        if asset is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Asset not found"},
            )

        snap_time = recorded_at or datetime.now(timezone.utc)
        snapshot = await self._repo.create_snapshot(
            asset_id=asset_id,
            user_id=user_id,
            value=value,
            note=note,
            recorded_at=snap_time,
        )

        return {
            "id": snapshot.id,
            "asset_id": snapshot.asset_id,
            "value": Decimal(str(snapshot.value)),
            "note": snapshot.note,
            "recorded_at": snapshot.recorded_at,
            "created_at": snapshot.created_at,
        }

    async def delete_snapshot(
        self, snapshot_id: uuid.UUID, user_id: uuid.UUID
    ) -> dict[str, object]:
        """Hard-delete a single snapshot.

        Refuses if it is the only snapshot for the asset — that would
        leave the asset with no value history.

        Args:
            snapshot_id: AssetSnapshot primary key.
            user_id: Owner user UUID.

        Returns:
            Confirmation dict.

        Raises:
            HTTPException: 404 if not found.
            HTTPException: 409 if it is the sole snapshot.
        """
        snapshot = await self._repo.get_snapshot_by_id(snapshot_id, user_id)
        if snapshot is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Snapshot not found"},
            )

        count = await self._repo.count_snapshots_for_asset(snapshot.asset_id)
        if count <= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "LAST_SNAPSHOT",
                    "message": (
                        "Cannot delete the only snapshot for this asset. "
                        "Delete the asset itself instead."
                    ),
                },
            )

        await self._repo.delete_snapshot(snapshot_id)
        return {"id": snapshot_id, "deleted": True}

    # ------------------------------------------------------------------
    # Net Worth Summary
    # ------------------------------------------------------------------

    async def get_net_worth_summary(
        self, user_id: uuid.UUID
    ) -> dict[str, object]:
        """Compute total net worth with category breakdown.

        Algorithm:
        1. Fetch all active assets → latest snapshot per asset.
        2. Fetch latest balance_after per tracked bank account (from transactions).
        3. Merge bank balances into "cash" category as read-only line items.
        4. Sum everything → total_net_worth.
        5. Group by asset_type.category → by_category breakdown.
        6. Flag manual "cash" assets that may duplicate a tracked bank account.

        Args:
            user_id: Owner user UUID.

        Returns:
            NetWorthSummary dict matching NetWorthSummaryOut schema.
        """
        assets = await self._repo.list_active_assets(user_id)
        bank_balances = await self._repo.get_latest_bank_balances(user_id)

        # Accumulate per-category totals and asset items
        category_map: dict[str, dict[str, object]] = {}
        total = Decimal("0")
        last_updated: datetime | None = None

        for asset in assets:
            latest = await self._repo.get_latest_snapshot(asset.id)
            value = Decimal(str(latest.value)) if latest else Decimal("0")
            total += value

            asset_type = asset.asset_type
            category = (
                asset_type.category.value
                if hasattr(asset_type.category, "value")
                else asset_type.category
            )

            if latest and (
                last_updated is None or latest.recorded_at > last_updated
            ):
                last_updated = latest.recorded_at

            possible_dup = _check_possible_duplicate(
                asset.name, category, bank_balances
            )

            if category not in category_map:
                category_map[category] = {"total": Decimal("0"), "assets": []}

            category_map[category]["total"] = (  # type: ignore[operator]
                category_map[category]["total"] + value  # type: ignore[operator]
            )
            category_map[category]["assets"].append(  # type: ignore[union-attr]
                {
                    "id": asset.id,
                    "name": asset.name,
                    "value": value,
                    "last_updated": latest.recorded_at if latest else None,
                    "possible_duplicate": possible_dup,
                }
            )

        # Merge bank accounts into cash category
        bank_total = Decimal("0")
        for bal in bank_balances:
            bal_value = Decimal(str(bal["latest_balance"])) if bal["latest_balance"] else Decimal("0")
            bank_total += bal_value
            total += bal_value

            if "cash" not in category_map:
                category_map["cash"] = {"total": Decimal("0"), "assets": []}

            category_map["cash"]["total"] = (  # type: ignore[operator]
                category_map["cash"]["total"] + bal_value  # type: ignore[operator]
            )
            category_map["cash"]["assets"].append(  # type: ignore[union-attr]
                {
                    "id": bal["account_id"],
                    "name": f"{bal['bank_name']} ··{bal['masked_number']}",
                    "value": bal_value,
                    "last_updated": None,
                    "possible_duplicate": False,
                    "is_bank_account": True,  # read-only marker
                }
            )

        # Build ordered breakdown list
        by_category = []
        for cat, data in sorted(category_map.items()):
            cat_total = data["total"]  # type: ignore[index]
            percent = float(cat_total / total * 100) if total > 0 else 0.0
            by_category.append({
                "category": cat,
                "total": cat_total,
                "percent": round(percent, 2),
                "assets": data["assets"],  # type: ignore[index]
            })

        return {
            "total_net_worth": total,
            "by_category": by_category,
            "bank_accounts_total": bank_total,
            "last_updated": last_updated,
        }

    # ------------------------------------------------------------------
    # Net Worth History
    # ------------------------------------------------------------------

    async def get_net_worth_history(
        self,
        user_id: uuid.UUID,
        period: str = "30d",
        group_by: str = "day",
    ) -> list[dict[str, object]]:
        """Compute net worth time series for charting.

        For each time bucket, computes the total net worth by taking the
        most recent snapshot up to that bucket's end date for every asset.

        Args:
            user_id: Owner user UUID.
            period: One of "30d", "90d", "1y", "all".
            group_by: One of "day", "week", "month".

        Returns:
            List of NetWorthHistoryPoint dicts ordered chronologically.
        """
        now = datetime.now(timezone.utc)
        date_from = _period_to_start_date(period, now)

        # Fetch all snapshots in the range for this user
        snapshots = await self._repo.get_all_snapshots_in_range(
            user_id, date_from, now
        )

        # Also load all active assets to handle ones with no recent snapshot
        assets = await self._repo.list_active_assets(user_id)

        # Build time buckets
        buckets = _build_time_buckets(date_from, now, group_by)
        result: list[dict[str, object]] = []

        for bucket_end in buckets:
            breakdown: dict[str, Decimal] = {
                "cash": Decimal("0"),
                "investment": Decimal("0"),
                "retirement": Decimal("0"),
                "physical": Decimal("0"),
                "other": Decimal("0"),
            }
            total_bucket = Decimal("0")

            # For each asset, find the latest snapshot on or before bucket_end
            for asset in assets:
                asset_type = asset.asset_type
                category = (
                    asset_type.category.value
                    if hasattr(asset_type.category, "value")
                    else asset_type.category
                )

                # Filter snapshots for this asset up to bucket_end
                asset_snaps = [
                    s for s in snapshots
                    if s.asset_id == asset.id and s.recorded_at <= bucket_end
                ]
                if not asset_snaps:
                    # Try the all-time latest before range start
                    pre_range = await self._repo.get_latest_snapshot(asset.id)
                    if pre_range and pre_range.recorded_at <= bucket_end:
                        asset_snaps = [pre_range]

                if asset_snaps:
                    latest_snap = max(asset_snaps, key=lambda s: s.recorded_at)
                    value = Decimal(str(latest_snap.value))
                    if category in breakdown:
                        breakdown[category] += value
                    else:
                        breakdown["other"] += value
                    total_bucket += value

            label = _format_bucket_label(bucket_end, group_by)
            result.append({
                "date": label,
                "total_net_worth": total_bucket,
                "breakdown": {
                    "cash": breakdown["cash"],
                    "investment": breakdown["investment"],
                    "retirement": breakdown["retirement"],
                    "physical": breakdown["physical"],
                    "other": breakdown["other"],
                },
            })

        return result


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _check_possible_duplicate(
    asset_name: str,
    category: str,
    bank_balances: list[dict[str, object]],
) -> bool:
    """Heuristic: flag a manual cash asset if its name contains a bank name
    that also appears in the user's auto-tracked bank accounts.

    DECISION: We match on lowercase bank keyword presence in asset name and
    require the category to be "cash". This is conservative — we never auto-
    merge, just surface the flag to the user.

    Args:
        asset_name: User-assigned asset name.
        category: Asset category string.
        bank_balances: Bank balance records from the repository.

    Returns:
        True if a potential duplicate is detected.
    """
    if category != "cash":
        return False

    name_lower = asset_name.lower()
    for bal in bank_balances:
        bank_name = str(bal.get("bank_name", "")).lower()
        # Check if any known bank keyword is in both asset name and bank_name
        for keyword in _BANK_KEYWORDS:
            if keyword in name_lower and keyword in bank_name:
                return True
    return False


def _period_to_start_date(period: str, now: datetime) -> datetime:
    """Convert a period string to a start datetime.

    Args:
        period: One of "30d", "90d", "1y", "all".
        now: Current UTC datetime.

    Returns:
        Start datetime for the period.
    """
    if period == "30d":
        return now - timedelta(days=30)
    if period == "90d":
        return now - timedelta(days=90)
    if period == "1y":
        return now - timedelta(days=365)
    # "all" — go back 10 years as a practical ceiling
    return now - timedelta(days=3650)


def _build_time_buckets(
    date_from: datetime, date_to: datetime, group_by: str
) -> list[datetime]:
    """Build a list of bucket end-datetimes between date_from and date_to.

    Args:
        date_from: Range start.
        date_to: Range end.
        group_by: "day", "week", or "month".

    Returns:
        List of datetimes representing bucket end points.
    """
    buckets: list[datetime] = []
    current = date_from

    if group_by == "day":
        step = timedelta(days=1)
    elif group_by == "week":
        step = timedelta(weeks=1)
    else:
        # month — approximate with 30 days
        step = timedelta(days=30)

    while current <= date_to:
        buckets.append(current)
        current += step

    if not buckets or buckets[-1] < date_to:
        buckets.append(date_to)

    return buckets


def _format_bucket_label(dt: datetime, group_by: str) -> str:
    """Format a datetime into a human-readable bucket label.

    Args:
        dt: Bucket end datetime.
        group_by: "day", "week", or "month".

    Returns:
        ISO-format date string.
    """
    if group_by == "month":
        return dt.strftime("%Y-%m")
    return dt.strftime("%Y-%m-%d")
