"""Budget ORM model — spending budgets per category."""

import enum
import uuid
from decimal import Decimal

from sqlalchemy import Boolean, Enum, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, generate_uuid


class BudgetPeriod(str, enum.Enum):
    """Budget time period options."""

    WEEKLY = "weekly"
    MONTHLY = "monthly"


class Budget(Base, TimestampMixin):
    """A spending budget for a specific category and time period.

    Tracks spending against a target amount and alerts the user
    when they approach or exceed the threshold.
    """

    __tablename__ = "budgets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=generate_uuid
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    period: Mapped[BudgetPeriod] = mapped_column(
        Enum(BudgetPeriod), nullable=False
    )
    alert_at_percent: Mapped[int] = mapped_column(
        Integer, default=80, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    # Relationships
    category: Mapped["Category"] = relationship("Category")
