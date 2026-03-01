"""SMS Raw ORM model — stores original bank SMS messages."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, generate_uuid


class SmsSource(str, enum.Enum):
    """How the SMS was ingested."""

    AUTO = "auto"
    MANUAL = "manual"


class SmsRaw(Base):
    """Raw bank SMS message as received from the user's device.

    Stores the original text for audit trail and re-parsing.
    Raw SMS text is sanitized (HTML stripped, capped at 1000 chars)
    before storage.
    """

    __tablename__ = "sms_raw"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=generate_uuid
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    sender: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[SmsSource] = mapped_column(
        Enum(SmsSource), default=SmsSource.MANUAL, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
