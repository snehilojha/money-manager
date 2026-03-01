"""Pydantic schemas for SMS parsing endpoints."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class SmsParseRequest(BaseModel):
    """Single SMS parse request body."""

    model_config = ConfigDict(extra="forbid")

    raw_text: str = Field(max_length=1000)
    sender: str | None = Field(default=None, max_length=50)
    received_at: datetime | None = None


class SmsBatchItem(BaseModel):
    """Single item in a batch parse request."""

    model_config = ConfigDict(extra="forbid")

    raw_text: str = Field(max_length=1000)
    sender: str | None = Field(default=None, max_length=50)
    received_at: datetime | None = None


class SmsBatchRequest(BaseModel):
    """Batch SMS parse request body. Max 500 messages."""

    model_config = ConfigDict(extra="forbid")

    messages: list[SmsBatchItem] = Field(max_length=500)


class ParsedTransactionResponse(BaseModel):
    """Parsed transaction result from SMS parsing."""

    type: str
    amount: Decimal | None
    currency: str
    account_number: str | None
    merchant: str | None
    balance_after: Decimal | None
    bank_name: str | None
    transaction_ref: str | None
    timestamp: datetime | None
    confidence_score: float
    parser_layer: str
    needs_review: bool
    category: str | None = None


class SmsBatchResponse(BaseModel):
    """Batch parse response with categorized results."""

    parsed: list[ParsedTransactionResponse]
    failed: list[ParsedTransactionResponse]
    needs_review: list[ParsedTransactionResponse]


class ReviewRequest(BaseModel):
    """Review decision for a parsed transaction."""

    model_config = ConfigDict(extra="forbid")

    confirmed: bool
    corrections: dict[str, object] | None = None


class ReviewItemResponse(BaseModel):
    """A transaction awaiting review."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    raw_text: str | None = None
    type: str
    amount: Decimal
    currency: str
    merchant: str | None
    bank_name: str
    confidence_score: float
    timestamp: datetime
    created_at: datetime
