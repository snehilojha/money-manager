"""SMS Parser Engine — orchestrates the 3-layer parsing pipeline.

Layer 1: Regex (bank-specific YAML templates) — fastest, most reliable
Layer 2: spaCy NLP — fires only if regex confidence < threshold
Layer 3: LLM (GPT-4o-mini) — fires only if NLP confidence < threshold

This module is the single entry point for SMS parsing.
"""

import logging

from app.parser.base import ParseResult
from app.parser.categorizer import categorize_merchant
from app.parser.llm_parser import LlmParser
from app.parser.nlp_parser import NlpParser
from app.parser.regex_parser import RegexParser

logger = logging.getLogger(__name__)

# Confidence threshold below which the next layer fires
_LAYER_THRESHOLD = 0.75


class ParserEngine:
    """3-layer SMS parsing engine.

    Processes bank SMS through regex → NLP → LLM layers,
    stopping as soon as a result with sufficient confidence is found.
    """

    def __init__(
        self,
        confidence_threshold: float = _LAYER_THRESHOLD,
        llm_model: str = "gpt-4o-mini",
    ) -> None:
        """Initialize all parser layers.

        Args:
            confidence_threshold: Minimum confidence to accept a result
                without escalating to the next layer.
            llm_model: OpenAI model name for Layer 3.
        """
        self._threshold = confidence_threshold
        self._regex_parser = RegexParser()
        self._nlp_parser = NlpParser()
        self._llm_parser = LlmParser(model=llm_model)

    def parse(self, sms_text: str, sender: str | None = None) -> ParseResult:
        """Parse a single SMS through the layered pipeline.

        Args:
            sms_text: Raw SMS body text.
            sender: SMS sender ID (e.g. "VM-HDFCBK").

        Returns:
            Best ParseResult from the layer that achieved
            sufficient confidence, or the best result if none did.
        """
        # Layer 1: Regex
        result = self._regex_parser.parse(sms_text, sender)
        logger.debug(
            "Regex layer: type=%s, amount=%s, confidence=%.2f",
            result.type,
            result.amount,
            result.confidence_score,
        )

        if result.confidence_score >= self._threshold:
            return self._enrich(result)

        # Layer 2: NLP
        best_result = result
        nlp_result = self._nlp_parser.parse(sms_text, sender)
        logger.debug(
            "NLP layer: type=%s, amount=%s, confidence=%.2f",
            nlp_result.type,
            nlp_result.amount,
            nlp_result.confidence_score,
        )

        if nlp_result.confidence_score > best_result.confidence_score:
            best_result = nlp_result

        if best_result.confidence_score >= self._threshold:
            return self._enrich(best_result)

        # Layer 3: LLM (only if both previous layers failed)
        llm_result = self._llm_parser.parse(sms_text, sender)
        logger.debug(
            "LLM layer: type=%s, amount=%s, confidence=%.2f",
            llm_result.type,
            llm_result.amount,
            llm_result.confidence_score,
        )

        if llm_result.confidence_score > best_result.confidence_score:
            best_result = llm_result

        return self._enrich(best_result)

    def _enrich(self, result: ParseResult) -> ParseResult:
        """Add category information to the parse result.

        Args:
            result: ParseResult from any layer.

        Returns:
            Same result (mutated) with category info attached.
        """
        # DECISION: Category is stored on the transaction, not on ParseResult.
        # We compute it here so callers can access it, but the field is
        # attached as a plain attribute for now.
        category_key = categorize_merchant(result.merchant)
        result._category_key = category_key  # type: ignore[attr-defined]
        return result

    def parse_batch(
        self,
        messages: list[dict[str, str]],
    ) -> dict[str, list[ParseResult]]:
        """Parse a batch of SMS messages.

        Args:
            messages: List of dicts with keys: raw_text, sender (optional),
                received_at (optional).

        Returns:
            Dict with keys: parsed (high confidence), needs_review (low
            confidence), failed (could not parse at all).
        """
        parsed: list[ParseResult] = []
        needs_review: list[ParseResult] = []
        failed: list[ParseResult] = []

        for msg in messages:
            raw_text = msg.get("raw_text", "")
            sender = msg.get("sender")

            if not raw_text.strip():
                continue

            result = self.parse(raw_text, sender)

            if result.type == "unknown" and result.confidence_score < 0.20:
                failed.append(result)
            elif result.needs_review:
                needs_review.append(result)
            else:
                parsed.append(result)

        return {
            "parsed": parsed,
            "needs_review": needs_review,
            "failed": failed,
        }
