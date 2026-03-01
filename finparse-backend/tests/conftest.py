"""Shared test fixtures for FinParse backend tests.

Provides test database, async client, and auth helpers.
"""

from collections.abc import AsyncGenerator
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import Settings
from app.dependencies import get_cached_settings, get_db, get_redis
from app.main import create_app


@pytest.fixture()
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Provide an async HTTP test client bound to the FastAPI app.

    Bypasses lifespan and mocks DB/Redis to avoid requiring real
    infrastructure in unit tests. Integration tests should use
    docker-compose for real dependencies.
    """
    application = create_app(skip_lifespan=True)

    # Mock settings — avoid spec= so we can set nested attributes freely
    mock_settings = MagicMock()
    mock_settings.environment.value = "development"
    mock_settings.is_development = True

    # Mock DB session — returns 1 for SELECT 1 health check
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar.return_value = 1
    mock_db.execute.return_value = mock_result

    # Mock Redis — returns True for ping
    mock_redis = AsyncMock()
    mock_redis.ping.return_value = True

    async def _mock_db() -> AsyncGenerator[Any, None]:
        yield mock_db

    application.dependency_overrides[get_cached_settings] = lambda: mock_settings
    application.dependency_overrides[get_db] = _mock_db
    application.dependency_overrides[get_redis] = lambda: mock_redis

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    application.dependency_overrides.clear()
