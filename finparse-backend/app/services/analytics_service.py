"""Analytics business logic service.

Provides summary, heatmap, trends, merchant ranking, and recurring payment detection.
"""

import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.transaction_repository import TransactionRepository

# DECISION: Using offset-based pagination for MVP.
# Cursor-based can be added when performance requires it.

# Period string → days mapping
_PERIOD_DAYS: dict[str, int] = {
    "7d": 7,
    "30d": 30,
    "90d": 90,
    "12m": 365,
}


class AnalyticsService:
    """Service layer for analytics aggregation."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize with database session.

        Args:
            db: Async SQLAlchemy session.
        """
        self._repo = TransactionRepository(db)

    async def get_summary(
        self, user_id: uuid.UUID, period: str = "30d"
    ) -> dict[str, object]:
        """Get spending summary for a period.

        Args:
            user_id: Owner user UUID.
            period: One of "7d", "30d", "90d", "12m".

        Returns:
            Summary dict with income, expense, net, top categories/merchants.
        """
        days = _PERIOD_DAYS.get(period, 30)
        now = datetime.now(timezone.utc)
        date_from = now - timedelta(days=days)

        transactions = await self._repo.get_user_transactions_for_period(
            user_id=user_id, date_from=date_from, date_to=now
        )

        total_income = Decimal("0")
        total_expense = Decimal("0")
        category_totals: dict[str, Decimal] = defaultdict(Decimal)
        merchant_totals: dict[str, Decimal] = defaultdict(Decimal)

        for t in transactions:
            txn_type = t.type.value if hasattr(t.type, "value") else t.type
            if txn_type == "credit":
                total_income += t.amount
            elif txn_type in ("debit", "transfer"):
                total_expense += t.amount

            if txn_type == "debit":
                cat_id = str(t.category_id) if t.category_id else "uncategorized"
                category_totals[cat_id] += t.amount
                merchant = t.merchant or "Unknown"
                merchant_totals[merchant] += t.amount

        # Top 5 categories by spend
        top_categories = sorted(
            [{"category_id": k, "total": str(v)} for k, v in category_totals.items()],
            key=lambda x: Decimal(str(x["total"])),
            reverse=True,
        )[:5]

        # Top 5 merchants by spend
        top_merchants = sorted(
            [{"merchant": k, "total": str(v)} for k, v in merchant_totals.items()],
            key=lambda x: Decimal(str(x["total"])),
            reverse=True,
        )[:5]

        return {
            "total_income": str(total_income),
            "total_expense": str(total_expense),
            "net": str(total_income - total_expense),
            "top_categories": top_categories,
            "top_merchants": top_merchants,
        }

    async def get_heatmap(
        self, user_id: uuid.UUID, year: int, month: int | None = None
    ) -> dict[str, list[dict[str, object]]]:
        """Get GitHub-style spending heatmap data.

        Args:
            user_id: Owner user UUID.
            year: Calendar year.
            month: Optional month (1-12). If None, returns full year.

        Returns:
            Dict with days list containing date, amount, count.
        """
        if month:
            date_from = datetime(year, month, 1, tzinfo=timezone.utc)
            if month == 12:
                date_to = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
            else:
                date_to = datetime(year, month + 1, 1, tzinfo=timezone.utc)
        else:
            date_from = datetime(year, 1, 1, tzinfo=timezone.utc)
            date_to = datetime(year + 1, 1, 1, tzinfo=timezone.utc)

        transactions = await self._repo.get_user_transactions_for_period(
            user_id=user_id, date_from=date_from, date_to=date_to
        )

        daily: dict[str, dict[str, object]] = {}
        for t in transactions:
            txn_type = t.type.value if hasattr(t.type, "value") else t.type
            if txn_type != "debit":
                continue
            day_str = t.timestamp.strftime("%Y-%m-%d") if t.timestamp else "unknown"
            if day_str not in daily:
                daily[day_str] = {"date": day_str, "amount": Decimal("0"), "count": 0}
            daily[day_str]["amount"] += t.amount  # type: ignore[operator]
            daily[day_str]["count"] += 1  # type: ignore[operator]

        days = [
            {"date": d["date"], "amount": str(d["amount"]), "count": d["count"]}
            for d in sorted(daily.values(), key=lambda x: str(x["date"]))
        ]
        return {"days": days}

    async def get_trends(
        self,
        user_id: uuid.UUID,
        period: str = "30d",
        group_by: str = "day",
    ) -> dict[str, object]:
        """Get income vs expense trend data.

        Args:
            user_id: Owner user UUID.
            period: Time period ("7d", "30d", "90d", "12m").
            group_by: Grouping interval ("day", "week", "month").

        Returns:
            Dict with labels, income, and expense arrays.
        """
        days = _PERIOD_DAYS.get(period, 30)
        now = datetime.now(timezone.utc)
        date_from = now - timedelta(days=days)

        transactions = await self._repo.get_user_transactions_for_period(
            user_id=user_id, date_from=date_from, date_to=now
        )

        income_map: dict[str, Decimal] = defaultdict(Decimal)
        expense_map: dict[str, Decimal] = defaultdict(Decimal)

        for t in transactions:
            txn_type = t.type.value if hasattr(t.type, "value") else t.type
            label = self._get_group_label(t.timestamp, group_by)
            if txn_type == "credit":
                income_map[label] += t.amount
            elif txn_type in ("debit", "transfer"):
                expense_map[label] += t.amount

        all_labels = sorted(set(list(income_map.keys()) + list(expense_map.keys())))

        return {
            "labels": all_labels,
            "income": [str(income_map.get(l, Decimal("0"))) for l in all_labels],
            "expense": [str(expense_map.get(l, Decimal("0"))) for l in all_labels],
        }

    async def get_merchant_rankings(
        self,
        user_id: uuid.UUID,
        period: str = "30d",
        limit: int = 10,
    ) -> list[dict[str, object]]:
        """Get top merchants by spending.

        Args:
            user_id: Owner user UUID.
            period: Time period.
            limit: Max merchants to return.

        Returns:
            List of merchant dicts with total and count.
        """
        days = _PERIOD_DAYS.get(period, 30)
        now = datetime.now(timezone.utc)
        date_from = now - timedelta(days=days)

        transactions = await self._repo.get_user_transactions_for_period(
            user_id=user_id, date_from=date_from, date_to=now
        )

        merchant_data: dict[str, dict[str, object]] = {}
        for t in transactions:
            txn_type = t.type.value if hasattr(t.type, "value") else t.type
            if txn_type != "debit" or not t.merchant:
                continue
            key = t.merchant_normalized or t.merchant.lower()
            if key not in merchant_data:
                merchant_data[key] = {
                    "merchant": t.merchant,
                    "total": Decimal("0"),
                    "count": 0,
                }
            merchant_data[key]["total"] += t.amount  # type: ignore[operator]
            merchant_data[key]["count"] += 1  # type: ignore[operator]

        ranked = sorted(
            merchant_data.values(),
            key=lambda x: x["total"],  # type: ignore[arg-type]
            reverse=True,
        )[:limit]

        return [
            {"merchant": m["merchant"], "total": str(m["total"]), "count": m["count"]}
            for m in ranked
        ]

    async def get_recurring(self, user_id: uuid.UUID) -> list[dict[str, object]]:
        """Detect recurring payments.

        Uses heuristic: same merchant + amount within ±5% + interval
        within ±3 days = recurring.

        Args:
            user_id: Owner user UUID.

        Returns:
            List of detected recurring payment patterns.
        """
        # DECISION: Using 90-day lookback for recurring detection.
        now = datetime.now(timezone.utc)
        date_from = now - timedelta(days=90)

        transactions = await self._repo.get_user_transactions_for_period(
            user_id=user_id, date_from=date_from, date_to=now
        )

        # Group debit transactions by normalized merchant
        merchant_txns: dict[str, list[object]] = defaultdict(list)
        for t in transactions:
            txn_type = t.type.value if hasattr(t.type, "value") else t.type
            if txn_type != "debit" or not t.merchant:
                continue
            key = t.merchant_normalized or t.merchant.lower()
            merchant_txns[key].append(t)

        recurring: list[dict[str, object]] = []

        for merchant_key, txns in merchant_txns.items():
            if len(txns) < 2:
                continue

            # Sort by timestamp
            sorted_txns = sorted(txns, key=lambda x: x.timestamp)  # type: ignore[attr-defined]

            # Check for consistent amount (within ±5%)
            amounts = [t.amount for t in sorted_txns]  # type: ignore[attr-defined]
            avg_amount = sum(amounts) / len(amounts)  # type: ignore[arg-type]
            amount_consistent = all(
                abs(a - avg_amount) / avg_amount <= Decimal("0.05")
                for a in amounts
                if avg_amount > 0
            )

            if not amount_consistent:
                continue

            # Check interval consistency (within ±3 days)
            intervals = []
            for i in range(1, len(sorted_txns)):
                delta = sorted_txns[i].timestamp - sorted_txns[i - 1].timestamp  # type: ignore[attr-defined]
                intervals.append(delta.days)

            if not intervals:
                continue

            avg_interval = sum(intervals) / len(intervals)
            interval_consistent = all(
                abs(iv - avg_interval) <= 3 for iv in intervals
            )

            if not interval_consistent or avg_interval < 5:
                continue

            # Determine frequency
            if avg_interval <= 10:
                frequency = "weekly"
            elif avg_interval <= 35:
                frequency = "monthly"
            else:
                frequency = "quarterly"

            # Predict next expected date
            last_date = sorted_txns[-1].timestamp  # type: ignore[attr-defined]
            next_expected = last_date + timedelta(days=int(avg_interval))

            recurring.append({
                "merchant": sorted_txns[0].merchant,  # type: ignore[attr-defined]
                "amount": str(avg_amount),
                "frequency": frequency,
                "next_expected": next_expected.strftime("%Y-%m-%d"),
            })

        return recurring

    @staticmethod
    def _get_group_label(timestamp: datetime | None, group_by: str) -> str:
        """Get the grouping label for a timestamp.

        Args:
            timestamp: Transaction timestamp.
            group_by: "day", "week", or "month".

        Returns:
            Label string.
        """
        if timestamp is None:
            return "unknown"
        if group_by == "day":
            return timestamp.strftime("%Y-%m-%d")
        elif group_by == "week":
            return timestamp.strftime("%Y-W%W")
        else:
            return timestamp.strftime("%Y-%m")
