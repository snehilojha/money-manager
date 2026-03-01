"""Transaction ORM model — parsed financial transactions."""

import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Numeric,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, generate_uuid


class TransactionType(str, enum.Enum):
    """Transaction direction types."""

    CREDIT = "credit"
    DEBIT = "debit"
    REVERSAL = "reversal"
    TRANSFER = "transfer"


class Transaction(Base, TimestampMixin):
    """A parsed financial transaction derived from bank SMS.

    May be linked to an SmsRaw record (auto-parsed) or stand alone
    (manually entered). Supports soft delete via is_deleted flag.
    """

    __tablename__ = "transactions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=generate_uuid
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    sms_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sms_raw.id", ondelete="SET NULL"),
        nullable=True,
    )
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accounts.id", ondelete="SET NULL"),
        nullable=True,
    )
    type: Mapped[TransactionType] = mapped_column(
        Enum(TransactionType), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    currency: Mapped[str] = mapped_column(
        String(3), default="INR", nullable=False
    )
    merchant: Mapped[str | None] = mapped_column(String(255), nullable=True)
    merchant_normalized: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    balance_after: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    bank_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    transaction_ref: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    confidence_score: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False
    )
    needs_review: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    user_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    # Relationships
    category: Mapped["Category | None"] = relationship("Category")
    sms: Mapped["SmsRaw | None"] = relationship("SmsRaw")

    def __repr__(self) -> str:
        """Return a human-readable representation."""
        return (
            f"<Transaction {self.type.value} {self.currency}{self.amount} "
            f"merchant={self.merchant}>"
        )
