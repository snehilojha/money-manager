"""Layer 2: spaCy NLP parser for SMS messages.

Uses en_core_web_sm as base model with custom rule-based components
to detect transaction direction from keyword proximity.
Fires only when Layer 1 (regex) confidence < 0.75.
"""

import logging
import re
from datetime import datetime
from decimal import Decimal

from app.parser.base import BaseParser, ParseResult
from app.parser.currency import clean_amount

logger = logging.getLogger(__name__)

# DECISION: Using rule-based spaCy components only (no fine-tuning).
# Rule-based is faster to ship and sufficient for structured bank SMS.
# Fine-tuning can be added later if edge-case accuracy needs improvement.

_nlp = None

# Keywords indicating transaction direction
_DEBIT_KEYWORDS = frozenset({
    "debited", "debit", "paid", "spent", "withdrawn", "sent",
    "purchase", "bought", "used", "withdrawal", "transferred",
})

_CREDIT_KEYWORDS = frozenset({
    "credited", "credit", "received", "deposited", "refund",
    "reversed", "reversal", "loaded", "salary", "cashback",
})

_REVERSAL_KEYWORDS = frozenset({
    "refund", "refunded", "reversed", "reversal", "cashback",
})

# Regex for extracting masked account numbers
_ACCOUNT_REGEX = re.compile(
    r"(?:A/c|Acct|a/c|Account)\s*(?:no\.?\s*)?[\*X]*(\d{4})",
    re.IGNORECASE,
)

# Regex for reference numbers
_REF_REGEX = re.compile(
    r"(?:UPI\s+)?(?:Ref|Reference)\s*(?:No\.?\s*)?:?\s*(\S+)",
    re.IGNORECASE,
)


def _get_nlp():  # type: ignore[no-untyped-def]
    """Lazy-load the spaCy model to avoid import-time overhead.

    Returns:
        Loaded spaCy Language model.
    """
    global _nlp  # noqa: PLW0603
    if _nlp is None:
        try:
            import spacy
            _nlp = spacy.load("en_core_web_sm")
            logger.info("spaCy model en_core_web_sm loaded")
        except OSError:
            logger.warning(
                "spaCy model en_core_web_sm not found. "
                "Install with: python -m spacy download en_core_web_sm"
            )
            _nlp = False  # Sentinel to avoid retrying
    return _nlp if _nlp is not False else None


def _detect_direction(text: str) -> str:
    """Detect transaction direction from keyword analysis.

    Uses simple keyword proximity — checks which direction keywords
    appear in the text and returns the dominant one.

    Args:
        text: Raw SMS text (lowercased).

    Returns:
        One of "credit", "debit", "reversal", or "unknown".
    """
    text_lower = text.lower()
    words = set(re.findall(r"\w+", text_lower))

    reversal_hits = words & _REVERSAL_KEYWORDS
    if reversal_hits:
        return "reversal"

    debit_hits = words & _DEBIT_KEYWORDS
    credit_hits = words & _CREDIT_KEYWORDS

    if debit_hits and not credit_hits:
        return "debit"
    if credit_hits and not debit_hits:
        return "credit"
    if debit_hits and credit_hits:
        # Both present — use position: whichever appears first is primary
        first_debit = min(text_lower.find(kw) for kw in debit_hits)
        first_credit = min(text_lower.find(kw) for kw in credit_hits)
        return "debit" if first_debit < first_credit else "credit"

    return "unknown"


def _extract_money_entities(doc: object) -> list[Decimal]:
    """Extract MONEY entities from a spaCy doc.

    Args:
        doc: Processed spaCy Doc object.

    Returns:
        List of Decimal amounts found.
    """
    amounts: list[Decimal] = []
    for ent in doc.ents:  # type: ignore[attr-defined]
        if ent.label_ == "MONEY":
            amount = clean_amount(ent.text)
            if amount is not None:
                amounts.append(amount)
    return amounts


def _extract_org_entities(doc: object) -> list[str]:
    """Extract ORG entities from a spaCy doc.

    Args:
        doc: Processed spaCy Doc object.

    Returns:
        List of organization names found.
    """
    orgs: list[str] = []
    for ent in doc.ents:  # type: ignore[attr-defined]
        if ent.label_ == "ORG":
            orgs.append(ent.text.strip())
    return orgs


