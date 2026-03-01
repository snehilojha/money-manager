"""Layer 3: LLM fallback parser using GPT-4o-mini.

Fires only when Layer 2 (NLP) confidence < 0.75.
Sends structured prompt, expects JSON response matching ParseResult schema.
Logs every call with token count for cost tracking.
"""

import json
import logging
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from app.parser.base import BaseParser, ParseResult

logger = logging.getLogger(__name__)

_LLM_SYSTEM_PROMPT = """You are a financial SMS parser. You receive raw bank SMS messages from Indian banks and extract structured transaction data.

Return ONLY valid JSON with these fields:
{
    "type": "credit" | "debit" | "reversal" | "transfer" | "unknown",
    "amount": number or null,
    "currency": "INR",
    "account_number": "XX1234" or null,
    "merchant": "merchant name" or null,
    "balance_after": number or null,
    "bank_name": "bank name" or null,
    "transaction_ref": "reference" or null,
    "timestamp": "YYYY-MM-DD" or null,
    "confidence": 0.0 to 1.0
}

Rules:
- Extract the transaction amount (the amount moved, NOT the balance).
- Normalize currency to "INR" for any Indian Rupee format.
- Mask account numbers as "XX" + last 4 digits.
- If this is not a financial transaction (OTP, promo, alert), set type to "unknown" and confidence to 0.1.
- Be conservative with confidence: only use > 0.8 if all key fields are clearly present.
- Return ONLY the JSON object, no markdown, no explanation."""

# Maximum confidence the LLM layer can report (per spec)
_LLM_CONFIDENCE_CAP = 0.95


def _get_openai_client() -> Any:
    """Lazy-load the OpenAI client.

    Returns:
        OpenAI client instance, or None if unavailable.
    """
    try:
        from openai import OpenAI
        return OpenAI()
    except Exception as exc:
        logger.warning("OpenAI client unavailable: %s", exc)
        return None


class LlmParser(BaseParser):
    """Layer 3 parser using GPT-4o-mini as fallback.

    Only invoked when both regex and NLP layers fail to achieve
    sufficient confidence. Caps self-reported confidence at 0.95.
    """

    def __init__(self, model: str = "gpt-4o-mini") -> None:
        """Initialize with target model name.

        Args:
            model: OpenAI model identifier to use.
        """
        self._model = model

    def parse(self, sms_text: str, sender: str | None = None) -> ParseResult:
        """Parse SMS using LLM API call.

        Args:
            sms_text: Raw SMS body text.
            sender: SMS sender ID (included in prompt for context).

        Returns:
            ParseResult with LLM-extracted data, confidence capped at 0.95.
        """
        result = ParseResult(raw_sms=sms_text, parser_layer="llm")

        client = _get_openai_client()
        if client is None:
            logger.warning("LLM parser skipped — OpenAI client unavailable")
            result.confidence_score = 0.10
            result.apply_confidence_caps()
            return result

        user_message = f"Parse this bank SMS:\n\n{sms_text}"
        if sender:
            user_message += f"\n\nSender ID: {sender}"

        try:
            response = client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": _LLM_SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.1,
                max_tokens=500,
                response_format={"type": "json_object"},
            )

            # Log token usage for cost tracking
            usage = response.usage
            if usage:
                logger.info(
                    "LLM parser call: model=%s, prompt_tokens=%d, "
                    "completion_tokens=%d, total_tokens=%d",
                    self._model,
                    usage.prompt_tokens,
                    usage.completion_tokens,
                    usage.total_tokens,
                )

            raw_content = response.choices[0].message.content
            if not raw_content:
                logger.warning("LLM returned empty content")
                result.confidence_score = 0.10
                result.apply_confidence_caps()
                return result

            return self._parse_llm_response(raw_content, sms_text)

        except Exception as exc:
            logger.error("LLM parser failed: %s", exc)
            result.confidence_score = 0.10
            result.apply_confidence_caps()
            return result

    def _parse_llm_response(self, raw_json: str, sms_text: str) -> ParseResult:
        """Parse and validate the JSON response from the LLM.

        Args:
            raw_json: Raw JSON string from LLM response.
            sms_text: Original SMS for inclusion in result.

        Returns:
            Validated ParseResult with capped confidence.
        """
        result = ParseResult(raw_sms=sms_text, parser_layer="llm")

        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            logger.warning("LLM returned invalid JSON: %s", exc)
            result.confidence_score = 0.10
            result.apply_confidence_caps()
            return result

        # Extract and validate type
        txn_type = data.get("type", "unknown")
        valid_types = {"credit", "debit", "reversal", "transfer", "unknown"}
        result.type = txn_type if txn_type in valid_types else "unknown"  # type: ignore[assignment]

        # Extract amount
        raw_amount = data.get("amount")
        if raw_amount is not None:
            try:
                result.amount = Decimal(str(raw_amount))
            except (InvalidOperation, ValueError):
                result.amount = None

        # Extract other fields
        result.currency = data.get("currency", "INR")
        result.account_number = data.get("account_number")
        result.merchant = data.get("merchant")
        result.bank_name = data.get("bank_name")
        result.transaction_ref = data.get("transaction_ref")

        # Extract balance
        raw_balance = data.get("balance_after")
        if raw_balance is not None:
            try:
                result.balance_after = Decimal(str(raw_balance))
            except (InvalidOperation, ValueError):
                result.balance_after = None

        # Extract timestamp
        raw_ts = data.get("timestamp")
        if raw_ts:
            for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d-%m-%y"):
                try:
                    result.timestamp = datetime.strptime(raw_ts, fmt)
                    break
                except ValueError:
                    continue

        # Cap confidence per spec
        raw_confidence = data.get("confidence", 0.5)
        try:
            confidence = float(raw_confidence)
        except (TypeError, ValueError):
            confidence = 0.5
        result.confidence_score = min(confidence, _LLM_CONFIDENCE_CAP)

        result.apply_confidence_caps()
        return result
