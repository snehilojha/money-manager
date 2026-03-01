"""AssetSnapshot ORM model — append-only value history for an asset.

Each snapshot records the asset's value at a user-specified point in time.
Rows are NEVER updated — mistakes are corrected by deleting and re-inserting.
The most recent snapshot by recorded_at is the current value.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, generate_uuid


class AssetSnapshot(Base):
    """A single value reading for an asset at a point in time.

    Append-only: never UPDATE a row, always INSERT a new one.
    `recorded_at` is user-specified (can be backdated).
    `created_at` is the actual DB insert time and is immutable.
    """

    __tablename__ = "asset_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=generate_uuid
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    value: Mapped[float] = mapped_column(
        Numeric(14, 2), nullable=False
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    asset: Mapped["Asset"] = relationship("Asset", back_populates="snapshots")  # type: ignore[name-defined]

    def __repr__(self) -> str:
        """Return a human-readable representation."""
        return (
            f"<AssetSnapshot asset={self.asset_id} "
            f"value={self.value} at={self.recorded_at}>"
        )
