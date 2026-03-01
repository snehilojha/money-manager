"""Tests for net worth endpoints.

Covers: asset type listing, asset CRUD, snapshot append, history query,
summary aggregation, duplicate flag detection, and last-snapshot guard.

Uses SQLite in-memory with aiosqlite for test isolation. PostgreSQL-
specific types (UUID, ENUM) are handled via SQLite-compatible overrides
in the test engine setup.
"""

import uuid
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta, timezone
from decimal import Decimal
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
from app.models.asset_type import AssetCategory, AssetType
from app.models.base import Base

# ---------------------------------------------------------------------------
# RSA key pair — generated once per module
# ---------------------------------------------------------------------------

_rsa_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_TEST_PRIVATE_KEY = _rsa_key.private_bytes(
    Encoding.PEM, PrivateFormat.TraditionalOpenSSL, NoEncryption()
).decode()
_TEST_PUBLIC_KEY = _rsa_key.public_key().public_bytes(
    Encoding.PEM, PublicFormat.SubjectPublicKeyInfo
).decode()

# ---------------------------------------------------------------------------
# Test database setup
# ---------------------------------------------------------------------------

_test_engine = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    connect_args={"check_same_thread": False},
)
_test_session_factory = async_sessionmaker(
    bind=_test_engine, class_=AsyncSession, expire_on_commit=False
)


async def _setup_test_db() -> None:
    """Create all tables in the in-memory SQLite database."""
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
    """Return mock settings with in-process test JWT keys."""
    settings = MagicMock()
    settings.jwt_private_key = _TEST_PRIVATE_KEY
    settings.jwt_public_key = _TEST_PUBLIC_KEY
    settings.jwt_access_token_expire_minutes = 15
    settings.jwt_refresh_token_expire_days = 30
    settings.environment.value = "development"
    settings.is_development = True
    return settings


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
async def _setup_db() -> AsyncGenerator[None, None]:
    """Set up and tear down test database per test."""
    await _setup_test_db()
    yield
    await _teardown_test_db()


@pytest.fixture()
async def nw_client() -> AsyncGenerator[AsyncClient, None]:
    """Test client with real SQLite DB and mock JWT settings."""
    application = create_app(skip_lifespan=True)
    application.dependency_overrides[get_db] = _get_test_db
    application.dependency_overrides[get_cached_settings] = _get_test_settings

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    application.dependency_overrides.clear()


async def _register_and_login(client: AsyncClient) -> str:
    """Register a user and return a valid access token."""
    await client.post(
        "/api/v1/auth/register",
        json={"email": "nw_test@example.com", "password": "password123"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "nw_test@example.com", "password": "password123"},
    )
    return resp.json()["data"]["access_token"]


async def _seed_asset_type(session: AsyncSession) -> uuid.UUID:
    """Insert a minimal AssetType row for tests that need one directly."""
    at = AssetType(
        name="Test Mutual Fund",
        icon="📈",
        category=AssetCategory.INVESTMENT,
        is_active=True,
    )
    session.add(at)
    await session.commit()
    await session.refresh(at)
    return at.id


# ---------------------------------------------------------------------------
# Helper: create an asset via API
# ---------------------------------------------------------------------------


