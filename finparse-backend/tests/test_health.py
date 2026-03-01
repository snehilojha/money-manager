"""Tests for the /health endpoint."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_returns_200(client: AsyncClient) -> None:
    """Health endpoint should return 200 with success=True."""
    response = await client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["status"] == "healthy"


@pytest.mark.asyncio
async def test_health_contains_checks(client: AsyncClient) -> None:
    """Health response should include database and redis check results."""
    response = await client.get("/health")

    body = response.json()
    checks = body["data"]["checks"]
    assert "database" in checks
    assert "redis" in checks


@pytest.mark.asyncio
async def test_health_reports_environment(client: AsyncClient) -> None:
    """Health response should report the current environment."""
    response = await client.get("/health")

    body = response.json()
    assert "environment" in body["data"]
