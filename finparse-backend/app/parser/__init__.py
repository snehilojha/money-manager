"""SMS parser engine — standalone, zero FastAPI dependencies.

This package is a pure input→output engine for parsing bank SMS messages
into structured financial data.
"""

from app.parser.base import ParseResult
from app.parser.engine import ParserEngine

__all__ = ["ParseResult", "ParserEngine"]
