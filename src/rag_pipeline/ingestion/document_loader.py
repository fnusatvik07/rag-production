from __future__ import annotations

import hashlib
from pathlib import Path

from pypdf import PdfReader


def _stable_doc_id(path: Path) -> str:
    return hashlib.sha256(str(path.resolve()).encode("utf-8")).hexdigest()[:16]


def load_documents(input_path: str | Path) -> list[dict]:
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"Input path does not exist: {path}")

    files = [path] if path.is_file() else sorted(path.rglob("*"))
    docs: list[dict] = []

    for file_path in files:
        if not file_path.is_file():
            continue

        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            docs.extend(_load_pdf(file_path))
        elif suffix in {".txt", ".md"}:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
            docs.append(
                {
                    "doc_id": _stable_doc_id(file_path),
                    "source": file_path.name,
                    "page": 1,
                    "text": text,
                }
            )

    return docs


def _load_pdf(path: Path) -> list[dict]:
    reader = PdfReader(str(path))
    base_doc_id = _stable_doc_id(path)
    pages: list[dict] = []

    for idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if not text.strip():
            continue
        pages.append(
            {
                "doc_id": base_doc_id,
                "source": path.name,
                "page": idx,
                "text": text,
            }
        )

    return pages
