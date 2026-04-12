"""Locust load tests for the DocuMind RAG API.

Run with:
    locust -f tests/load/locustfile.py --host http://localhost:8000

Or headless:
    locust -f tests/load/locustfile.py --host http://localhost:8000 \
           --headless -u 10 -r 2 -t 60s --csv results/load_test

Scenarios:
    - HealthCheckUser:   hits /api/health (lightweight, baseline latency)
    - ReaderUser:        lists documents, reads document files
    - ChatUser:          sends chat questions (main LLM-bound endpoint)
    - AuthenticatedUser: logs in, then uses token for chat + docs (full workflow)
"""

from __future__ import annotations

import os
import random

from locust import HttpUser, between, tag, task

# Sample questions for chat endpoint
QUESTIONS = [
    "What are the key financial highlights?",
    "Summarize the main findings of the document.",
    "What risks are mentioned in the report?",
    "Explain the methodology used in the study.",
    "What are the conclusions and recommendations?",
    "How does this compare to previous quarters?",
    "What are the main revenue drivers?",
    "Describe the competitive landscape mentioned.",
    "What regulatory changes are discussed?",
    "What is the outlook for next year?",
]


class HealthCheckUser(HttpUser):
    """Lightweight user that only hits the health endpoint.

    Use to establish baseline latency and max throughput of the framework
    itself (no LLM calls, no DB queries).
    """

    weight = 1
    wait_time = between(1, 3)

    @tag("health")
    @task
    def check_health(self):
        self.client.get("/api/health", name="/api/health")


class ReaderUser(HttpUser):
    """User that reads documents — list + file retrieval.

    Tests Milvus/metadata performance without LLM calls.
    """

    weight = 2
    wait_time = between(2, 5)

    @tag("read")
    @task(3)
    def list_documents(self):
        self.client.get("/api/v1/documents", name="/api/v1/documents")

    @tag("read")
    @task(1)
    def get_suggestions(self):
        self.client.post(
            "/api/v1/suggestions",
            json={},
            name="/api/v1/suggestions",
        )


class ChatUser(HttpUser):
    """User that sends chat questions — the most expensive endpoint.

    Each request hits OpenAI embeddings + generation. This is where
    latency and cost are highest.
    """

    weight = 3
    wait_time = between(3, 8)

    @tag("chat")
    @task
    def ask_question(self):
        question = random.choice(QUESTIONS)  # noqa: S311
        self.client.post(
            "/api/v1/chat",
            json={"question": question},
            name="/api/v1/chat",
        )


class AuthenticatedUser(HttpUser):
    """Full workflow: login → browse docs → chat.

    Tests the complete authenticated user journey. Requires AUTH_ENABLED=true
    on the target server. Falls back gracefully if auth is disabled.
    """

    weight = 2
    wait_time = between(2, 6)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.token: str | None = None

    def on_start(self):
        """Login and store the JWT token."""
        username = os.environ.get("LOAD_TEST_USER", "admin")
        password = os.environ.get("LOAD_TEST_PASSWORD", "admin123")  # nosec B105
        resp = self.client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": password},
            name="/api/v1/auth/login",
        )
        if resp.status_code == 200:
            self.token = resp.json().get("access_token")

    def _headers(self) -> dict[str, str]:
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}

    @tag("auth", "read")
    @task(3)
    def browse_documents(self):
        self.client.get(
            "/api/v1/documents",
            headers=self._headers(),
            name="/api/v1/documents [auth]",
        )

    @tag("auth", "chat")
    @task(2)
    def chat_with_auth(self):
        question = random.choice(QUESTIONS)  # noqa: S311
        self.client.post(
            "/api/v1/chat",
            json={"question": question},
            headers=self._headers(),
            name="/api/v1/chat [auth]",
        )

    @tag("auth")
    @task(1)
    def check_me(self):
        self.client.get(
            "/api/v1/auth/me",
            headers=self._headers(),
            name="/api/v1/auth/me",
        )
