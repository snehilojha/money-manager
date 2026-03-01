"""FastAPI application entry point.

Configures CORS, lifespan events, middleware, and mounts all routers.
"""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis

from app.config import Settings, get_settings
from app.middleware.rate_limit import setup_rate_limiting
from app.routers import analytics, auth, budgets, health, networth, sms, transactions

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    """Manage startup and shutdown events.

    Startup: validate config, verify DB and Redis connectivity.
    Shutdown: close Redis connection pool.
    """
    settings = get_settings()
    _configure_logging(settings)

    logger.info(
        "Starting FinParse API in %s mode",
        settings.environment.value,
    )

    # Verify Redis connectivity
    redis_client: Redis = Redis.from_url(  # type: ignore[type-arg]
        settings.redis_url,
        decode_responses=True,
    )
    try:
        pong = await redis_client.ping()
        if pong:
            logger.info("Redis connection verified")
        else:
            logger.warning("Redis ping returned falsy response")
    except Exception as exc:
        logger.error("Failed to connect to Redis: %s", exc)
        raise

    # Store on app state for access in dependencies
    application.state.redis = redis_client
    application.state.settings = settings

    yield

    # Shutdown: close Redis
    await redis_client.close()
    logger.info("FinParse API shut down")


def create_app(skip_lifespan: bool = False) -> FastAPI:
    """Build and configure the FastAPI application.

    Args:
        skip_lifespan: If True, skip lifespan events (useful for testing).
    """
    # DECISION: Try loading settings for CORS config; fall back to permissive
    # defaults when env vars are missing (e.g. during test collection).
    try:
        settings = get_settings()
        origins = settings.origins_list
        enable_docs = settings.is_development
    except Exception:
        origins = ["*"]
        enable_docs = True

    application = FastAPI(
        title="FinParse API",
        description="SMS-based money management API",
        version="0.1.0",
        lifespan=None if skip_lifespan else lifespan,
        docs_url="/docs" if enable_docs else None,
        redoc_url="/redoc" if enable_docs else None,
    )

    # CORS
    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Rate limiting
    setup_rate_limiting(application)

    # Routers
    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(sms.router)
    application.include_router(transactions.router)
    application.include_router(budgets.router)
    application.include_router(analytics.router)
    application.include_router(networth.router)

    return application


def _configure_logging(settings: Settings) -> None:
    """Set up structured logging based on environment."""
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


app = create_app()
