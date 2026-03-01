"""Layer 1: Bank-specific regex parser.

Loads YAML bank templates at startup and tries patterns in priority order.
First match wins. This is the fastest and most reliable layer.
"""

import logging
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal

import yaml

from app.parser.base import BankTemplate, BaseParser, ParseResult, PatternConfig
from app.parser.currency import clean_amount

logger = logging.getLogger(__name__)

# Directory containing bank YAML templates
_TEMPLATES_DIR = Path(__file__).parent / "bank_templates"

# Sender ID → bank name mapping, built at load time
_SENDER_BANK_MAP: dict[str, str] = {}

# Bank name → BankTemplate mapping
_BANK_TEMPLATES: dict[str, BankTemplate] = {}

# Compiled regex cache: (bank_name, pattern_index) → compiled regex
_COMPILED_PATTERNS: dict[tuple[str, int], re.Pattern[str]] = {}

_TEMPLATES_LOADED = False


def reload_templates() -> None:
    """Force reload of all bank YAML templates.

    Clears all caches and reloads from disk. Useful for testing
    or when templates are modified at runtime.
    """
    global _TEMPLATES_LOADED  # noqa: PLW0603
    _TEMPLATES_LOADED = False
    _SENDER_BANK_MAP.clear()
    _BANK_TEMPLATES.clear()
    _COMPILED_PATTERNS.clear()
    _load_templates()


def _load_templates() -> None:
    """Load all YAML bank templates from the templates directory.

    Populates _BANK_TEMPLATES, _SENDER_BANK_MAP, and _COMPILED_PATTERNS.
    Called once on first parse request.
    """
    global _TEMPLATES_LOADED  # noqa: PLW0603

    if _TEMPLATES_LOADED:
        return

    yaml_files = list(_TEMPLATES_DIR.glob("*.yaml"))
    if not yaml_files:
        logger.warning("No bank YAML templates found in %s", _TEMPLATES_DIR)
        _TEMPLATES_LOADED = True
        return

    for yaml_path in yaml_files:
        try:
            with open(yaml_path, encoding="utf-8") as f:
                data = yaml.safe_load(f)

            if not data or "bank" not in data:
                logger.warning("Skipping invalid template: %s", yaml_path.name)
                continue

            bank_name = data["bank"]
            sender_ids = data.get("sender_ids", [])
            raw_patterns = data.get("patterns", [])

            patterns: list[PatternConfig] = []
            for idx, p in enumerate(raw_patterns):
                pattern = PatternConfig(
                    type=p["type"],
                    regex=p["regex"],
                    fields=p.get("fields", []),
                    priority=p.get("priority", idx),
                )
                patterns.append(pattern)

                # Pre-compile regex
                try:
                    compiled = re.compile(pattern.regex, re.IGNORECASE | re.DOTALL)
                    _COMPILED_PATTERNS[(bank_name, idx)] = compiled
                except re.error as exc:
                    logger.error(
                        "Invalid regex in %s pattern %d: %s",
                        yaml_path.name,
                        idx,
                        exc,
                    )

            template = BankTemplate(
                bank=bank_name,
                sender_ids=sender_ids,
                patterns=patterns,
            )
            _BANK_TEMPLATES[bank_name] = template

            # Map sender IDs to bank name
            for sid in sender_ids:
                _SENDER_BANK_MAP[sid.upper()] = bank_name

            logger.info(
                "Loaded %d patterns for %s (%d sender IDs)",
                len(patterns),
                bank_name,
                len(sender_ids),
            )

        except Exception as exc:
            logger.error("Failed to load template %s: %s", yaml_path.name, exc)

    _TEMPLATES_LOADED = True
    logger.info(
        "Loaded %d bank templates, %d total patterns",
        len(_BANK_TEMPLATES),
        len(_COMPILED_PATTERNS),
    )


def _detect_bank_from_sender(sender: str | None) -> str | None:
    """Map an SMS sender ID to a bank name.

    Args:
        sender: SMS sender ID (e.g. "VM-HDFCBK").

    Returns:
        Bank name if recognized, None otherwise.
    """
    if not sender:
        return None
    return _SENDER_BANK_MAP.get(sender.upper())


def _detect_bank_from_text(sms_text: str) -> str | None:
    """Try to detect bank name from SMS body text.

    Args:
        sms_text: Raw SMS text.

    Returns:
        Bank name if detected, None otherwise.
    """
    text_upper = sms_text.upper()
    bank_keywords: dict[str, list[str]] = {
        "HDFC": ["HDFC"],
        "SBI": ["SBI", "STATE BANK"],
        "ICICI": ["ICICI"],
        "Axis": ["AXIS BANK", "AXIS BK"],
        "Kotak": ["KOTAK"],
    }
    for bank_name, keywords in bank_keywords.items():
        for kw in keywords:
            if kw in text_upper:
                return bank_name
    return None


def _parse_date(date_str: str) -> datetime | None:
    """Try multiple date formats common in Indian bank SMS.

    Args:
        date_str: Raw date string from regex match.

    Returns:
        Parsed datetime, or None if no format matches.
    """
    formats = [
        "%d-%m-%y",       # 15-01-25
        "%d-%m-%Y",       # 15-01-2025
        "%d-%b-%y",       # 15-Jan-25
        "%d-%b-%Y",       # 15-Jan-2025
        "%Y-%m-%d",       # 2025-01-15
        "%d/%m/%y",       # 15/01/25
        "%d/%m/%Y",       # 15/01/2025
        "%d%b%y",         # 15Jan25
    ]
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    return None


