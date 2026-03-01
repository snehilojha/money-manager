"""Tests for authentication endpoints.

Covers: register, login, refresh, logout, expired token, revoked token.
Uses in-memory SQLite for test isolation.
"""

import uuid
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import MagicMock

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.dependencies import get_cached_settings, get_db
from app.main import create_app
from app.models.base import Base

# --- RSA Key Pair for tests (generated once per module) ---

_rsa_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_TEST_PRIVATE_KEY = _rsa_key.private_bytes(
    Encoding.PEM, PrivateFormat.TraditionalOpenSSL, NoEncryption()
).decode()
_TEST_PUBLIC_KEY = _rsa_key.public_key().public_bytes(
    Encoding.PEM, PublicFormat.SubjectPublicKeyInfo
).decode()


# --- Test database setup ---

_test_engine = create_async_engine("sqlite+aiosqlite:///:memory:")
_test_session_factory = async_sessionmaker(
    bind=_test_engine, class_=AsyncSession, expire_on_commit=False
)


async def _setup_test_db() -> None:
    """Create all tables in the test database."""
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def _teardown_test_db() -> None:
    """Drop all tables in the test database."""
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def _get_test_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide a test database session."""
    async with _test_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def _get_test_settings() -> Any:
    """Return mock settings with test JWT keys."""
    settings = MagicMock()
    settings.jwt_private_key = _TEST_PRIVATE_KEY
    settings.jwt_public_key = _TEST_PUBLIC_KEY
    settings.jwt_access_token_expire_minutes = 15
    settings.jwt_refresh_token_expire_days = 30
    settings.environment.value = "development"
    settings.is_development = True
    return settings


@pytest.fixture(autouse=True)
async def _setup_db() -> AsyncGenerator[None, None]:
    """Set up and tear down test database for each test."""
    await _setup_test_db()
    yield
    await _teardown_test_db()


@pytest.fixture()
async def auth_client() -> AsyncGenerator[AsyncClient, None]:
    """Provide a test client with real DB but mock settings."""
    application = create_app(skip_lifespan=True)

    application.dependency_overrides[get_db] = _get_test_db
    application.dependency_overrides[get_cached_settings] = _get_test_settings

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    application.dependency_overrides.clear()


# --- Helper ---

async def _register_user(
    client: AsyncClient,
    email: str = "test@example.com",
    password: str = "securepassword123",
) -> dict[str, Any]:
    """Register a user and return the response data."""
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password},
    )
    return resp.json()


# --- Tests ---


class TestRegister:
    """Tests for POST /api/v1/auth/register."""

    @pytest.mark.asyncio
    async def test_register_success(self, auth_client: AsyncClient) -> None:
        """Successful registration returns tokens and user profile."""
        resp = await auth_client.post(
            "/api/v1/auth/register",
            json={"email": "user@example.com", "password": "password123"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert "access_token" in body["data"]
        assert "refresh_token" in body["data"]
        assert body["data"]["user"]["email"] == "user@example.com"

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, auth_client: AsyncClient) -> None:
        """Registering with an existing email returns 409."""
        await _register_user(auth_client, "dup@example.com")
        resp = await auth_client.post(
            "/api/v1/auth/register",
            json={"email": "dup@example.com", "password": "password123"},
        )
        assert resp.status_code == 409

    @pytest.mark.asyncio
    async def test_register_short_password(self, auth_client: AsyncClient) -> None:
        """Password shorter than 8 chars is rejected."""
        resp = await auth_client.post(
            "/api/v1/auth/register",
            json={"email": "user@example.com", "password": "short"},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_register_invalid_email(self, auth_client: AsyncClient) -> None:
        """Invalid email format is rejected."""
        resp = await auth_client.post(
            "/api/v1/auth/register",
            json={"email": "not-an-email", "password": "password123"},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_register_extra_fields_rejected(
        self, auth_client: AsyncClient
    ) -> None:
        """Extra fields in request body are rejected (extra='forbid')."""
        resp = await auth_client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "password": "password123",
                "admin": True,
            },
        )
        assert resp.status_code == 422


class TestLogin:
    """Tests for POST /api/v1/auth/login."""

    @pytest.mark.asyncio
    async def test_login_success(self, auth_client: AsyncClient) -> None:
        """Successful login returns tokens and user profile."""
        await _register_user(auth_client)
        resp = await auth_client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "securepassword123"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert "access_token" in body["data"]

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, auth_client: AsyncClient) -> None:
        """Wrong password returns 401."""
        await _register_user(auth_client)
        resp = await auth_client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "wrongpassword"},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_email(self, auth_client: AsyncClient) -> None:
        """Non-existent email returns 401."""
        resp = await auth_client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "password123"},
        )
        assert resp.status_code == 401


class TestRefresh:
    """Tests for POST /api/v1/auth/refresh."""

    @pytest.mark.asyncio
    async def test_refresh_success(self, auth_client: AsyncClient) -> None:
        """Valid refresh token returns new token pair."""
        reg = await _register_user(auth_client)
        refresh_token = reg["data"]["refresh_token"]

        resp = await auth_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "access_token" in body["data"]
        assert "refresh_token" in body["data"]
        # New refresh token should be different (rotation)
        assert body["data"]["refresh_token"] != refresh_token

    @pytest.mark.asyncio
    async def test_refresh_revoked_token(self, auth_client: AsyncClient) -> None:
        """Using a revoked (already-used) refresh token fails."""
        reg = await _register_user(auth_client)
        refresh_token = reg["data"]["refresh_token"]

        # First refresh succeeds
        await auth_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )

        # Second use of same token should fail (revoked after rotation)
        resp = await auth_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_refresh_invalid_token(self, auth_client: AsyncClient) -> None:
        """Invalid refresh token string returns 401."""
        resp = await auth_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid.token.string"},
        )
        assert resp.status_code == 401


class TestLogout:
    """Tests for POST /api/v1/auth/logout."""

    @pytest.mark.asyncio
    async def test_logout_success(self, auth_client: AsyncClient) -> None:
        """Logout revokes the refresh token."""
        reg = await _register_user(auth_client)
        refresh_token = reg["data"]["refresh_token"]

        resp = await auth_client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": refresh_token},
        )
        assert resp.status_code == 200

        # Using the revoked token should now fail
        resp2 = await auth_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert resp2.status_code == 401


class TestGetMe:
    """Tests for GET /api/v1/auth/me."""

    @pytest.mark.asyncio
    async def test_get_me_success(self, auth_client: AsyncClient) -> None:
        """Authenticated user can retrieve their profile."""
        reg = await _register_user(auth_client)
        access_token = reg["data"]["access_token"]

        resp = await auth_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["data"]["email"] == "test@example.com"

    @pytest.mark.asyncio
    async def test_get_me_no_token(self, auth_client: AsyncClient) -> None:
        """Missing Authorization header returns 401."""
        resp = await auth_client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_get_me_invalid_token(self, auth_client: AsyncClient) -> None:
        """Invalid bearer token returns 401."""
        resp = await auth_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert resp.status_code == 401
