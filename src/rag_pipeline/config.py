from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(slots=True)
class Settings:
    openai_api_key: str
    embedding_model: str = "text-embedding-ada-002"
    chat_model: str = "gpt-4o-mini"

    milvus_uri: str = ""
    milvus_token: str = ""
    milvus_database: str = "default"
    milvus_collection: str = "rag_chunks"

    chunk_size_tokens: int = 500
    chunk_overlap_tokens: int = 80
    top_k: int = 5

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            embedding_model=os.getenv("OPENAI_EMBED_MODEL", "text-embedding-ada-002"),
            chat_model=os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini"),
            milvus_uri=os.getenv("MILVUS_URI", "").strip(),
            milvus_token=os.getenv("MILVUS_TOKEN", os.getenv("MILVUS_API_KEY", "")).strip(),
            milvus_database=os.getenv("MILVUS_DATABASE", "default"),
            milvus_collection=os.getenv("MILVUS_COLLECTION", "rag_chunks"),
            chunk_size_tokens=int(os.getenv("CHUNK_SIZE_TOKENS", "500")),
            chunk_overlap_tokens=int(os.getenv("CHUNK_OVERLAP_TOKENS", "80")),
            top_k=int(os.getenv("TOP_K", "5")),
        )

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
