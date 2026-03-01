"""SMS parsing endpoints.

Handles single parse, batch parse, and review queue operations.
All routes prefixed with /api/v1/sms/.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.schemas.sms import (
    SmsBatchRequest,
    SmsParseRequest,
    ReviewRequest,
)
from app.services.sms_parser_service import SmsParserService
from app.services.transaction_service import TransactionService

router = APIRouter(prefix="/api/v1/sms", tags=["sms"])


@router.post("/parse")
async def parse_sms(
    body: SmsParseRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Parse a single SMS message into a structured transaction.

    Returns the parsed result with confidence score and category.
    """
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = SmsParserService(db)
    result = await service.parse_single(
        user_id=user_id,
        raw_text=body.raw_text,
        sender=body.sender,
        received_at=body.received_at,
    )
    return {"success": True, "data": result.model_dump()}


@router.post("/batch")
async def parse_batch(
    body: SmsBatchRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Parse a batch of SMS messages (max 500).

    Returns categorized results: parsed, failed, needs_review.
    """
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = SmsParserService(db)
    messages = [m.model_dump() for m in body.messages]
    result = await service.parse_batch(user_id=user_id, messages=messages)

    return {
        "success": True,
        "data": {
            "parsed": [r.model_dump() for r in result["parsed"]],
            "failed": [r.model_dump() for r in result["failed"]],
            "needs_review": [r.model_dump() for r in result["needs_review"]],
        },
    }


@router.get("/review")
async def get_review_queue(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Get list of transactions needing user review."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = TransactionService(db)
    items = await service.get_review_queue(user_id)
    return {"success": True, "data": items}


@router.post("/review/{txn_id}")
async def review_transaction(
    txn_id: uuid.UUID,
    body: ReviewRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict[str, object], Depends(get_current_user)],
) -> dict[str, object]:
    """Review a parsed transaction — confirm or provide corrections."""
    user_id = uuid.UUID(str(current_user["user_id"]))
    service = TransactionService(db)
    result = await service.review_transaction(
        txn_id=txn_id,
        user_id=user_id,
        confirmed=body.confirmed,
        corrections=body.corrections,
    )
    return {"success": True, "data": result}
