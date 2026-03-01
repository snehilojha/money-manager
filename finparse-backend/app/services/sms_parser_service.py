"""SMS parsing service — orchestrates parser engine with DB storage.

Bridges the standalone parser engine with the FastAPI application layer.
Handles SMS sanitization, storage, dedup, and transaction creation.
"""

import logging
import re
import uuid
from datetime import datetime, timezone

import bleach
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.transaction import TransactionType
from app.parser.categorizer import categorize_merchant, normalize_merchant
from app.parser.engine import ParserEngine
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.sms import ParsedTransactionResponse

logger = logging.getLogger(__name__)

# Maximum raw SMS length stored in DB
_MAX_SMS_LENGTH = 1000


def _sanitize_sms(raw_text: str) -> str:
    """Strip HTML and cap length before storage.

    Args:
        raw_text: Raw SMS text from user.

    Returns:
        Sanitized, length-capped text.
    """
    cleaned = bleach.clean(raw_text, tags=[], strip=True)
    return cleaned[:_MAX_SMS_LENGTH]


def _parse_result_to_response(result: object) -> ParsedTransactionResponse:
    """Convert a ParseResult to an API response schema.

    Args:
        result: ParseResult from the parser engine.

    Returns:
        Pydantic response model.
    """
    from app.parser.base import ParseResult as PR

    r: PR = result  # type: ignore[assignment]
    category_key = getattr(r, "_category_key", None)
    return ParsedTransactionResponse(
        type=r.type,
        amount=r.amount,
        currency=r.currency,
        account_number=r.account_number,
        merchant=r.merchant,
        balance_after=r.balance_after,
        bank_name=r.bank_name,
        transaction_ref=r.transaction_ref,
        timestamp=r.timestamp,
        confidence_score=r.confidence_score,
        parser_layer=r.parser_layer,
        needs_review=r.needs_review,
        category=category_key,
    )


class SmsParserService:
    """Service for parsing SMS messages and creating transactions."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize with database session.

        Args:
            db: Async SQLAlchemy session.
        """
        self._db = db
        self._repo = TransactionRepository(db)
        self._engine = ParserEngine()

    async def parse_single(
        self,
        user_id: uuid.UUID,
        raw_text: str,
        sender: str | None = None,
        received_at: datetime | None = None,
    ) -> ParsedTransactionResponse:
        """Parse a single SMS and optionally store the transaction.

        Args:
            user_id: Owner user UUID.
            raw_text: Raw SMS body text.
            sender: SMS sender ID.
            received_at: When the SMS was received.

        Returns:
            Parsed transaction response.
        """
        sanitized = _sanitize_sms(raw_text)
        result = self._engine.parse(sanitized, sender)

        # Store raw SMS
        await self._repo.store_raw_sms(
            user_id=user_id,
            raw_text=sanitized,
            sender=sender or "",
            received_at=received_at or datetime.now(timezone.utc),
            source="manual",
        )

        # Create transaction if parseable
        if result.amount is not None and result.type != "unknown":
            timestamp = result.timestamp or received_at or datetime.now(timezone.utc)

            # Dedup check
            is_dup = await self._repo.check_duplicate(
                user_id=user_id,
                amount=result.amount,
                account_number=result.account_number,
                timestamp=timestamp,
            )

            if not is_dup:
                merchant_norm = normalize_merchant(result.merchant or "")
                await self._repo.create(
                    user_id=user_id,
                    type=result.type,
                    amount=result.amount,
                    currency=result.currency,
                    merchant=result.merchant,
                    merchant_normalized=merchant_norm if merchant_norm else None,
                    balance_after=result.balance_after,
                    bank_name=result.bank_name or "",
                    transaction_ref=result.transaction_ref,
                    timestamp=timestamp,
                    confidence_score=result.confidence_score,
                    needs_review=result.needs_review,
                )

        return _parse_result_to_response(result)

    async def parse_batch(
        self,
        user_id: uuid.UUID,
        messages: list[dict[str, object]],
    ) -> dict[str, list[ParsedTransactionResponse]]:
        """Parse a batch of SMS messages.

        Args:
            user_id: Owner user UUID.
            messages: List of message dicts with raw_text, sender, received_at.

        Returns:
            Dict with parsed, failed, and needs_review lists.
        """
        parsed: list[ParsedTransactionResponse] = []
        failed: list[ParsedTransactionResponse] = []
        needs_review: list[ParsedTransactionResponse] = []

        for msg in messages:
            raw_text = str(msg.get("raw_text", ""))
            sender = msg.get("sender")
            received_at = msg.get("received_at")

            if not raw_text.strip():
                continue

            resp = await self.parse_single(
                user_id=user_id,
                raw_text=raw_text,
                sender=str(sender) if sender else None,
                received_at=received_at if isinstance(received_at, datetime) else None,
            )

            if resp.type == "unknown" and resp.confidence_score < 0.20:
                failed.append(resp)
            elif resp.needs_review:
                needs_review.append(resp)
            else:
                parsed.append(resp)

        return {
            "parsed": parsed,
            "failed": failed,
            "needs_review": needs_review,
        }
