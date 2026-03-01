"""Pydantic schemas for analytics endpoints."""

from decimal import Decimal

from pydantic import BaseModel, Field


class AnalyticsSummaryResponse(BaseModel):
    """Summary analytics for a given period."""

    total_income: Decimal
    total_expense: Decimal
    net: Decimal
    top_categories: list[dict[str, object]] = Field(default_factory=list)
    top_merchants: list[dict[str, object]] = Field(default_factory=list)


class HeatmapDayResponse(BaseModel):
    """Single day in a spending heatmap."""

    date: str
    amount: Decimal
    count: int


class HeatmapResponse(BaseModel):
    """GitHub-style spending heatmap data."""

    days: list[HeatmapDayResponse]


class TrendsResponse(BaseModel):
    """Income vs expense trend data over time."""

    labels: list[str]
    income: list[Decimal]
    expense: list[Decimal]


class MerchantRankResponse(BaseModel):
    """Top merchant spending data."""

    merchant: str
    total: Decimal
    count: int
    category: str | None = None


class RecurringPaymentResponse(BaseModel):
    """Detected recurring payment pattern."""

    merchant: str
    amount: Decimal
    frequency: str
    next_expected: str | None = None
