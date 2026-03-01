"""Asset ORM model — a user-owned financial asset.

One row per thing the user owns (e.g. "Zerodha Portfolio", "SBI FD - ₹50k").
Each asset must reference a system-defined AssetType.
"""

import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, generate_uuid


class Asset(Base, TimestampMixin):
    """A user-owned financial asset tracked in net worth.

    Users assign a human-readable name and link the asset to a system
    asset type. Value history is stored in AssetSnapshot (append-only).
    Soft-deleted via is_active=False — snapshots are preserved.
    """

    __tablename__ = "assets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=generate_uuid
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    asset_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("asset_types.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    asset_type: Mapped["AssetType"] = relationship("AssetType", lazy="joined")  # type: ignore[name-defined]
    snapshots: Mapped[list["AssetSnapshot"]] = relationship(  # type: ignore[name-defined]
        "AssetSnapshot",
        back_populates="asset",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        """Return a human-readable representation."""
        return f"<Asset '{self.name}' user={self.user_id}>"