class RegexParser(BaseParser):
    """Layer 1 parser using bank-specific YAML regex templates.

    Loads templates on first use. Tries bank-specific patterns first
    (if bank is identified), then falls back to generic patterns.
    """

    def __init__(self) -> None:
        """Initialize and ensure templates are loaded."""
        _load_templates()

    def parse(self, sms_text: str, sender: str | None = None) -> ParseResult:
        """Parse SMS using regex patterns from bank YAML templates.

        Strategy:
        1. Detect bank from sender ID or SMS text.
        2. Try bank-specific patterns in priority order.
        3. Fall back to generic patterns if no match.
        4. Compute confidence based on extracted fields.

        Args:
            sms_text: Raw SMS body text.
            sender: SMS sender ID for bank detection.

        Returns:
            ParseResult with extracted data and confidence score.
        """
        result = ParseResult(raw_sms=sms_text)

        # Detect bank
        bank_name = _detect_bank_from_sender(sender) or _detect_bank_from_text(sms_text)

        # Build ordered list of templates to try
        templates_to_try: list[BankTemplate] = []
        if bank_name and bank_name in _BANK_TEMPLATES:
            templates_to_try.append(_BANK_TEMPLATES[bank_name])
            result.bank_name = bank_name

        # Always try generic as fallback
        if "Generic" in _BANK_TEMPLATES:
            templates_to_try.append(_BANK_TEMPLATES["Generic"])

        for template in templates_to_try:
            match_result = self._try_template(sms_text, template)
            if match_result is not None:
                return match_result

        # No patterns matched — return low-confidence result
        result.confidence_score = 0.10
        result.apply_confidence_caps()
        return result

    def _try_template(
        self,
        sms_text: str,
        template: BankTemplate,
    ) -> ParseResult | None:
        """Try all patterns in a bank template against the SMS text.

        Args:
            sms_text: Raw SMS body.
            template: Bank template with ordered patterns.

        Returns:
            ParseResult if a pattern matches, None otherwise.
        """
        for idx, pattern_config in enumerate(template.patterns):
            compiled = _COMPILED_PATTERNS.get((template.bank, idx))
            if compiled is None:
                continue

            match = compiled.search(sms_text)
            if match is None:
                continue

            return self._build_result(sms_text, template, pattern_config, match)

        return None

    def _build_result(
        self,
        sms_text: str,
        template: BankTemplate,
        pattern: PatternConfig,
        match: re.Match[str],
    ) -> ParseResult:
        """Build a ParseResult from a successful regex match.

        Args:
            sms_text: Original SMS text.
            template: Bank template that matched.
            pattern: Specific pattern that matched.
            match: Regex match object with named groups.

        Returns:
            ParseResult with extracted fields and computed confidence.
        """
        groups = match.groupdict()

        # Extract amount
        amount = clean_amount(groups.get("amount", ""))

        # Extract balance
        balance = clean_amount(groups.get("balance", ""))

        # Extract account
        account_raw = groups.get("account")
        account = f"XX{account_raw}" if account_raw else None

        # Extract merchant — clean up trailing whitespace
        merchant = groups.get("merchant")
        if merchant:
            merchant = merchant.strip().rstrip(",;.")

        # Extract date
        date_str = groups.get("date")
        timestamp = _parse_date(date_str) if date_str else None

        # Extract reference
        ref = groups.get("ref")
        if ref:
            ref = ref.strip()

        # Compute confidence
        confidence = self._compute_confidence(
            txn_type=pattern.type,
            amount=amount,
            account=account,
            merchant=merchant,
            balance=balance,
        )

        result = ParseResult(
            raw_sms=sms_text,
            type=pattern.type,
            amount=amount,
            currency="INR",
            account_number=account,
            merchant=merchant,
            balance_after=balance,
            bank_name=template.bank,
            transaction_ref=ref,
            timestamp=timestamp,
            confidence_score=confidence,
            parser_layer="regex",
        )

        result.apply_confidence_caps()
        return result

    def _compute_confidence(
        self,
        txn_type: Literal["credit", "debit", "reversal", "transfer"],
        amount: Decimal | None,
        account: str | None,
        merchant: str | None,
        balance: Decimal | None,
    ) -> float:
        """Compute confidence score based on which fields were extracted.

        Scoring rules per spec:
        - All key fields extracted → 0.90–1.00
        - Missing balance/merchant → 0.75–0.89
        - Amount not found → capped at 0.30

        Args:
            txn_type: Detected transaction type.
            amount: Extracted amount.
            account: Extracted account number.
            merchant: Extracted merchant name.
            balance: Extracted balance after transaction.

        Returns:
            Confidence score between 0.0 and 1.0.
        """
        if amount is None:
            return 0.25

        score = 0.75  # Base score for having amount + type

        if account:
            score += 0.05
        if merchant:
            score += 0.08
        if balance:
            score += 0.07
        # Bonus for having a recognized transaction type
        if txn_type in ("credit", "debit", "reversal", "transfer"):
            score += 0.05

        return min(score, 1.0)
