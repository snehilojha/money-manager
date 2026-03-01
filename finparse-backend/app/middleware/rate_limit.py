"""Rate limiting middleware using slowapi.

Limits per spec:
- /auth/login: 5/min
- /auth/register: 3/min
- /sms/batch: 10/min
- Other write endpoints: 30/min
- Read endpoints: 100/min
All limits are per client IP.
"""

import logging

from fastapi import FastAPI, Request, Response
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

logger = logging.getLogger(__name__)


def _key_func(request: Request) -> str:
    """Extract client IP for rate limiting.

    Args:
        request: Incoming FastAPI request.

    Returns:
        Client IP address string.
    """
    return get_remote_address(request)


# Global limiter instance
limiter = Limiter(key_func=_key_func, default_limits=["100/minute"])


def setup_rate_limiting(app: FastAPI) -> None:
    """Attach rate limiter to the FastAPI application.

    Args:
        app: FastAPI application instance.
    """
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    logger.info("Rate limiting middleware configured")