def _extract_date_entities(doc: object) -> datetime | None:
    """Extract DATE/TIME entities and try to parse them.

    Args:
        doc: Processed spaCy Doc object.

    Returns:
        Parsed datetime or None.
    """
    date_formats = [
        "%d-%m-%y", "%d-%m-%Y", "%d-%b-%y", "%d-%b-%Y",
        "%Y-%m-%d", "%d/%m/%y", "%d/%m/%Y", "%d%b%y",
    ]
    for ent in doc.ents:  # type: ignore[attr-defined]
        if ent.label_ in ("DATE", "TIME"):
            for fmt in date_formats:
                try:
                    return datetime.strptime(ent.text.strip(), fmt)
                except ValueError:
                    continue
    return None


class NlpParser(BaseParser):
    """Layer 2 parser using spaCy NER + rule-based direction detection.

    Extracts MONEY, ORG, DATE entities from SMS text and uses keyword
    analysis to determine transaction direction.
    """

    def parse(self, sms_text: str, sender: str | None = None) -> ParseResult:
        """Parse SMS using spaCy NLP pipeline.

        Args:
            sms_text: Raw SMS body text.
            sender: SMS sender ID (used for bank detection).

        Returns:
            ParseResult with NLP-extracted data.
        """
        result = ParseResult(raw_sms=sms_text, parser_layer="nlp")

        nlp = _get_nlp()
        if nlp is None:
            # spaCy not available — return low confidence
            result.confidence_score = 0.10
            result.apply_confidence_caps()
            return result

        doc = nlp(sms_text)

        # Extract transaction direction
        direction = _detect_direction(sms_text)
        result.type = direction  # type: ignore[assignment]

        # Extract amounts
        amounts = _extract_money_entities(doc)
        if not amounts:
            # Fallback: try regex amount extraction from text
            amount_pattern = re.compile(
                r"Rs\.?\s*([\d,]+\.?\d*)", re.IGNORECASE
            )
            for m in amount_pattern.finditer(sms_text):
                amt = clean_amount(m.group(1))
                if amt is not None:
                    amounts.append(amt)

        if amounts:
            # Primary amount is typically the first/largest
            result.amount = amounts[0]
            # If there's a second amount, it might be the balance
            if len(amounts) > 1:
                result.balance_after = amounts[-1]

        # Extract organizations (merchant/bank)
        orgs = _extract_org_entities(doc)
        # Bank names to filter out from merchant detection
        bank_names = {"HDFC", "SBI", "ICICI", "Axis", "Kotak", "PNB", "BOB"}
        merchants = [o for o in orgs if o.upper() not in {b.upper() for b in bank_names}]
        banks = [o for o in orgs if o.upper() in {b.upper() for b in bank_names}]

        if merchants:
            result.merchant = merchants[0]
        if banks:
            result.bank_name = banks[0]

        # Extract account number
        account_match = _ACCOUNT_REGEX.search(sms_text)
        if account_match:
            result.account_number = f"XX{account_match.group(1)}"

        # Extract reference
        ref_match = _REF_REGEX.search(sms_text)
        if ref_match:
            result.transaction_ref = ref_match.group(1)

        # Extract date
        result.timestamp = _extract_date_entities(doc)

        # Compute confidence based on extracted fields
        result.confidence_score = self._compute_confidence(result)
        result.apply_confidence_caps()

        return result

    def _compute_confidence(self, result: ParseResult) -> float:
        """Compute confidence score for NLP-extracted result.

        NLP scoring: 0.60–0.89 depending on entities found.

        Args:
            result: Partially filled ParseResult.

        Returns:
            Confidence score.
        """
        score = 0.60  # Base for NLP extraction

        if result.amount is not None:
            score += 0.10
        if result.type != "unknown":
            score += 0.08
        if result.account_number is not None:
            score += 0.05
        if result.merchant is not None:
            score += 0.04
        if result.balance_after is not None:
            score += 0.02

        return min(score, 0.89)
