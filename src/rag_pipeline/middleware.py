"""FastAPI middleware for request tracing and logging."""

from __future__ import annotations

import time
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from rag_pipeline.metrics import HTTP_REQUEST_COUNT, HTTP_REQUEST_LATENCY

logger = structlog.stdlib.get_logger("rag_pipeline.middleware")


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attach a unique request_id to every request.

    - Reads X-Request-ID header if provided (e.g., from a load balancer).
    - Otherwise generates a new UUID.
    - Binds request_id to structlog context so every log line in the
      request lifecycle includes it automatically.
    - Returns X-Request-ID in the response header for client correlation.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("x-request-id", uuid.uuid4().hex[:12])

        # Bind to structlog contextvars — all logs during this request get it
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        start = time.perf_counter()

        logger.info(
            "request_started",
            method=request.method,
            path=request.url.path,
        )

        try:
            response = await call_next(request)
        except Exception:
            logger.exception("request_failed")
            raise

        duration_s = time.perf_counter() - start
        duration_ms = round(duration_s * 1000, 1)

        # Prometheus metrics
        path = request.url.path
        HTTP_REQUEST_COUNT.labels(
            method=request.method, path=path, status=response.status_code
        ).inc()
        HTTP_REQUEST_LATENCY.labels(method=request.method, path=path).observe(duration_s)

        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=duration_ms,
        )

        response.headers["X-Request-ID"] = request_id
        return response
