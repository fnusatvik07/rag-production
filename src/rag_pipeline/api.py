from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import structlog
from fastapi import APIRouter, Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.security import HTTPAuthorizationCredentials
from prometheus_client import generate_latest
from pydantic import BaseModel
from pypdf import PdfReader
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from rag_pipeline.auth import (
    Role,
    TokenData,
    TokenResponse,
    UserCreate,
    UserInfo,
    authenticate_user,
    create_access_token,
    create_user,
    get_current_user,
)
from rag_pipeline.config import Settings
from rag_pipeline.exceptions import (
    ConfigurationError,
    DocumentNotFoundError,
    IngestionError,
    RAGPipelineError,
    VectorStoreError,
)
from rag_pipeline.guardrails import check_prompt_injection, redact_pii, sanitize_input
from rag_pipeline.logging_config import setup_logging
from rag_pipeline.metrics import REGISTRY
from rag_pipeline.middleware import RequestIdMiddleware
from rag_pipeline.pipeline import RagPipeline
from rag_pipeline.tracing import configure_tracing

# ---------------------------------------------------------------------------
# App + logging
# ---------------------------------------------------------------------------

settings = Settings.from_env()
setup_logging(settings.app_env)
configure_tracing(settings)

logger = structlog.stdlib.get_logger("rag_pipeline.api")

app = FastAPI(title="DocuMind API")

# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------

limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit_default])
app.state.limiter = limiter


async def _rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    logger.warning("rate_limit_exceeded", path=request.url.path, detail=str(exc))
    return JSONResponse(
        status_code=429, content={"detail": "Rate limit exceeded. Try again later."}
    )


