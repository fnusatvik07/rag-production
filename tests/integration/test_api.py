"""Integration tests for API endpoints — real backend, real Milvus, no mocks."""

import pytest
from httpx import ASGITransport, AsyncClient

from rag_pipeline.api import app, settings


@pytest.fixture(autouse=True)
def _disable_auth(monkeypatch):
    """Auth is disabled for these tests (tested separately in test_auth_api.py)."""
    monkeypatch.setattr(settings, "auth_enabled", False)


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
class TestHealthEndpoint:
    async def test_health_returns_ok(self, client):
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["ok"] is True
        assert "details" in data

    async def test_health_has_milvus_status(self, client):
        resp = await client.get("/api/health")
        details = resp.json()["details"]
        assert "milvus" in details
        assert details["milvus"]["connected"] is True

    async def test_health_has_x_request_id(self, client):
        resp = await client.get("/api/health")
        assert "x-request-id" in resp.headers


@pytest.mark.asyncio
class TestDocumentsEndpoint:
    async def test_list_documents(self, client):
        resp = await client.get("/api/v1/documents")
        assert resp.status_code == 200
        data = resp.json()
        assert "documents" in data
        assert isinstance(data["documents"], list)


@pytest.mark.asyncio
class TestChatEndpoint:
    async def test_chat_returns_answer(self, client):
        resp = await client.post(
            "/api/v1/chat",
            json={"question": "What is this document about?"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "answer" in data
        assert "sources" in data
        assert isinstance(data["answer"], str)
        assert len(data["answer"]) > 0

    async def test_chat_returns_sources(self, client):
        resp = await client.post(
            "/api/v1/chat",
            json={"question": "Summarize the key points"},
        )
        data = resp.json()
        assert isinstance(data["sources"], list)
        if data["sources"]:
            src = data["sources"][0]
            assert "source" in src
            assert "score" in src
            assert "text" in src

    async def test_chat_with_empty_question_raises(self, client):
        """Empty question causes OpenAI to reject the embedding request."""
        import openai

        with pytest.raises((openai.BadRequestError, Exception)):
            await client.post(
                "/api/v1/chat",
                json={"question": ""},
            )


@pytest.mark.asyncio
class TestVersioning:
    async def test_old_api_path_returns_404(self, client):
        resp = await client.get("/api/documents")
        assert resp.status_code == 404

    async def test_v1_path_works(self, client):
        resp = await client.get("/api/v1/documents")
        assert resp.status_code == 200

    async def test_health_is_unversioned(self, client):
        resp = await client.get("/api/health")
        assert resp.status_code == 200


@pytest.mark.asyncio
class TestRequestId:
    async def test_generates_request_id(self, client):
        resp = await client.get("/api/health")
        assert "x-request-id" in resp.headers
        assert len(resp.headers["x-request-id"]) > 0

    async def test_respects_provided_request_id(self, client):
        resp = await client.get(
            "/api/health",
            headers={"X-Request-ID": "my-custom-id-123"},
        )
        assert resp.headers["x-request-id"] == "my-custom-id-123"


@pytest.mark.asyncio
class TestSuggestions:
    async def test_suggestions_returns_list(self, client):
        resp = await client.post(
            "/api/v1/suggestions",
            json={},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "suggestions" in data
        assert isinstance(data["suggestions"], list)
