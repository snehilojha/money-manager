"""Pydantic schemas for net worth endpoints.

Covers asset types, assets, snapshots, summary, and history responses.
"""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Asset Type schemas
# ---------------------------------------------------------------------------


class AssetTypeOut(BaseModel):
    """Asset type in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    icon: str
    category: str
    is_active: bool


# ---------------------------------------------------------------------------
# Asset schemas
# ---------------------------------------------------------------------------


class AssetCreateRequest(BaseModel):
    """Request body for creating a new asset with its first snapshot."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=200)
    asset_type_id: uuid.UUID
    notes: str | None = Field(default=None, max_length=1000)
    initial_value: Decimal = Field(..., ge=0)
    recorded_at: datetime | None = None


class AssetUpdateRequest(BaseModel):
    """Partial update for asset metadata (not value — use snapshot for that)."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None


class AssetOut(BaseModel):
    """Asset in API responses, including latest value and change."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    asset_type_id: uuid.UUID
    asset_type_name: str
    asset_type_icon: str
    category: str
    notes: str | None
    is_active: bool
    current_value: Decimal
    previous_value: Decimal | None
    value_change: Decimal | None
    last_updated: datetime | None
    created_at: datetime
    # Flagged when a manual asset may overlap with an auto-detected bank account
    possible_duplicate: bool = False


# ---------------------------------------------------------------------------
# Snapshot schemas
# ---------------------------------------------------------------------------


class SnapshotCreateRequest(BaseModel):
    """Request body for adding a new value snapshot to an asset."""

    model_config = ConfigDict(extra="forbid")

    value: Decimal = Field(..., ge=0)
    note: str | None = Field(default=None, max_length=500)
    recorded_at: datetime | None = None


class SnapshotOut(BaseModel):
    """Single snapshot record in history responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    asset_id: uuid.UUID
    value: Decimal
    note: str | None
    recorded_at: datetime
    created_at: datetime


# ---------------------------------------------------------------------------
# Summary schemas
# ---------------------------------------------------------------------------


class AssetSummaryItem(BaseModel):
    """Compact asset entry inside a category breakdown."""

    id: uuid.UUID
    name: str
    value: Decimal
    last_updated: datetime | None
    possible_duplicate: bool = False


class CategoryBreakdown(BaseModel):
    """Aggregated totals for one asset category."""

    category: str
    total: Decimal
    percent: float
    assets: list[AssetSummaryItem]


class NetWorthSummaryOut(BaseModel):
    """Full net worth summary response."""

    total_net_worth: Decimal
    by_category: list[CategoryBreakdown]
    bank_accounts_total: Decimal
    last_updated: datetime | None


# ---------------------------------------------------------------------------
# History schemas
# ---------------------------------------------------------------------------


class HistoryCategoryBreakdown(BaseModel):
    """Per-category totals at a single history point."""

    cash: Decimal
    investment: Decimal
    retirement: Decimal
    physical: Decimal
    other: Decimal


class NetWorthHistoryPoint(BaseModel):
    """Net worth at a single point in time for chart rendering."""

    date: str
    total_net_worth: Decimal
    breakdown: HistoryCategoryBreakdown
