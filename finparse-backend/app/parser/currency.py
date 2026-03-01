"""Currency normalization utilities.

Converts various representations of Indian Rupee symbols and abbreviations
to a canonical "INR" form. Handles amount string cleaning.
"""

import re
from decimal import Decimal, InvalidOperation

# Patterns that represent Indian Rupees
_INR_PATTERNS: list[str] = [
    "₹",
    "Rs.",
    "Rs",
    "INR",
    "Rupees",
    "RUPEES",
    "rupees",
]

# Regex to match any INR representation (case-insensitive for word forms)
_INR_REGEX = re.compile(
    r"₹|Rs\.?|INR|Rupees",
    re.IGNORECASE,
)

# Match a monetary amount: optional currency prefix, digits with commas, optional decimals
_AMOUNT_REGEX = re.compile(
    r"(?:₹|Rs\.?|INR|Rupees)\s*(?P<amount>[\d,]+(?:\.\d{1,2})?)"
    r"|(?P<amount_plain>[\d,]+\.\d{1,2})",
    re.IGNORECASE,
)


def normalize_currency(text: str) -> str:
    """Detect and normalize currency in text to standard code.

    Args:
        text: Raw text possibly containing currency symbols/abbreviations.

    Returns:
        Canonical currency code. Currently only "INR" is supported;
        returns "INR" as default for unrecognized currencies.
    """
    # DECISION: Phase 1 treats everything as INR since the app targets
    # Indian bank SMS. Schema supports multi-currency for future expansion.
    if _INR_REGEX.search(text):
        return "INR"
    return "INR"


def clean_amount(amount_str: str) -> Decimal | None:
    """Convert a raw amount string to a Decimal.

    Handles:
    - Comma-separated Indian numbering (1,23,456.78)
    - Western numbering (123,456.78)
    - Plain numbers (12345.67)
    - Currency symbols/abbreviations as prefix

    Args:
        amount_str: Raw amount string, possibly with commas and currency symbols.

    Returns:
        Decimal amount, or None if parsing fails.
    """
    if not amount_str:
        return None

    # Strip currency symbols and whitespace
    cleaned = _INR_REGEX.sub("", amount_str).strip()

    # Remove commas
    cleaned = cleaned.replace(",", "")

    # Remove any remaining non-numeric chars except decimal point
    cleaned = re.sub(r"[^\d.]", "", cleaned)

    if not cleaned:
        return None

    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def extract_amount_from_text(text: str) -> Decimal | None:
    """Find and extract the first monetary amount from free text.

    Args:
        text: Raw text containing a monetary amount somewhere.

    Returns:
        Decimal amount, or None if no amount found.
    """
    match = _AMOUNT_REGEX.search(text)
    if not match:
        return None

    raw = match.group("amount") or match.group("amount_plain")
    if raw:
        return clean_amount(raw)
    return None
