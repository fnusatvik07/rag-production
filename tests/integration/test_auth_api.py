"""Integration tests for auth endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

import rag_pipeline.auth as auth_module
from rag_pipeline.api import app, settings
from rag_pipeline.auth import _users


@pytest.fixture(autouse=True)
def _enable_auth(monkeypatch):
    """Enable auth for all tests in this module, clean up after."""
    monkeypatch.setattr(settings, "auth_enabled", True)
    _users.clear()
    yield


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestLoginEndpoint:
    @pytest.mark.asyncio
    async def test_login_default_admin(self, client):
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},  # pragma: allowlist secret
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client):
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "wrong"},  # pragma: allowlist secret
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client):
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "nobody", "password": "anything"},  # pragma: allowlist secret
        )
        assert resp.status_code == 401


class TestProtectedEndpoints:
    @pytest.mark.asyncio
    async def test_documents_requires_auth(self, client):
        resp = await client.get("/api/v1/documents")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_documents_with_token(self, client):
        # Login first
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},  # pragma: allowlist secret
        )
        token = login_resp.json()["access_token"]

        # Access protected endpoint
        resp = await client.get(
            "/api/v1/documents",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_chat_requires_auth(self, client):
        resp = await client.post(
            "/api/v1/chat",
            json={"question": "test"},
        )
        assert resp.status_code == 401


class TestAPIKeyAuth:
    @pytest.fixture(autouse=True)
    def _setup_api_keys(self, monkeypatch):
        """Monkeypatch _get_settings to return settings with API keys."""
        original_get_settings = auth_module._get_settings

        def patched_get_settings():
            s = original_get_settings()
            s.api_keys = ["test-key-123:admin", "read-key:readonly"]
            return s

        monkeypatch.setattr(auth_module, "_get_settings", patched_get_settings)

    @pytest.mark.asyncio
    async def test_valid_api_key(self, client):
        resp = await client.get(
            "/api/v1/documents",
            headers={"X-API-Key": "test-key-123"},
        )
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_invalid_api_key(self, client):
        resp = await client.get(
            "/api/v1/documents",
            headers={"X-API-Key": "wrong-key"},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_readonly_key_cannot_delete(self, client):
        resp = await client.delete(
            "/api/v1/documents/fake-id",
            headers={"X-API-Key": "read-key"},
        )
        assert resp.status_code == 403


class TestMeEndpoint:
    @pytest.mark.asyncio
    async def test_me_with_token(self, client):
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},  # pragma: allowlist secret
        )
        token = login_resp.json()["access_token"]

        resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == "admin"
        assert data["role"] == "admin"

    @pytest.mark.asyncio
    async def test_me_without_token(self, client):
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401


class TestHealthNoAuth:
    @pytest.mark.asyncio
    async def test_health_always_accessible(self, client):
        """Health endpoint should never require auth."""
        resp = await client.get("/api/health")
        assert resp.status_code == 200
