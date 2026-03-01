"""Base parser types and abstract interface.

Defines ParseResult dataclass and the abstract parser layer contract.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Literal


@dataclass
class ParseResult:
    """Structured output from parsing a single bank SMS message.

    Attributes:
        type: Transaction direction — credit, debit, reversal, transfer, or unknown.
        amount: Parsed monetary amount, None if extraction failed.
        currency: Normalized currency code (e.g. "INR").
        account_number: Masked account number (e.g. "XX1234").
        merchant: Merchant or payee name, if found.
        balance_after: Account balance after transaction, if present in SMS.
        bank_name: Identified bank name.
        transaction_ref: UPI ref, cheque number, or other reference ID.
        timestamp: When the transaction occurred (not when SMS arrived).
        confidence_score: 0.0–1.0 indicating parse reliability.
        parser_layer: Which parsing layer produced this result.
        raw_sms: The original SMS text that was parsed.
    """

    raw_sms: str
    type: Literal["credit", "debit", "reversal", "transfer", "unknown"] = "unknown"
    amount: Decimal | None = None
    currency: str = "INR"
    account_number: str | None = None
    merchant: str | None = None
    balance_after: Decimal | None = None
    bank_name: str | None = None
    transaction_ref: str | None = None
    timestamp: datetime | None = None
    confidence_score: float = 0.0
    parser_layer: Literal["regex", "nlp", "llm", "failed"] = "failed"

    def apply_confidence_caps(self) -> None:
        """Apply confidence scoring rules per spec.

        - Amount not found → capped at 0.30
        - type="unknown" → capped at 0.20
        """
        if self.amount is None:
            self.confidence_score = min(self.confidence_score, 0.30)
        if self.type == "unknown":
            self.confidence_score = min(self.confidence_score, 0.20)

    @property
    def needs_review(self) -> bool:
        """Return True if confidence is below the auto-accept threshold."""
        _AUTO_ACCEPT_THRESHOLD = 0.75
        return self.confidence_score < _AUTO_ACCEPT_THRESHOLD


@dataclass
class PatternConfig:
    """A single regex pattern from a bank YAML template.

    Attributes:
        type: Transaction type this pattern matches.
        regex: The regex pattern string with named groups.
        fields: List of named group keys expected in the match.
        priority: Lower number = tried first.
    """

    type: Literal["credit", "debit", "reversal", "transfer"]
    regex: str
    fields: list[str] = field(default_factory=list)
    priority: int = 0


@dataclass
class BankTemplate:
    """Collection of patterns for a specific bank.

    Attributes:
        bank: Bank identifier name.
        sender_ids: Known SMS sender IDs for this bank.
        patterns: Ordered list of regex patterns to try.
    """

    bank: str
    sender_ids: list[str] = field(default_factory=list)
    patterns: list[PatternConfig] = field(default_factory=list)


class BaseParser(ABC):
    """Abstract interface for a parser layer.

    Each layer receives raw SMS text and returns a ParseResult.
    Layers are tried in order; a result with sufficient confidence
    short-circuits the pipeline.
    """

    @abstractmethod
    def parse(self, sms_text: str, sender: str | None = None) -> ParseResult:
        """Parse a single SMS message into structured data.

        Args:
            sms_text: Raw SMS body text.
            sender: SMS sender ID (e.g. "VM-HDFCBK"), used for bank detection.

        Returns:
            ParseResult with extracted fields and confidence score.
        """
        ...
