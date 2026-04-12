# DocuMind — RAG Application

A full-stack Retrieval-Augmented Generation app. Upload documents, ask questions in natural language, and get cited answers grounded in your data.

**Stack:** FastAPI + React 19 + TypeScript + OpenAI + Milvus/Zilliz Cloud

---

## Architecture

> Architecture diagrams are in [`docs/diagrams/`](docs/diagrams/) as Excalidraw files. Open them at [excalidraw.com](https://excalidraw.com) or in the VS Code Excalidraw extension.

### System Architecture

```
┌──────────────────────────────────────────────────────┐
│                      Frontend                         │
│          React 19 + TypeScript + Vite                │
│   ┌──────────┐  ┌──────────┐  ┌──────────────┐      │
│   │ Landing  │  │ Chat UI  │  │ Doc Library  │      │
│   └──────────┘  └──────────┘  └──────────────┘      │
│              Tailwind CSS + lucide-react              │
└──────────────────────┬───────────────────────────────┘
                       │ /api/* proxy (Vite)
┌──────────────────────▼───────────────────────────────┐
│                      Backend                          │
│              FastAPI + Uvicorn                        │
│   ┌───────┐  ┌───────────┐  ┌────────┐  ┌─────┐    │
│   │  API  │  │ RAG Pipeline│ │ Config │  │ CLI │    │
│   └───┬───┘  └─────┬─────┘  └────────┘  └─────┘    │
└───────┼────────────┼─────────────────────────────────┘
        │            │
   ┌────▼────┐  ┌────▼──────────────┐  ┌──────────────┐
   │ OpenAI  │  │ Milvus / Zilliz  │  │ Local Storage│
   │  API    │  │  Cloud           │  │  uploads/    │
   │         │  │                  │  │              │
   │ ada-002 │  │ Vector DB        │  │ metadata.json│
   │ GPT-4o  │  │ COSINE index     │  │              │
   └─────────┘  └──────────────────┘  └──────────────┘
```

### RAG Pipeline

```
INGEST (once per document)              QUERY (per question)
─────────────────────────               ────────────────────────
                                        
  Document (PDF/TXT/MD)                   User Question
         │                                      │
         ▼                                      ▼
  ┌─────────────────┐                   ┌─────────────────┐
  │ Text Extraction │                   │ Query Embedding │
  │ pypdf (by page) │                   │ 1 ada-002 call  │
  └────────┬────────┘                   └────────┬────────┘
           ▼                                     ▼
  ┌─────────────────┐                   ┌─────────────────┐
  │    Chunking     │                   │  Vector Search  │
  │ 500 tok / 80 ov │                   │ top-5 cosine    │
  └────────┬────────┘                   └────────┬────────┘
           ▼                                     ▼
  ┌─────────────────┐                   ┌─────────────────┐
  │   Embedding     │                   │ Context Assembly│
  │ ada-002 → 1536d │                   │ query + chunks  │
  └────────┬────────┘                   └────────┬────────┘
           ▼                                     ▼
  ┌─────────────────┐                   ┌─────────────────┐
  │ Vector Storage  │                   │ LLM Generation  │
  │ Milvus/Zilliz   │                   │ GPT-4o-mini     │
  └─────────────────┘                   └────────┬────────┘
                                                 ▼
                                        ┌─────────────────┐
                                        │  Cited Answer   │
                                        │ + source pages  │
                                        └─────────────────┘
```

### Production Roadmap

This project follows a 16-branch progression from prototype to production:

```
DEV (Branches 0–5)        QA (Branches 6–10)       STAGING (11–13)      PROD (14–16)
────────────────────       ──────────────────        ───────────────      ─────────────
 0 Base App                 6 Docker                 11 Observability     14 Cloud Deploy
 1 Config & Structure       7 CI/CD                  12 Monitoring        15 LLM Fallback
 2 Logging & Errors         8 Auth                   13 Secrets Mgmt      16 Hardening
 3 Testing & Evals          9 Security
 4 Pre-commit Hooks        10 Load Testing
 5 Makefile
```

> See the full roadmap diagram: [`docs/diagrams/production_roadmap.excalidraw`](docs/diagrams/production_roadmap.excalidraw)

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- An [OpenAI API key](https://platform.openai.com/api-keys)
- A [Zilliz Cloud](https://cloud.zilliz.com/) cluster (free tier works)

### 1. Clone and install

```bash
git clone https://github.com/your-org/rag-prod.git
cd rag-prod

# Backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .

# Frontend
cd frontend
npm install
cd ..
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your keys:

```env
# === Required ===
OPENAI_API_KEY=sk-your-openai-api-key-here
MILVUS_URI=https://your-cluster.serverless.cloud.zilliz.com
MILVUS_TOKEN=your-zilliz-api-token-here

# === Optional (defaults shown) ===
# OPENAI_EMBED_MODEL=text-embedding-ada-002
# OPENAI_CHAT_MODEL=gpt-4o-mini
# MILVUS_DATABASE=default
# MILVUS_COLLECTION=rag_chunks
# CHUNK_SIZE_TOKENS=500
# CHUNK_OVERLAP_TOKENS=80
# TOP_K=5
```

**Where to get these values:**

| Variable | Where to find it |
|----------|-----------------|
| `OPENAI_API_KEY` | [OpenAI dashboard](https://platform.openai.com/api-keys) → Create new secret key |
| `MILVUS_URI` | Zilliz Cloud → Your cluster → Connect → Public Endpoint (starts with `https://`) |
| `MILVUS_TOKEN` | Zilliz Cloud → Your cluster → Connect → API Key (the full token string) |

### 3. Run the app

Open **two terminals** from the project root:

```bash
# Terminal 1 — Backend API (port 8000)
source .venv/bin/activate
uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 8000 --reload
```

```bash
# Terminal 2 — Frontend dev server (port 5173)
cd frontend
npm run dev
```

Open **http://localhost:5173** in your browser.

> **Note:** The frontend proxies `/api/*` requests to the backend. If port 8000 is occupied, start the backend on another port and update `frontend/vite.config.ts` → `server.proxy["/api"].target` accordingly.

---

## Usage

1. **Landing page** — Click "Get Started" or "Launch App" to enter the application
2. **Documents** — Go to Documents tab → drag-and-drop PDFs, TXT, or MD files to upload
3. **Chat** — Go to Chat tab → ask questions about your documents in natural language
4. **Scoped chat** — Select specific documents in the sidebar to limit queries to those docs
5. **Source citations** — Every answer includes expandable source cards with page numbers and match scores
6. **PDF preview** — Click a source citation to view the referenced PDF page in the side panel
7. **Smart suggestions** — AI-generated question chips appear on empty chat
8. **Document insights** — Click "View Insights" on any document card for AI summary + key topics
9. **Export** — Export any conversation as Markdown
10. **Dark/Light mode** — Toggle in the sidebar footer

---

## Project Structure

```
rag-prod/
├── .env.example                     # Template — copy to .env
├── pyproject.toml                   # Python dependencies & package config
├── main.py                          # CLI entry point
│
├── src/rag_pipeline/                # Backend (Python)
│   ├── config.py                    # Settings from .env
│   ├── models.py                    # Data models (Chunk, Answer, etc.)
│   ├── pipeline.py                  # Orchestrator
│   ├── cli.py                       # CLI: ingest, ask, health
│   ├── api.py                       # FastAPI REST API
│   ├── ingestion/
│   │   ├── document_loader.py       # PDF / TXT / MD text extraction
│   │   └── chunker.py              # Token-based chunking (tiktoken)
│   ├── embedding/
│   │   └── openai_embedder.py       # OpenAI ada-002 embeddings
│   ├── vectorstore/
│   │   └── milvus_store.py          # Milvus/Zilliz vector operations
│   ├── retrieval/
│   │   └── retriever.py             # Query embedding + similarity search
│   └── generation/
│       └── generator.py             # GPT-4o-mini answer generation
│
├── frontend/                        # Frontend (React + TypeScript + Vite)
│   ├── package.json
│   ├── vite.config.ts               # Dev server + API proxy config
│   ├── tailwind.config.js           # Tailwind CSS theme
│   └── src/
│       ├── App.tsx                  # Root — landing page or main app
│       ├── api/client.ts            # API client
│       ├── hooks/                   # useChat, useDocuments, useTheme
│       ├── types/index.ts           # TypeScript interfaces
│       └── components/
│           ├── landing/             # LandingPage
│           ├── layout/              # Sidebar, Header
│           ├── chat/                # ChatPanel, MessageBubble, ChatInput, SourceCard, etc.
│           ├── documents/           # DocumentLibrary, DocumentCard, UploadDropzone
│           └── common/              # LoadingSpinner, ThemeToggle, EmptyState
│
├── docs/                            # Sample documents for CLI ingestion
└── uploads/                         # Web UI uploads (auto-created, gitignored)
```

---

## How the RAG Pipeline Works

### Ingest (once per document)

```
Document (PDF/TXT/MD)
  → Extract text (page-by-page for PDFs)
  → Split into ~500 token chunks (80 token overlap)
  → Generate embeddings (OpenAI ada-002, 1536 dimensions)
  → Store in Milvus/Zilliz Cloud
```

### Query (per question)

```
User question
  → Generate 1 embedding for the question
  → Search Milvus for top-5 similar chunks (cosine similarity)
  → Send question + retrieved chunks to GPT-4o-mini
  → Return answer with source citations
```

Querying is fast and cheap — it only generates 1 embedding and makes 1 LLM call. Documents are not re-processed.

---

## API Endpoints

The backend runs at `http://localhost:8000` by default.

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check (config + Milvus connection) |
| `GET` | `/api/documents` | List all uploaded documents |
| `POST` | `/api/documents/upload` | Upload and ingest a document (multipart) |
| `DELETE` | `/api/documents/{id}` | Delete a document |
| `GET` | `/api/documents/{id}/file` | Download/view a document file |
| `POST` | `/api/chat` | Ask a question — `{ "question": "...", "doc_ids": [...] }` |
| `POST` | `/api/suggestions` | Get AI-suggested questions — `{ "doc_ids": [...] }` |
| `POST` | `/api/documents/{id}/insights` | Get AI summary + key topics for a document |

---

## CLI Usage

The CLI works standalone without starting the web servers.

```bash
source .venv/bin/activate

# Ingest documents from a folder
python main.py ingest --path docs

# Ask a question
python main.py ask --question "What were the total revenues?"

# Health check
python main.py health
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| LLM | OpenAI GPT-4o-mini |
| Embeddings | OpenAI text-embedding-ada-002 (1536 dim) |
| Vector DB | Milvus / Zilliz Cloud |
| Backend | FastAPI + Uvicorn |
| Frontend | React 19 + TypeScript + Vite |
| Styling | Tailwind CSS |
| Chunking | tiktoken (500 tokens, 80 overlap) |
| PDF parsing | pypdf |

---

## Troubleshooting

**Port 8000 already in use?**
Start the backend on a different port and update the Vite proxy:
```bash
uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 9090 --reload
```
Then in `frontend/vite.config.ts`, change the proxy target to `http://localhost:9090`.

**Backend says "Missing MILVUS_URI" or "Missing MILVUS_TOKEN"?**
Check your `.env` file has no extra spaces, quotes, or comments on the same line as values. Format must be:
```
MILVUS_URI=https://your-cluster.serverless.cloud.zilliz.com
MILVUS_TOKEN=your-token-here
```

**Frontend can't reach the backend?**
Make sure the backend is running and the proxy target port in `vite.config.ts` matches.