app.add_exception_handler(RateLimitExceeded, _rate_limit_handler)  # type: ignore[arg-type]
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(RequestIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://mozilla.github.io"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Exception handlers
# ---------------------------------------------------------------------------


@app.exception_handler(ConfigurationError)
async def _handle_config_error(request: Request, exc: ConfigurationError) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": str(exc)})


@app.exception_handler(DocumentNotFoundError)
async def _handle_doc_not_found(request: Request, exc: DocumentNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(IngestionError)
async def _handle_ingestion_error(request: Request, exc: IngestionError) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": str(exc)})


@app.exception_handler(VectorStoreError)
async def _handle_vectorstore_error(request: Request, exc: VectorStoreError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(RAGPipelineError)
async def _handle_pipeline_error(request: Request, exc: RAGPipelineError) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": str(exc)})


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
UPLOADS_DIR = PROJECT_ROOT / "uploads"
METADATA_FILE = UPLOADS_DIR / "metadata.json"

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}

# ---------------------------------------------------------------------------
# Pipeline singleton
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def get_pipeline() -> RagPipeline:
    cfg = Settings.from_env()
    logger.info("pipeline_init", env=cfg.app_env.value)
    pipeline = RagPipeline(cfg)
    pipeline.store.connect()
    pipeline.store.ensure_collection()
    logger.info("pipeline_ready", collection=settings.milvus_collection)
    return pipeline


# ---------------------------------------------------------------------------
# Metadata helpers
# ---------------------------------------------------------------------------


def _load_metadata() -> dict[str, Any]:
    if not METADATA_FILE.exists():
        return {"documents": []}
    result: dict[str, Any] = json.loads(METADATA_FILE.read_text())
    return result


def _save_metadata(data: dict[str, Any]) -> None:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_FILE.write_text(json.dumps(data, indent=2))


def _find_doc(doc_id: str) -> dict[str, Any] | None:
    for doc in _load_metadata()["documents"]:
        if doc["id"] == doc_id:
            return doc  # type: ignore[no-any-return]
    return None


def _find_doc_by_milvus_doc_id(milvus_doc_id: str) -> dict[str, Any] | None:
    for doc in _load_metadata()["documents"]:
        if doc.get("doc_id") == milvus_doc_id:
            return doc  # type: ignore[no-any-return]
    return None


def _require_pipeline() -> RagPipeline:
    try:
        return get_pipeline()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"RAG backend unavailable: {exc}")


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------


class ChatRequest(BaseModel):
    question: str
    doc_ids: list[str] | None = None


class SuggestionsRequest(BaseModel):
    doc_ids: list[str] | None = None


class LoginRequest(BaseModel):
    username: str
    password: str


# ---------------------------------------------------------------------------
# Auth-aware dependencies — no-op when AUTH_ENABLED=false
# ---------------------------------------------------------------------------


async def _optional_auth(request: Request) -> TokenData | None:
    """Skip auth entirely when disabled; otherwise require any authenticated user."""
    if not settings.auth_enabled:
        return None
    return await get_current_user(
        api_key=request.headers.get("x-api-key"),
        bearer=(
            HTTPAuthorizationCredentials(
                scheme="Bearer",
                credentials=request.headers.get("authorization", "")
                .removeprefix("Bearer ")
                .strip(),
            )
            if request.headers.get("authorization")
            else None
        ),
    )


async def _optional_admin(request: Request) -> TokenData | None:
    if not settings.auth_enabled:
        return None
    user = await _optional_auth(request)
    if user and user.role != Role.admin:
        raise HTTPException(403, f"Admin required, your role: {user.role.value}")
    return user


async def _optional_user(request: Request) -> TokenData | None:
    if not settings.auth_enabled:
        return None
    user = await _optional_auth(request)
    if user and user.role not in (Role.admin, Role.user):
        raise HTTPException(403, f"User role required, your role: {user.role.value}")
    return user


# ---------------------------------------------------------------------------
# Health + metrics endpoints (unversioned — standard practice, no auth)
# ---------------------------------------------------------------------------


@app.get("/api/health")
def health():
    try:
        pipeline = get_pipeline()
        status = pipeline.health()
        return {"ok": status.ok, "details": status.details}
    except Exception as exc:
        return {"ok": False, "details": {"error": str(exc)}}


@app.get("/metrics")
def metrics():
    """Prometheus metrics endpoint — scraped by Prometheus server."""
    data: bytes = generate_latest(REGISTRY)
    return PlainTextResponse(content=data.decode("utf-8"), media_type="text/plain; version=0.0.4")


# ---------------------------------------------------------------------------
# Versioned API router — /api/v1
# ---------------------------------------------------------------------------

v1 = APIRouter(prefix="/api/v1")


# ---------------------------------------------------------------------------
# Auth endpoints (always available, even when auth is disabled)
# ---------------------------------------------------------------------------


@v1.post("/auth/login", response_model=TokenResponse)
@limiter.limit("10/minute")
def login(request: Request, req: LoginRequest):
    user = authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(401, "Invalid username or password")
    token = create_access_token({"sub": user["username"], "role": user["role"].value})
    return TokenResponse(
        access_token=token,
        expires_in=settings.jwt_expiry_minutes * 60,
    )


@v1.post("/auth/register", response_model=UserInfo)
def register(req: UserCreate, _user: TokenData | None = Depends(_optional_admin)):
    return create_user(req.username, req.password, req.role)


@v1.get("/auth/me", response_model=UserInfo)
def me(user: TokenData = Depends(get_current_user)):
    return UserInfo(username=user.sub, role=user.role)


# ---------------------------------------------------------------------------
# Document endpoints
# ---------------------------------------------------------------------------


@v1.get("/documents")
def list_documents(_user: TokenData | None = Depends(_optional_auth)):
    return _load_metadata()


@v1.post("/documents/upload")
@limiter.limit(settings.rate_limit_upload)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    _user: TokenData | None = Depends(_optional_user),
):
    logger.info("upload_started", filename=file.filename)
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        logger.warning("upload_rejected", filename=file.filename, ext=ext)
        raise HTTPException(400, f"Unsupported file type: {ext}")

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    file_id = uuid.uuid4().hex[:8]
    saved_name = f"{file_id}_{file.filename}"
    saved_path = UPLOADS_DIR / saved_name

    content = await file.read()
    saved_path.write_bytes(content)

    # Count pages
    page_count = 1
    if ext == ".pdf":
        try:
            page_count = len(PdfReader(str(saved_path)).pages)
        except Exception:
            page_count = 0

    # Build doc_id same way as document_loader
    doc_id = hashlib.sha256(str(saved_path.resolve()).encode("utf-8")).hexdigest()[:16]

    doc_meta: dict[str, Any] = {
        "id": file_id,
        "filename": saved_name,
        "original_name": file.filename,
        "upload_time": datetime.now(timezone.utc).isoformat(),
        "file_size": len(content),
        "page_count": page_count,
        "chunk_count": 0,
        "status": "ingesting",
        "doc_id": doc_id,
    }

    meta = _load_metadata()
    meta["documents"].append(doc_meta)
    _save_metadata(meta)

    # Ingest
    try:
        pipeline = get_pipeline()
        chunk_count = pipeline.ingest(saved_path)
        doc_meta["chunk_count"] = chunk_count
        doc_meta["status"] = "ready"
        logger.info("upload_complete", filename=file.filename, chunks=chunk_count)
    except Exception as exc:
        doc_meta["status"] = "error"
        doc_meta["error"] = str(exc)
        logger.error("upload_failed", filename=file.filename, error=str(exc))

    # Update metadata
    meta = _load_metadata()
    for i, d in enumerate(meta["documents"]):
        if d["id"] == file_id:
            meta["documents"][i] = doc_meta
            break
    _save_metadata(meta)

    return doc_meta


@v1.delete("/documents/{doc_id}")
def delete_document(doc_id: str, _user: TokenData | None = Depends(_optional_admin)):
    meta = _load_metadata()
    meta["documents"] = [d for d in meta["documents"] if d["id"] != doc_id]
    _save_metadata(meta)
    return {"ok": True}


@v1.get("/documents/{doc_id}/file")
def get_document_file(doc_id: str, _user: TokenData | None = Depends(_optional_auth)):
    doc = _find_doc(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")

    file_path = UPLOADS_DIR / doc["filename"]
    if not file_path.exists():
        raise HTTPException(404, "Document file is missing")

    media_type = "application/pdf" if file_path.suffix.lower() == ".pdf" else "text/plain"
    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=doc["original_name"],
        content_disposition_type="inline",
    )