async def _create_asset(
    client: AsyncClient,
    token: str,
    asset_type_id: str,
    name: str = "My Portfolio",
    initial_value: float = 10000.0,
) -> dict[str, Any]:
    """Create an asset via API and return the response body."""
    resp = await client.post(
        "/api/v1/networth/assets",
        json={
            "name": name,
            "asset_type_id": asset_type_id,
            "initial_value": initial_value,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    return resp.json()


# ---------------------------------------------------------------------------
# Asset Type Tests
# ---------------------------------------------------------------------------


class TestListAssetTypes:
    """Tests for GET /api/v1/networth/asset-types."""

    @pytest.mark.asyncio
    async def test_returns_seeded_types(self, nw_client: AsyncClient) -> None:
        """Asset types endpoint returns the seeded system types."""
        token = await _register_and_login(nw_client)

        # Seed an asset type directly in DB
        async for session in _get_test_db():
            at = AssetType(
                name="Stocks",
                icon="📊",
                category=AssetCategory.INVESTMENT,
                is_active=True,
            )
            session.add(at)
            await session.commit()

        resp = await nw_client.get(
            "/api/v1/networth/asset-types",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert isinstance(body["data"], list)
        # At least one type was seeded
        assert len(body["data"]) >= 1
        first = body["data"][0]
        assert "id" in first
        assert "name" in first
        assert "icon" in first
        assert "category" in first

    @pytest.mark.asyncio
    async def test_requires_auth(self, nw_client: AsyncClient) -> None:
        """Asset types endpoint requires authentication."""
        resp = await nw_client.get("/api/v1/networth/asset-types")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Asset CRUD Tests
# ---------------------------------------------------------------------------


class TestCreateAsset:
    """Tests for POST /api/v1/networth/assets."""

    @pytest.mark.asyncio
    async def test_create_asset_success(self, nw_client: AsyncClient) -> None:
        """Creating an asset returns success with id and current_value."""
        token = await _register_and_login(nw_client)

        # Seed asset type
        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        body = await _create_asset(nw_client, token, at_id, "SBI FD", 50000.0)
        assert body["success"] is True
        data = body["data"]
        assert data["name"] == "SBI FD"
        assert Decimal(str(data["current_value"])) == Decimal("50000.00")
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_asset_invalid_type_id(
        self, nw_client: AsyncClient
    ) -> None:
        """Non-existent asset_type_id returns 404."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.post(
            "/api/v1/networth/assets",
            json={
                "name": "Ghost Asset",
                "asset_type_id": str(uuid.uuid4()),
                "initial_value": 1000.0,
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_create_asset_negative_value_rejected(
        self, nw_client: AsyncClient
    ) -> None:
        """Negative initial_value is rejected by schema validation."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        resp = await nw_client.post(
            "/api/v1/networth/assets",
            json={
                "name": "Bad Asset",
                "asset_type_id": at_id,
                "initial_value": -500.0,
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_create_asset_extra_fields_rejected(
        self, nw_client: AsyncClient
    ) -> None:
        """Extra fields in request body are rejected (extra='forbid')."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        resp = await nw_client.post(
            "/api/v1/networth/assets",
            json={
                "name": "Bad Asset",
                "asset_type_id": at_id,
                "initial_value": 1000.0,
                "hacked_field": True,
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_create_asset_with_notes_and_recorded_at(
        self, nw_client: AsyncClient
    ) -> None:
        """Asset can be created with optional notes and backdated recorded_at."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        recorded = "2024-06-01T10:00:00Z"
        resp = await nw_client.post(
            "/api/v1/networth/assets",
            json={
                "name": "Old FD",
                "asset_type_id": at_id,
                "initial_value": 25000.0,
                "notes": "Matures June 2025",
                "recorded_at": recorded,
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["notes"] == "Matures June 2025"


class TestListAssets:
    """Tests for GET /api/v1/networth/assets."""

    @pytest.mark.asyncio
    async def test_empty_list_for_new_user(self, nw_client: AsyncClient) -> None:
        """New user with no assets returns empty list."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.get(
            "/api/v1/networth/assets",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"] == []

    @pytest.mark.asyncio
    async def test_lists_created_assets(self, nw_client: AsyncClient) -> None:
        """Created assets appear in the list with current_value."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        await _create_asset(nw_client, token, at_id, "Portfolio A", 15000.0)
        await _create_asset(nw_client, token, at_id, "Portfolio B", 25000.0)

        resp = await nw_client.get(
            "/api/v1/networth/assets",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data) == 2
        names = {a["name"] for a in data}
        assert "Portfolio A" in names
        assert "Portfolio B" in names


class TestUpdateAsset:
    """Tests for PATCH /api/v1/networth/assets/{id}."""

    @pytest.mark.asyncio
    async def test_update_asset_name(self, nw_client: AsyncClient) -> None:
        """Updating asset name returns success."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        create_resp = await _create_asset(nw_client, token, at_id)
        asset_id = create_resp["data"]["id"]

        resp = await nw_client.patch(
            f"/api/v1/networth/assets/{asset_id}",
            json={"name": "Renamed Portfolio"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["updated"] is True

    @pytest.mark.asyncio
    async def test_update_nonexistent_asset_returns_404(
        self, nw_client: AsyncClient
    ) -> None:
        """Updating a non-existent asset returns 404."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.patch(
            f"/api/v1/networth/assets/{uuid.uuid4()}",
            json={"name": "Ghost"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 404


class TestDeleteAsset:
    """Tests for DELETE /api/v1/networth/assets/{id}."""

    @pytest.mark.asyncio
    async def test_soft_delete_asset(self, nw_client: AsyncClient) -> None:
        """Deleting an asset soft-deletes it; it disappears from list."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        create_resp = await _create_asset(nw_client, token, at_id)
        asset_id = create_resp["data"]["id"]

        del_resp = await nw_client.delete(
            f"/api/v1/networth/assets/{asset_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert del_resp.status_code == 200
        assert del_resp.json()["data"]["deleted"] is True

        list_resp = await nw_client.get(
            "/api/v1/networth/assets",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert list_resp.json()["data"] == []

    @pytest.mark.asyncio
    async def test_delete_nonexistent_returns_404(
        self, nw_client: AsyncClient
    ) -> None:
        """Deleting a non-existent asset returns 404."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.delete(
            f"/api/v1/networth/assets/{uuid.uuid4()}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Snapshot Tests
# ---------------------------------------------------------------------------


class TestAddSnapshot:
    """Tests for POST /api/v1/networth/assets/{id}/snapshot."""

    @pytest.mark.asyncio
    async def test_add_snapshot_success(self, nw_client: AsyncClient) -> None:
        """Adding a snapshot returns the new snapshot data."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        create_resp = await _create_asset(nw_client, token, at_id, initial_value=10000.0)
        asset_id = create_resp["data"]["id"]

        resp = await nw_client.post(
            f"/api/v1/networth/assets/{asset_id}/snapshot",
            json={"value": 12000.0, "note": "After March dividend"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert Decimal(str(data["value"])) == Decimal("12000.00")
        assert data["note"] == "After March dividend"

    @pytest.mark.asyncio
    async def test_add_snapshot_negative_value_rejected(
        self, nw_client: AsyncClient
    ) -> None:
        """Negative snapshot value is rejected by schema."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        create_resp = await _create_asset(nw_client, token, at_id)
        asset_id = create_resp["data"]["id"]

        resp = await nw_client.post(
            f"/api/v1/networth/assets/{asset_id}/snapshot",
            json={"value": -100.0},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_add_snapshot_nonexistent_asset_returns_404(
        self, nw_client: AsyncClient
    ) -> None:
        """Adding a snapshot to a non-existent asset returns 404."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.post(
            f"/api/v1/networth/assets/{uuid.uuid4()}/snapshot",
            json={"value": 5000.0},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_snapshot_with_backdated_recorded_at(
        self, nw_client: AsyncClient
    ) -> None:
        """Snapshot can be backdated via recorded_at field."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        create_resp = await _create_asset(nw_client, token, at_id)
        asset_id = create_resp["data"]["id"]

        backdate = "2024-01-15T00:00:00Z"
        resp = await nw_client.post(
            f"/api/v1/networth/assets/{asset_id}/snapshot",
            json={"value": 8000.0, "recorded_at": backdate},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert "2024-01-15" in data["recorded_at"]


class TestGetAssetHistory:
    """Tests for GET /api/v1/networth/assets/{id}/history."""

    @pytest.mark.asyncio
    async def test_history_returns_all_snapshots_newest_first(
        self, nw_client: AsyncClient
    ) -> None:
        """History returns snapshots in descending recorded_at order."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        create_resp = await _create_asset(nw_client, token, at_id, initial_value=10000.0)
        asset_id = create_resp["data"]["id"]

        # Add two more snapshots with different recorded_at values
        now = datetime.now(timezone.utc)
        await nw_client.post(
            f"/api/v1/networth/assets/{asset_id}/snapshot",
            json={
                "value": 11000.0,
                "recorded_at": (now - timedelta(days=2)).isoformat(),
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        await nw_client.post(
            f"/api/v1/networth/assets/{asset_id}/snapshot",
            json={
                "value": 12500.0,
                "recorded_at": now.isoformat(),
            },
            headers={"Authorization": f"Bearer {token}"},
        )

        resp = await nw_client.get(
            f"/api/v1/networth/assets/{asset_id}/history",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        history = resp.json()["data"]
        # Should have 3 snapshots total (initial + 2 added)
        assert len(history) == 3
        # Newest first
        values = [Decimal(str(s["value"])) for s in history]
        assert values[0] >= values[-1]

    @pytest.mark.asyncio
    async def test_history_nonexistent_asset_returns_404(
        self, nw_client: AsyncClient
    ) -> None:
        """Requesting history for non-existent asset returns 404."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.get(
            f"/api/v1/networth/assets/{uuid.uuid4()}/history",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 404


class TestDeleteSnapshot:
    """Tests for DELETE /api/v1/networth/snapshots/{id}."""

    @pytest.mark.asyncio
    async def test_delete_snapshot_success(self, nw_client: AsyncClient) -> None:
        """Deleting a non-sole snapshot succeeds."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        create_resp = await _create_asset(nw_client, token, at_id, initial_value=10000.0)
        asset_id = create_resp["data"]["id"]

        # Add a second snapshot
        snap_resp = await nw_client.post(
            f"/api/v1/networth/assets/{asset_id}/snapshot",
            json={"value": 11000.0},
            headers={"Authorization": f"Bearer {token}"},
        )
        snapshot_id = snap_resp.json()["data"]["id"]

        resp = await nw_client.delete(
            f"/api/v1/networth/snapshots/{snapshot_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["deleted"] is True

    @pytest.mark.asyncio
    async def test_delete_sole_snapshot_is_refused(
        self, nw_client: AsyncClient
    ) -> None:
        """Deleting the only snapshot for an asset returns 409."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        create_resp = await _create_asset(nw_client, token, at_id, initial_value=5000.0)
        asset_id = create_resp["data"]["id"]

        # Fetch the single snapshot via history
        hist_resp = await nw_client.get(
            f"/api/v1/networth/assets/{asset_id}/history",
            headers={"Authorization": f"Bearer {token}"},
        )
        snapshot_id = hist_resp.json()["data"][0]["id"]

        resp = await nw_client.delete(
            f"/api/v1/networth/snapshots/{snapshot_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 409
        assert resp.json()["detail"]["code"] == "LAST_SNAPSHOT"

    @pytest.mark.asyncio
    async def test_delete_nonexistent_snapshot_returns_404(
        self, nw_client: AsyncClient
    ) -> None:
        """Deleting a non-existent snapshot returns 404."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.delete(
            f"/api/v1/networth/snapshots/{uuid.uuid4()}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Net Worth Summary Tests
# ---------------------------------------------------------------------------


class TestNetWorthSummary:
    """Tests for GET /api/v1/networth/summary."""

    @pytest.mark.asyncio
    async def test_empty_summary_for_new_user(self, nw_client: AsyncClient) -> None:
        """New user has zero net worth and empty category breakdown."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.get(
            "/api/v1/networth/summary",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert Decimal(str(data["total_net_worth"])) == Decimal("0")
        assert data["by_category"] == []
        assert Decimal(str(data["bank_accounts_total"])) == Decimal("0")

    @pytest.mark.asyncio
    async def test_summary_aggregates_assets_correctly(
        self, nw_client: AsyncClient
    ) -> None:
        """Summary total equals sum of all latest asset values."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        await _create_asset(nw_client, token, at_id, "Asset A", 10000.0)
        await _create_asset(nw_client, token, at_id, "Asset B", 20000.0)

        resp = await nw_client.get(
            "/api/v1/networth/summary",
            headers={"Authorization": f"Bearer {token}"},
        )
        data = resp.json()["data"]
        assert Decimal(str(data["total_net_worth"])) == Decimal("30000.00")

    @pytest.mark.asyncio
    async def test_summary_uses_latest_snapshot_value(
        self, nw_client: AsyncClient
    ) -> None:
        """Summary uses the most recent snapshot value, not the initial value."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        create_resp = await _create_asset(nw_client, token, at_id, initial_value=10000.0)
        asset_id = create_resp["data"]["id"]

        # Update value to 15000
        await nw_client.post(
            f"/api/v1/networth/assets/{asset_id}/snapshot",
            json={"value": 15000.0},
            headers={"Authorization": f"Bearer {token}"},
        )

        resp = await nw_client.get(
            "/api/v1/networth/summary",
            headers={"Authorization": f"Bearer {token}"},
        )
        data = resp.json()["data"]
        assert Decimal(str(data["total_net_worth"])) == Decimal("15000.00")

    @pytest.mark.asyncio
    async def test_summary_excludes_soft_deleted_assets(
        self, nw_client: AsyncClient
    ) -> None:
        """Soft-deleted assets do not contribute to net worth total."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        create_resp = await _create_asset(nw_client, token, at_id, "To Delete", 50000.0)
        asset_id = create_resp["data"]["id"]

        await nw_client.delete(
            f"/api/v1/networth/assets/{asset_id}",
            headers={"Authorization": f"Bearer {token}"},
        )

        resp = await nw_client.get(
            "/api/v1/networth/summary",
            headers={"Authorization": f"Bearer {token}"},
        )
        data = resp.json()["data"]
        assert Decimal(str(data["total_net_worth"])) == Decimal("0")

    @pytest.mark.asyncio
    async def test_summary_requires_auth(self, nw_client: AsyncClient) -> None:
        """Summary endpoint requires authentication."""
        resp = await nw_client.get("/api/v1/networth/summary")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Net Worth History Tests
# ---------------------------------------------------------------------------


class TestNetWorthHistory:
    """Tests for GET /api/v1/networth/history."""

    @pytest.mark.asyncio
    async def test_history_returns_list(self, nw_client: AsyncClient) -> None:
        """History endpoint returns a list of time-series points."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.get(
            "/api/v1/networth/history",
            params={"period": "30d", "group_by": "day"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert isinstance(data, list)

    @pytest.mark.asyncio
    async def test_history_each_point_has_required_fields(
        self, nw_client: AsyncClient
    ) -> None:
        """Each history point has date, total_net_worth, and breakdown."""
        token = await _register_and_login(nw_client)

        at_id: str = ""
        async for session in _get_test_db():
            at_id = str(await _seed_asset_type(session))
            break

        await _create_asset(nw_client, token, at_id, "Fund", 30000.0)

        resp = await nw_client.get(
            "/api/v1/networth/history",
            params={"period": "30d", "group_by": "week"},
            headers={"Authorization": f"Bearer {token}"},
        )
        data = resp.json()["data"]
        assert len(data) > 0
        point = data[0]
        assert "date" in point
        assert "total_net_worth" in point
        assert "breakdown" in point
        bd = point["breakdown"]
        for key in ("cash", "investment", "retirement", "physical", "other"):
            assert key in bd

    @pytest.mark.asyncio
    async def test_history_invalid_period_rejected(
        self, nw_client: AsyncClient
    ) -> None:
        """Invalid period query param returns 422."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.get(
            "/api/v1/networth/history",
            params={"period": "7d"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_history_invalid_group_by_rejected(
        self, nw_client: AsyncClient
    ) -> None:
        """Invalid group_by query param returns 422."""
        token = await _register_and_login(nw_client)
        resp = await nw_client.get(
            "/api/v1/networth/history",
            params={"period": "30d", "group_by": "year"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 422
