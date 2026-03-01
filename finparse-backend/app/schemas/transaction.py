"""Pydantic schemas for transaction endpoints."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class TransactionResponse(BaseModel):
    """Transaction in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: str
    amount: Decimal
    currency: str
    merchant: str | None
    category_id: uuid.UUID | None
    balance_after: Decimal | None
    bank_name: str
    transaction_ref: str | None
    timestamp: datetime
    confidence_score: float
    needs_review: bool
    user_verified: bool
    created_at: datetime
    raw_sms: str | None = None


class TransactionUpdateRequest(BaseModel):
    """Partial update for a transaction."""

    model_config = ConfigDict(extra="forbid")

    category_id: uuid.UUID | None = None
    merchant: str | None = None
    type: str | None = None
    amount: Decimal | None = None
    notes: str | None = None


class TransactionFilterParams(BaseModel):
    """Query parameters for transaction listing."""

    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=20, ge=1, le=100)
    type: str | None = None
    category_id: uuid.UUID | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    search: str | None = None
    account_id: uuid.UUID | None = None
    needs_review: bool | None = None


class PaginationMeta(BaseModel):
    """Pagination metadata for list responses."""

    page: int
    per_page: int
    total: int
