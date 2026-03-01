"""Account ORM model — represents a user's bank account."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, generate_uuid


class AccountType(str, enum.Enum):
    """Supported bank account types."""

    SAVINGS = "savings"
    CURRENT = "current"
    CREDIT = "credit"
    WALLET = "wallet"


class Account(Base):
    """A user's bank account detected from parsed SMS.

    Accounts are auto-created from SMS parsing results when a new
    masked account number is detected for a bank.
    """

    # DECISION: Phase 1 auto-creates accounts from parsed SMS.
    # No manual setup required — reduces friction for new users.

    __tablename__ = "accounts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=generate_uuid
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    bank_name: Mapped[str] = mapped_column(String(100), nullable=False)
    masked_number: Mapped[str] = mapped_column(String(20), nullable=False)
    account_type: Mapped[AccountType] = mapped_column(
        Enum(AccountType), default=AccountType.SAVINGS, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