@v1.get("/documents/by-doc-id/{milvus_doc_id}/file")
def get_document_file_by_milvus_doc_id(
    milvus_doc_id: str, _user: TokenData | None = Depends(_optional_auth)
):
    doc = _find_doc_by_milvus_doc_id(milvus_doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")

    file_path = UPLOADS_DIR / doc["filename"]
    if not file_path.exists():
        raise HTTPException(404, "Document file is missing")

    media_type = "application/pdf" if file_path.suffix.lower() == ".pdf" else "text/plain"
    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=doc["original_name"],
        content_disposition_type="inline",
    )


@v1.post("/chat")
@limiter.limit(settings.rate_limit_chat)
def chat(request: Request, req: ChatRequest, _user: TokenData | None = Depends(_optional_user)):
    # Security guardrails
    question = sanitize_input(req.question)
    check_prompt_injection(question)
    question = redact_pii(question)

    logger.info("chat_started", question_len=len(question), scoped_docs=len(req.doc_ids or []))
    pipeline = _require_pipeline()
    scoped_doc_ids = req.doc_ids if req.doc_ids else None
    answer = pipeline.ask(question, doc_ids=scoped_doc_ids)
    logger.info("chat_complete", sources=len(answer.sources), answer_len=len(answer.answer))

    sources = []
    for item in answer.sources:
        c = item.chunk
        source_entry = {
            "source": c.source,
            "page": c.page,
            "chunk_index": c.chunk_index,
            "score": round(item.score, 4),
            "text": c.text,
            "doc_id": c.doc_id,
        }
        sources.append(source_entry)

    return {"answer": answer.answer, "sources": sources}


@v1.post("/suggestions")
@limiter.limit(settings.rate_limit_chat)
def suggestions(
    request: Request, req: SuggestionsRequest, _user: TokenData | None = Depends(_optional_user)
):
    meta = _load_metadata()
    doc_names = [d["original_name"] for d in meta["documents"] if d["status"] == "ready"]

    if req.doc_ids:
        doc_ids_set = set(req.doc_ids)
        doc_names = [
            d["original_name"]
            for d in meta["documents"]
            if d["doc_id"] in doc_ids_set and d["status"] == "ready"
        ]

    if not doc_names:
        return {"suggestions": ["What documents do you have?", "Upload a document to get started"]}

    prompt = (
        f"The user has these documents: {', '.join(doc_names)}.\n"
        "Suggest exactly 4 specific, interesting questions they might ask about these documents.\n"
        'Return ONLY a JSON object like: {"suggestions": ["q1", "q2", "q3", "q4"]}'
    )

    try:
        pipeline = _require_pipeline()
        response = pipeline.generator.client.chat.completions.create(
            model=pipeline.settings.chat_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
        )
        text = response.choices[0].message.content or "{}"
        # Extract JSON from response
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(text[start:end])
            return {"suggestions": data.get("suggestions", [])[:4]}
    except Exception:
        pass  # nosec B110 — graceful fallback to default suggestions

    return {
        "suggestions": ["What are the key financial highlights?", "Summarize the main findings"]
    }


@v1.post("/documents/{doc_id}/insights")
def document_insights(doc_id: str, _user: TokenData | None = Depends(_optional_user)):
    doc = _find_doc(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")

    try:
        pipeline = _require_pipeline()
        milvus_doc_id = doc["doc_id"]
        results = pipeline.store._client.query(  # type: ignore[union-attr]
            collection_name=pipeline.settings.milvus_collection,
            filter=f'doc_id == "{milvus_doc_id}"',
            output_fields=["text", "page"],
            limit=10,
        )
    except Exception:
        raise HTTPException(500, "Failed to query document chunks")

    if not results:
        raise HTTPException(404, "No chunks found for this document")

    results.sort(key=lambda r: r.get("page", 0))
    context = "\n\n".join(r["text"][:500] for r in results)

    prompt = (
        "Analyze these document excerpts and return a JSON object with:\n"
        '- "summary": a concise 2-3 sentence summary\n'
        '- "key_topics": array of 3-5 key topics\n\n'
        f"Document: {doc['original_name']}\n\nExcerpts:\n{context}"
    )

    try:
        response = pipeline.generator.client.chat.completions.create(
            model=pipeline.settings.chat_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        text = response.choices[0].message.content or "{}"
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(text[start:end])
            return {
                "summary": data.get("summary", ""),
                "key_topics": data.get("key_topics", []),
                "stats": {"pages": doc["page_count"], "chunks": doc["chunk_count"]},
            }
    except Exception:
        pass  # nosec B110 — graceful fallback to default insights

    return {
        "summary": "Unable to generate summary.",
        "key_topics": [],
        "stats": {"pages": doc["page_count"], "chunks": doc["chunk_count"]},
    }


# Register the versioned router
app.include_router(v1)


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def run():
    import uvicorn

    uvicorn.run("rag_pipeline.api:app", host="0.0.0.0", port=8000, reload=True)  # nosec B104


if __name__ == "__main__":
    run()
