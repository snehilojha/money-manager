"""AssetType ORM model — system-defined asset categories.

These rows are seeded via Alembic migration and are read-only for users.
"""

import enum
import uuid

from sqlalchemy import Boolean, Enum, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, generate_uuid


class AssetCategory(str, enum.Enum):
    """High-level grouping for net worth breakdown."""

    CASH = "cash"
    INVESTMENT = "investment"
    RETIREMENT = "retirement"
    PHYSICAL = "physical"
    OTHER = "other"


class AssetType(Base):
    """System-defined asset type (e.g. Mutual Funds, Gold, PPF).

    Seeded at migration time. Users cannot create or modify these rows.
    Each user-created Asset must reference one AssetType.
    """

    __tablename__ = "asset_types"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=generate_uuid
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    icon: Mapped[str] = mapped_column(String(10), nullable=False, default="📦")
    category: Mapped[AssetCategory] = mapped_column(
        Enum(AssetCategory), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:
        """Return a human-readable representation."""
        return f"<AssetType {self.name} [{self.category.value}]>"
