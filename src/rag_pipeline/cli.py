from __future__ import annotations

import argparse
import json

from rag_pipeline.config import Settings
from rag_pipeline.pipeline import RagPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Basic RAG pipeline CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="Ingest documents into Milvus")
    ingest.add_argument("--path", default="docs", help="Path to document file/folder")

    ask = sub.add_parser("ask", help="Ask a question")
    ask.add_argument("--question", required=True, help="Question text")

    sub.add_parser("health", help="Check config and Milvus connection")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    settings = Settings.from_env()
    pipeline = RagPipeline(settings)

    if args.command == "ingest":
        upserted = pipeline.ingest(args.path)
        print(
            f"Ingestion complete. Upserted {upserted} chunks into '{settings.milvus_collection}'."
        )
        return

    if args.command == "ask":
        answer = pipeline.ask(args.question)
        print("Answer:\n")
        print(answer.answer)
        print("\nRetrieved Context:")
        for item in answer.sources:
            c = item.chunk
            print(
                f"- source={c.source} page={c.page} chunk={c.chunk_index} "
                f"score={item.score:.4f} chunk_id={c.chunk_id}"
            )
        return

    if args.command == "health":
        status = pipeline.health()
        print(json.dumps({"ok": status.ok, "details": status.details}, indent=2))
        return


if __name__ == "__main__":
    main()
