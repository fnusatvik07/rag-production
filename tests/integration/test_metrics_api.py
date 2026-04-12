"""Integration tests for Prometheus /metrics endpoint."""

import pytest
from httpx import ASGITransport, AsyncClient

from rag_pipeline.api import app, settings


@pytest.fixture(autouse=True)
def _disable_auth(monkeypatch):
    monkeypatch.setattr(settings, "auth_enabled", False)


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestMetricsEndpoint:
    @pytest.mark.asyncio
    async def test_metrics_returns_200(self, client):
        resp = await client.get("/metrics")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_metrics_returns_prometheus_format(self, client):
        resp = await client.get("/metrics")
        assert "text/plain" in resp.headers["content-type"]

    @pytest.mark.asyncio
    async def test_metrics_contains_http_metrics(self, client):
        # Make a request first to generate some metrics
        await client.get("/api/health")
        resp = await client.get("/metrics")
        body = resp.text
        assert "http_requests_total" in body
        assert "http_request_duration_seconds" in body

    @pytest.mark.asyncio
    async def test_metrics_contains_llm_metrics(self, client):
        resp = await client.get("/metrics")
        body = resp.text
        assert "llm_requests_total" in body
        assert "llm_cost_dollars_total" in body

    @pytest.mark.asyncio
    async def test_metrics_contains_rag_metrics(self, client):
        resp = await client.get("/metrics")
        body = resp.text
        assert "rag_documents_ingested_total" in body
        assert "rag_chat_questions_total" in body

    @pytest.mark.asyncio
    async def test_metrics_contains_prompt_version(self, client):
        resp = await client.get("/metrics")
        body = resp.text
        assert "rag_prompt_version_info" in body
        assert 'version="v1.0"' in body

    @pytest.mark.asyncio
    async def test_metrics_updates_after_request(self, client):
        """After hitting health, the HTTP counter should include that request."""
        await client.get("/api/health")
        resp = await client.get("/metrics")
        body = resp.text
        assert '/api/health"' in body
