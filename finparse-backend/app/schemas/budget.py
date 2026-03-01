"""Pydantic schemas for budget endpoints."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BudgetCreateRequest(BaseModel):
    """Create a new budget."""

    model_config = ConfigDict(extra="forbid")

    category_id: uuid.UUID
    amount: Decimal = Field(gt=0)
    period: str = Field(pattern="^(weekly|monthly)$")
    alert_at_percent: int = Field(default=80, ge=1, le=100)


class BudgetUpdateRequest(BaseModel):
    """Partial update for a budget."""

    model_config = ConfigDict(extra="forbid")

    amount: Decimal | None = Field(default=None, gt=0)
    period: str | None = Field(default=None, pattern="^(weekly|monthly)$")
    alert_at_percent: int | None = Field(default=None, ge=1, le=100)
    is_active: bool | None = None


class BudgetResponse(BaseModel):
    """Budget in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    category_id: uuid.UUID
    amount: Decimal
    period: str
    alert_at_percent: int
    is_active: bool
    current_spend: Decimal = Decimal("0")
    percent_used: float = 0.0
    created_at: datetime
    updated_at: datetime


class BudgetStatusResponse(BaseModel):
    """Detailed budget status with spending breakdown."""

    budget: BudgetResponse
    spent: Decimal
    remaining: Decimal
    percent: float
    transactions: list[dict[str, object]] = Field(default_factory=list)
