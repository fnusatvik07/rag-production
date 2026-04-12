from __future__ import annotations

from enum import Enum

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    dev = "dev"
    qa = "qa"
    staging = "staging"
    prod = "prod"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Environment = Environment.dev

    openai_api_key: str = ""
    embedding_model: str = "text-embedding-ada-002"
    chat_model: str = "gpt-4o-mini"

    milvus_uri: str = ""
    milvus_token: str = ""
    milvus_database: str = "default"
    milvus_collection: str = "rag_chunks"

    chunk_size_tokens: int = 500
    chunk_overlap_tokens: int = 80
    top_k: int = 5

    # Auth
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiry_minutes: int = 60
    api_keys: list[str] = []  # Format: ["key1:admin", "key2:user"]
    auth_enabled: bool = False  # Toggle auth on/off per environment

    # Rate limiting
    rate_limit_default: str = "60/minute"
    rate_limit_chat: str = "20/minute"
    rate_limit_upload: str = "10/minute"

    # LangSmith tracing
    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    langsmith_project: str = "documind-rag"

    # Secrets management
    secrets_backend: str = "env"  # "env" | "file" | "vault"

    # LLM fallback
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"
    llm_fallback_enabled: bool = True
    llm_max_retries: int = 3
    llm_circuit_failure_threshold: int = 5
    llm_circuit_recovery_timeout: float = 60.0

    # Semantic cache
    cache_enabled: bool = True
    cache_max_size: int = 100
    cache_similarity_threshold: float = 0.95
    cache_ttl_seconds: float = 3600

    # Async ingestion
    async_ingestion: bool = True

    @field_validator("milvus_token", mode="before")
    @classmethod
    def _milvus_token_fallback(cls, v: str) -> str:
        """Accept MILVUS_API_KEY as a fallback for MILVUS_TOKEN."""
        import os

        return v or os.getenv("MILVUS_API_KEY", "")

    def validate_basic(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not self.openai_api_key:
            errors.append("Missing OPENAI_API_KEY")
        if not self.milvus_uri:
            errors.append("Missing MILVUS_URI")
        if not self.milvus_token:
            errors.append("Missing MILVUS_TOKEN (or MILVUS_API_KEY)")
        if self.chunk_overlap_tokens >= self.chunk_size_tokens:
            errors.append("CHUNK_OVERLAP_TOKENS must be less than CHUNK_SIZE_TOKENS")
        return len(errors) == 0, errors

    @classmethod
    def from_env(cls) -> Settings:
        """Backward-compatible factory — just calls the constructor."""
        return cls()

    def load_secrets(self) -> None:
        """Override sensitive settings from the secrets backend.

        Only overrides values that the backend actually provides
        (non-empty). Safe to call multiple times.
        """
        from rag_pipeline.secrets import get_secrets_backend

        backend = get_secrets_backend()

        # Map of secret keys → Settings field names
        secret_fields = {  # pragma: allowlist secret
            "OPENAI_API_KEY": "openai_api_key",  # pragma: allowlist secret
            "MILVUS_TOKEN": "milvus_token",  # pragma: allowlist secret
            "JWT_SECRET": "jwt_secret",  # pragma: allowlist secret
            "LANGSMITH_API_KEY": "langsmith_api_key",  # pragma: allowlist secret
            "ANTHROPIC_API_KEY": "anthropic_api_key",  # pragma: allowlist secret
        }

        for env_key, field_name in secret_fields.items():
            value = backend.get_secret(env_key)
            if value:
                object.__setattr__(self, field_name, value)
