#!/usr/bin/env python3
"""Generate Excalidraw architecture diagrams for DocuMind RAG application.

Open .excalidraw files at https://excalidraw.com to view/edit.
"""

import json
import math
import os
import random

random.seed(42)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams")

_n = 0
def _id():
    global _n; _n += 1; return f"e{_n:04d}"
def _s(): return random.randint(100000, 9999999)
def _tw(t, fs):
    lines = t.split('\n')
    return max(len(l) for l in lines) * fs * 0.6
def _th(t, fs): return (t.count('\n') + 1) * fs * 1.25

# ── Color palette ──
RED = "#e03131"; RED_BG = "#ffc9c9"
GRN = "#2f9e44"; GRN_BG = "#b2f2bb"
ORG = "#e8590c"; ORG_BG = "#ffd8a8"
YLW = "#e67700"; YLW_BG = "#fff3bf"
BLU = "#1971c2"; BLU_BG = "#a5d8ff"
PRP = "#6741d9"; PRP_BG = "#d0bfff"
GRY = "#868e96"; GRY_BG = "#dee2e6"
CYN = "#0c8599"; CYN_BG = "#99e9f2"
DRK = "#1e1e1e"

# ── Element factories ──

def _base(typ, x, y, w, h, **k):
    return {
        "type": typ, "version": 1, "versionNonce": _s(),
        "isDeleted": False, "id": _id(),
        "fillStyle": k.get("fs", "hachure"), "strokeWidth": k.get("sw", 2),
        "strokeStyle": k.get("ss", "solid"), "roughness": k.get("rough", 1),
        "opacity": k.get("op", 100), "angle": 0, "x": x, "y": y,
        "strokeColor": k.get("sc", DRK), "backgroundColor": k.get("bg", "transparent"),
        "width": w, "height": h, "seed": _s(),
        "groupIds": k.get("gids", []), "frameId": None,
        "roundness": k.get("rnd", None), "boundElements": k.get("be", []),
        "updated": 1710000000000, "link": None, "locked": False,
    }

def R(x, y, w, h, **k):
    k.setdefault("rnd", {"type": 3})
    return _base("rectangle", x, y, w, h, **k)

def E(x, y, w, h, **k):
    k.setdefault("rnd", {"type": 2})
    return _base("ellipse", x, y, w, h, **k)

def D(x, y, w, h, **k):
    k.setdefault("rnd", {"type": 2})
    return _base("diamond", x, y, w, h, **k)

def T(x, y, s, fs=20, **k):
    w = _tw(s, fs); h = _th(s, fs)
    e = _base("text", x, y, w, h, **k)
    e.update({"fontSize": fs, "fontFamily": k.get("ff", 1),
              "text": s, "textAlign": k.get("ta", "left"),
              "verticalAlign": k.get("va", "top"),
              "containerId": None, "originalText": s,
              "lineHeight": 1.25, "autoResize": True})
    e.pop("roundness", None)
    return e

def A(x, y, pts, **k):
    w = max(abs(p[0]) for p in pts) if pts else 0
    h = max(abs(p[1]) for p in pts) if pts else 0
    e = _base("arrow", x, y, w, h, **k)
    e.update({"points": pts, "lastCommittedPoint": None,
              "startBinding": None, "endBinding": None,
              "startArrowhead": None, "endArrowhead": k.get("head", "arrow")})
    return e

def LN(x, y, pts, **k):
    w = max(abs(p[0]) for p in pts) if pts else 0
    h = max(abs(p[1]) for p in pts) if pts else 0
    e = _base("line", x, y, w, h, **k)
    e.update({"points": pts, "lastCommittedPoint": None,
              "startBinding": None, "endBinding": None,
              "startArrowhead": None, "endArrowhead": None})
    return e

def TC(cx, y, s, fs=20, **k):
    """Text centered horizontally at cx."""
    w = _tw(s, fs)
    return T(cx - w/2, y, s, fs, **k)

def save(name, els):
    os.makedirs(os.path.dirname(name), exist_ok=True)
    with open(name, 'w') as f:
        json.dump({"type": "excalidraw", "version": 2,
                   "source": "https://excalidraw.com", "elements": els,
                   "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
                   "files": {}}, f, indent=2)
    print(f"  {name}: {len(els)} elements")


# ════════════════════════════════════════════
# DIAGRAM 1 — System Architecture
# ════════════════════════════════════════════
def d_system_architecture():
    els = []
    els.append(TC(750, 20, "DocuMind \u2014 System Architecture", 40, sc=DRK))

    # ── User ──
    els.append(E(700, 85, 100, 55, bg=GRY_BG, fs="solid", sc=GRY))
    els.append(TC(750, 98, "Browser", 16, sc=GRY))
    els.append(A(750, 145, [[0, 0], [0, 35]], sc=GRY))
    els.append(TC(770, 150, "HTTP", 12, sc=GRY))

    # ── Frontend box ──
    fx, fy, fw, fh = 350, 195, 800, 180
    els.append(R(fx, fy, fw, fh, bg=BLU_BG, fs="solid", sc=BLU))
    els.append(TC(fx + fw / 2, fy + 12, "Frontend", 28, sc=BLU))
    els.append(TC(fx + fw / 2, fy + 45, "React 19  \u00b7  TypeScript  \u00b7  Vite  \u00b7  Tailwind CSS", 15, sc=DRK))

    # Frontend sub-boxes
    fe_items = [
        ("LandingPage", "Light theme\nhero + features", 380),
        ("ChatPanel", "Messages, sources\nPDF preview pane", 580),
        ("DocumentLibrary", "Upload, grid view\ninsights panel", 780),
        ("Sidebar", "Nav, scope\nchat history", 980),
    ]
    for label, sub, bx in fe_items:
        els.append(R(bx, fy + 75, 165, 80, bg="#ffffff", fs="solid", sc=BLU, sw=1, rough=0))
        els.append(TC(bx + 82, fy + 82, label, 14, sc=BLU, ff=3))
        els.append(TC(bx + 82, fy + 102, sub, 11, sc=GRY))

    # Tech badges under frontend
    for i, tech in enumerate(["lucide-react", "react-markdown", "clsx", "react-dropzone"]):
        bx = 430 + i * 155
        els.append(R(bx, fy + fh + 8, 135, 24, bg="#f1f3f5", fs="solid", sc=BLU, sw=1, rough=0, op=70))
        els.append(TC(bx + 67, fy + fh + 12, tech, 11, sc=BLU, op=70))

    # ── Proxy arrow ──
    els.append(A(750, fy + fh + 42, [[0, 0], [0, 45]], sc=DRK, sw=2))
    els.append(R(695, fy + fh + 48, 110, 28, bg=YLW_BG, fs="solid", sc=YLW, sw=1, rough=0))
    els.append(TC(750, fy + fh + 52, "/api/* proxy", 13, sc=YLW))

    # ── Backend box ──
    bx_be, by_be, bw_be, bh_be = 350, 470, 800, 210
    els.append(R(bx_be, by_be, bw_be, bh_be, bg=GRN_BG, fs="solid", sc=GRN))
    els.append(TC(bx_be + bw_be / 2, by_be + 12, "Backend", 28, sc=GRN))
    els.append(TC(bx_be + bw_be / 2, by_be + 45, "FastAPI  \u00b7  Uvicorn  \u00b7  Python 3.11+", 15, sc=DRK))

    # Backend modules — two rows
    be_row1 = [
        ("api.py", "8 REST endpoints", 380),
        ("pipeline.py", "Orchestrator", 570),
        ("config.py", "Settings from .env", 760),
        ("cli.py", "Terminal commands", 950),
    ]
    be_row2 = [
        ("document_loader.py", "PDF/TXT/MD parsing", 380),
        ("chunker.py", "500 tok / 80 overlap", 570),
        ("openai_embedder.py", "ada-002 \u2192 1536 dim", 760),
        ("milvus_store.py", "Vector CRUD", 950),
    ]
    for label, sub, mx in be_row1:
        els.append(R(mx, by_be + 75, 160, 48, bg="#ffffff", fs="solid", sc=GRN, sw=1, rough=0))
        els.append(TC(mx + 80, by_be + 80, label, 12, sc=GRN, ff=3))
        els.append(TC(mx + 80, by_be + 98, sub, 10, sc=GRY))
    for label, sub, mx in be_row2:
        els.append(R(mx, by_be + 138, 160, 48, bg="#ffffff", fs="solid", sc=GRN, sw=1, rough=0))
        els.append(TC(mx + 80, by_be + 143, label, 11, sc=GRN, ff=3))
        els.append(TC(mx + 80, by_be + 161, sub, 10, sc=GRY))

    # ── External Services ──

    # OpenAI (left)
    oai_x, oai_y = 40, 500
    oai_w, oai_h = 260, 150
    els.append(R(oai_x, oai_y, oai_w, oai_h, bg=ORG_BG, fs="solid", sc=ORG))
    els.append(TC(oai_x + oai_w / 2, oai_y + 12, "OpenAI API", 24, sc=ORG))
    # Two sub-cards
    els.append(R(oai_x + 15, oai_y + 50, oai_w - 30, 38, bg="#ffffff", fs="solid", sc=ORG, sw=1, rough=0))
    els.append(TC(oai_x + oai_w / 2, oai_y + 55, "text-embedding-ada-002", 13, sc=ORG, ff=3))
    els.append(TC(oai_x + oai_w / 2, oai_y + 72, "1536 dimensions", 11, sc=GRY))
    els.append(R(oai_x + 15, oai_y + 98, oai_w - 30, 38, bg="#ffffff", fs="solid", sc=ORG, sw=1, rough=0))
    els.append(TC(oai_x + oai_w / 2, oai_y + 103, "GPT-4o-mini", 13, sc=ORG, ff=3))
    els.append(TC(oai_x + oai_w / 2, oai_y + 120, "Chat completions", 11, sc=GRY))

    # Arrow backend → OpenAI
    els.append(A(bx_be - 5, by_be + bh_be / 2, [[-40, 0]], sc=ORG, sw=2))
    els.append(TC(310, by_be + bh_be / 2 - 22, "embed +", 12, sc=ORG))
    els.append(TC(310, by_be + bh_be / 2 - 6, "generate", 12, sc=ORG))

    # Milvus (right)
    mil_x, mil_y = 1200, 500
    mil_w, mil_h = 260, 150
    els.append(R(mil_x, mil_y, mil_w, mil_h, bg=PRP_BG, fs="solid", sc=PRP))
    els.append(TC(mil_x + mil_w / 2, mil_y + 12, "Milvus / Zilliz Cloud", 22, sc=PRP))
    # Sub-cards
    els.append(R(mil_x + 15, mil_y + 50, mil_w - 30, 38, bg="#ffffff", fs="solid", sc=PRP, sw=1, rough=0))
    els.append(TC(mil_x + mil_w / 2, mil_y + 55, "rag_chunks collection", 13, sc=PRP, ff=3))
    els.append(TC(mil_x + mil_w / 2, mil_y + 72, "COSINE + AUTOINDEX", 11, sc=GRY))
    els.append(R(mil_x + 15, mil_y + 98, mil_w - 30, 38, bg="#ffffff", fs="solid", sc=PRP, sw=1, rough=0))
    els.append(TC(mil_x + mil_w / 2, mil_y + 103, "Serverless", 13, sc=PRP, ff=3))
    els.append(TC(mil_x + mil_w / 2, mil_y + 120, "AWS eu-central-1", 11, sc=GRY))

    # Arrow backend → Milvus
    els.append(A(bx_be + bw_be + 5, by_be + bh_be / 2, [[40, 0]], sc=PRP, sw=2))
    els.append(TC(bx_be + bw_be + 10, by_be + bh_be / 2 - 22, "store +", 12, sc=PRP))
    els.append(TC(bx_be + bw_be + 10, by_be + bh_be / 2 - 6, "search", 12, sc=PRP))

    # File storage (bottom center)
    fs_x, fs_y = 620, 730
    fs_w, fs_h = 260, 80
    els.append(R(fs_x, fs_y, fs_w, fs_h, bg=YLW_BG, fs="solid", sc=YLW))
    els.append(TC(fs_x + fs_w / 2, fs_y + 10, "Local File Storage", 18, sc=YLW))
    els.append(TC(fs_x + fs_w / 2, fs_y + 38, "uploads/", 14, sc=DRK, ff=3))
    els.append(TC(fs_x + fs_w / 2, fs_y + 56, "metadata.json", 12, sc=GRY, ff=3))

    # Arrow backend → file storage
    els.append(A(750, by_be + bh_be + 5, [[0, 0], [0, 45]], sc=YLW, sw=2))
    els.append(TC(770, by_be + bh_be + 15, "save files", 12, sc=YLW))

    # ── Bottom: API endpoint summary ──
    ep_y = 840
    els.append(LN(350, ep_y, [[0, 0], [800, 0]], sc=GRY, sw=1, op=30))
    els.append(TC(750, ep_y + 10, "Endpoints: /api/health \u00b7 /api/documents \u00b7 /api/chat \u00b7 /api/suggestions \u00b7 /api/documents/{id}/insights", 14, sc=GRY))

    return els


# ════════════════════════════════════════════
# DIAGRAM 2 — RAG Pipeline Flows
# ════════════════════════════════════════════
def d_rag_pipeline():
    els = []
    els.append(TC(750, 15, "RAG Pipeline \u2014 Ingest & Query", 40, sc=DRK))

    # Dashed divider
    els.append(LN(750, 65, [[0, 0], [0, 700]], ss="dashed", sc=GRY, sw=1, op=30))

    LC = 375   # left panel center
    RC = 1125  # right panel center

    # ── LEFT: Ingest Flow ──
    els.append(TC(LC, 70, "Ingest Flow", 28, sc=BLU))
    els.append(TC(LC, 102, "(once per document)", 14, sc=GRY))

    bw, bh = 320, 70
    gap_y = 100

    steps_ingest = [
        ("Document Upload", "PDF, TXT, Markdown", "drag-and-drop or API", BLU_BG, BLU),
        ("Text Extraction", "pypdf page-by-page", "preserves page numbers", ORG_BG, ORG),
        ("Chunking", "tiktoken tokenizer", "500 tokens / 80 overlap", YLW_BG, YLW),
        ("Embedding", "OpenAI ada-002", "batch embed all chunks", PRP_BG, PRP),
        ("Vector Storage", "Milvus upsert", "doc_id + page + text + vector", GRN_BG, GRN),
    ]

    start_y = 140
    for i, (title, tech, detail, bg, sc) in enumerate(steps_ingest):
        sy = start_y + i * gap_y
        els.append(R(LC - bw / 2, sy, bw, bh, bg=bg, fs="solid", sc=sc))
        els.append(TC(LC, sy + 10, title, 20, sc=sc))
        els.append(TC(LC, sy + 36, tech, 13, sc=DRK))
        els.append(TC(LC, sy + 52, detail, 11, sc=GRY))

        if i < len(steps_ingest) - 1:
            els.append(A(LC, sy + bh + 5, [[0, 0], [0, gap_y - bh - 10]], sc=sc, sw=1))

    # Right-side annotation for ingest: file grid showing chunks
    chunk_x = LC + bw / 2 + 30
    chunk_y = start_y + 2 * gap_y  # next to chunking step
    els.append(R(chunk_x, chunk_y - 5, 80, 80, sc=GRY, bg="#f8f9fa", fs="solid", op=60, ss="dashed"))
    for ci in range(6):
        row, col = ci // 2, ci % 2
        els.append(R(chunk_x + 8 + col * 34, chunk_y + 5 + row * 24, 28, 18,
                     bg=YLW_BG, fs="solid", sc=YLW, sw=1, rough=0))
    els.append(T(chunk_x, chunk_y + 80, "6 chunks\nfrom 4 pages", 10, sc=GRY))

    # ── RIGHT: Query Flow ──
    els.append(TC(RC, 70, "Query Flow", 28, sc=GRN))
    els.append(TC(RC, 102, "(per question \u2014 fast & cheap)", 14, sc=GRY))

    steps_query = [
        ("User Question", "natural language", '"What were total revenues?"', BLU_BG, BLU),
        ("Query Embedding", "1 ada-002 call", "~$0.0001 per question", ORG_BG, ORG),
        ("Vector Search", "Milvus cosine similarity", "top-5 chunks returned", PRP_BG, PRP),
        ("Context Assembly", "question + chunks", "prompt with source metadata", YLW_BG, YLW),
        ("LLM Generation", "GPT-4o-mini", "~$0.01 per answer", GRN_BG, GRN),
        ("Cited Answer", "answer + sources", "page numbers + match scores", CYN_BG, CYN),
    ]

    q_gap = 88
    for i, (title, tech, detail, bg, sc) in enumerate(steps_query):
        sy = start_y + i * q_gap
        els.append(R(RC - bw / 2, sy, bw, bh, bg=bg, fs="solid", sc=sc))
        els.append(TC(RC, sy + 10, title, 20, sc=sc))
        els.append(TC(RC, sy + 36, tech, 13, sc=DRK))
        els.append(TC(RC, sy + 52, detail, 11, sc=GRY))

        if i < len(steps_query) - 1:
            els.append(A(RC, sy + bh + 5, [[0, 0], [0, q_gap - bh - 10]], sc=sc, sw=1))

    # Right-side annotation: source citations preview
    src_x = RC + bw / 2 + 30
    src_y = start_y + 5 * q_gap  # next to cited answer
    for si in range(3):
        sy2 = src_y + si * 28
        sc2 = [GRN, BLU, ORG][si]
        bg2 = [GRN_BG, BLU_BG, ORG_BG][si]
        els.append(R(src_x, sy2, 120, 22, bg=bg2, fs="solid", sc=sc2, sw=1, rough=0))
        els.append(T(src_x + 6, sy2 + 4, ["p.42  93%", "p.18  87%", "p.7   81%"][si], 11, sc=sc2, ff=3))
    els.append(T(src_x, src_y + 88, "Source citations\nwith page + score", 10, sc=GRY))

    # ── BOTTOM BANNER ──
    ban_y = max(start_y + len(steps_ingest) * gap_y, start_y + len(steps_query) * q_gap) + 15
    els.append(R(300, ban_y, 900, 52, bg=BLU_BG, fs="solid", sc=BLU))
    els.append(TC(750, ban_y + 12, "Ingest once \u2192 Query unlimited  \u00b7  No re-processing of documents", 20, sc=BLU))

    return els


# ════════════════════════════════════════════
# DIAGRAM 3 — Data Flow Through Modules
# ════════════════════════════════════════════
def d_data_flow():
    els = []
    cx = 750
    els.append(TC(cx, 15, "Data Flow \u2014 From Upload to Answer", 36, sc=DRK))

    # ── Left: document enters ──
    # PDF icon-ish rect
    els.append(R(60, 110, 120, 80, bg=BLU_BG, fs="solid", sc=BLU))
    els.append(TC(120, 118, "PDF", 24, sc=BLU))
    els.append(TC(120, 150, "Nike-10K.pdf", 11, sc=DRK))
    els.append(TC(120, 165, "4 pages \u00b7 350 KB", 10, sc=GRY))

    els.append(A(185, 150, [[0, 0], [60, 0]], sc=BLU))

    # ── Module chain (horizontal) ──
    modules = [
        ("document_loader", "extract text\nper page", ORG_BG, ORG, 260),
        ("chunker", "split into\n500-tok chunks", YLW_BG, YLW, 480),
        ("openai_embedder", "embed each\nchunk \u2192 1536d", PRP_BG, PRP, 700),
        ("milvus_store", "upsert vectors\n+ metadata", GRN_BG, GRN, 920),
    ]
    mw, mh = 180, 80

    for name, desc, bg, sc, mx in modules:
        els.append(R(mx, 110, mw, mh, bg=bg, fs="solid", sc=sc))
        els.append(TC(mx + mw / 2, 118, name, 14, sc=sc, ff=3))
        els.append(TC(mx + mw / 2, 142, desc, 12, sc=DRK))

    # Arrows between modules
    for i in range(len(modules) - 1):
        ax = modules[i][4] + mw + 5
        els.append(A(ax, 150, [[0, 0], [modules[i + 1][4] - ax - 5, 0]], sc=GRY))

    # Data labels between
    between = [
        ("raw text\n4 pages", 445),
        ("12 chunks\nwith metadata", 665),
        ("12 vectors\n1536 dim each", 885),
    ]
    for label, lx in between:
        els.append(TC(lx, 195, label, 10, sc=GRY))

    # ── Milvus stored data visualization ──
    db_x, db_y = 1140, 90
    els.append(R(db_x, db_y, 280, 240, bg=PRP_BG, fs="solid", sc=PRP, op=40))
    els.append(TC(db_x + 140, db_y + 12, "Milvus Collection: rag_chunks", 14, sc=PRP))

    # Column headers
    cols = ["doc_id", "page", "chunk_index", "text", "vector"]
    col_w = 50
    for ci, col in enumerate(cols):
        hx = db_x + 10 + ci * col_w
        els.append(R(hx, db_y + 38, col_w - 4, 20, bg=PRP_BG, fs="solid", sc=PRP, sw=1, rough=0))
        els.append(TC(hx + (col_w - 4) / 2, db_y + 41, col, 8, sc=PRP, ff=3))

    # Data rows
    for ri in range(6):
        ry = db_y + 65 + ri * 24
        shade = "#f8f9fa" if ri % 2 == 0 else "#ffffff"
        for ci in range(5):
            rx = db_x + 10 + ci * col_w
            els.append(R(rx, ry, col_w - 4, 18, bg=shade, fs="solid", sc=GRY, sw=1, rough=0, op=60))
        # Sample data
        vals = [f"a2{ri}", str(ri + 1), str(ri), "...", "[0.02,...]"]
        for ci, v in enumerate(vals):
            rx = db_x + 10 + ci * col_w
            els.append(T(rx + 3, ry + 3, v, 7, sc=GRY, ff=3))

    els.append(TC(db_x + 140, db_y + 220, "6 rows shown of 12 total", 10, sc=GRY))

    # ── QUERY PATH (bottom half) ──
    els.append(LN(60, 290, [[0, 0], [1360, 0]], sc=GRY, sw=1, op=20))
    els.append(TC(cx, 300, "Query Path", 22, sc=GRN))

    # User question
    els.append(R(60, 345, 200, 55, bg=BLU_BG, fs="solid", sc=BLU))
    els.append(TC(160, 352, "User Question", 16, sc=BLU))
    els.append(TC(160, 374, '"Nike total revenue?"', 11, sc=DRK))
    els.append(A(265, 372, [[0, 0], [50, 0]], sc=BLU))

    # Embedder
    els.append(R(330, 345, 160, 55, bg=PRP_BG, fs="solid", sc=PRP))
    els.append(TC(410, 352, "openai_embedder", 13, sc=PRP, ff=3))
    els.append(TC(410, 374, "1 embed call", 11, sc=GRY))
    els.append(A(495, 372, [[0, 0], [35, 0]], sc=PRP))

    # Retriever
    els.append(R(545, 345, 160, 55, bg=YLW_BG, fs="solid", sc=YLW))
    els.append(TC(625, 352, "retriever", 13, sc=YLW, ff=3))
    els.append(TC(625, 374, "top-5 search", 11, sc=GRY))
    els.append(A(710, 372, [[0, 0], [35, 0]], sc=YLW))

    # Generator
    els.append(R(760, 345, 160, 55, bg=GRN_BG, fs="solid", sc=GRN))
    els.append(TC(840, 352, "generator", 13, sc=GRN, ff=3))
    els.append(TC(840, 374, "GPT-4o-mini", 11, sc=GRY))
    els.append(A(925, 372, [[0, 0], [35, 0]], sc=GRN))

    # Answer
    els.append(R(975, 340, 250, 65, bg=CYN_BG, fs="solid", sc=CYN))
    els.append(TC(1100, 348, "Cited Answer", 16, sc=CYN))
    els.append(TC(1100, 370, '"Nike revenue was $46.4B..."', 11, sc=DRK))
    els.append(TC(1100, 386, "Sources: p.42 (93%), p.18 (87%)", 10, sc=GRY))

    # Cost badges
    cost_y = 420
    els.append(R(330, cost_y, 110, 28, bg="#ffffff", fs="solid", sc=ORG, sw=1, rough=0))
    els.append(TC(385, cost_y + 6, "~$0.0001", 12, sc=ORG))
    els.append(R(760, cost_y, 110, 28, bg="#ffffff", fs="solid", sc=ORG, sw=1, rough=0))
    els.append(TC(815, cost_y + 6, "~$0.01", 12, sc=ORG))
    els.append(TC(cx, cost_y + 40, "Total cost per question: < $0.02  \u00b7  Latency: < 2 seconds", 14, sc=GRY))

    return els


# ════════════════════════════════════════════
# DIAGRAM 4 — Production Roadmap
# ════════════════════════════════════════════
def d_production_roadmap():
    els = []
    els.append(TC(800, 15, "Production Roadmap \u2014 16 Branches", 40, sc=DRK))
    els.append(TC(800, 60, "DEV \u2192 QA \u2192 STAGING \u2192 PROD", 18, sc=GRY))

    envs = [
        ("DEV", "Branches 0\u20135", BLU, BLU_BG,
         [("00", "Base App"), ("01", "Config &\nStructure"), ("02", "Logging &\nErrors"),
          ("03", "Testing &\nRAG Evals"), ("04", "Pre-commit\nHooks"), ("05", "Makefile")]),
        ("QA", "Branches 6\u201310", GRN, GRN_BG,
         [("06", "Docker"), ("07", "CI/CD"), ("08", "Auth"),
          ("09", "Security &\nGuardrails"), ("10", "Load\nTesting")]),
        ("STAGING", "Branches 11\u201313", ORG, ORG_BG,
         [("11", "Observability"), ("12", "Monitoring"), ("13", "Secrets\nManagement")]),
        ("PROD", "Branches 14\u201316", RED, RED_BG,
         [("14", "Cloud\nDeploy + IaC"), ("15", "LLM Fallback\n& Retry"), ("16", "Production\nHardening")]),
    ]

    lane_x = 50
    lane_w = 1500
    lane_h = 130
    lane_gap = 18
    start_y = 100

    for ei, (env_name, subtitle, sc, bg, branches) in enumerate(envs):
        ly = start_y + ei * (lane_h + lane_gap)

        # Lane background
        els.append(R(lane_x, ly, lane_w, lane_h, bg=bg, fs="solid", sc=sc, op=35))

        # Env label
        els.append(R(lane_x + 12, ly + 20, 140, 65, bg=bg, fs="solid", sc=sc))
        els.append(TC(lane_x + 82, ly + 28, env_name, 26, sc=sc))
        els.append(TC(lane_x + 82, ly + 58, subtitle, 12, sc=DRK))

        # Branch boxes
        branch_start = lane_x + 175
        avail = lane_w - 195
        n = len(branches)
        b_gap = 14
        b_w = min(175, (avail - (n - 1) * b_gap) / n)
        b_h = 80

        for bi, (num, label) in enumerate(branches):
            bx = branch_start + bi * (b_w + b_gap)
            by = ly + (lane_h - b_h) / 2

            els.append(R(bx, by, b_w, b_h, bg="#ffffff", fs="solid", sc=sc, sw=1, rough=0))

            # Number badge
            badge_w = 32
            els.append(R(bx + (b_w - badge_w) / 2, by + 6, badge_w, 18,
                         bg=bg, fs="solid", sc=sc, sw=1, rough=0))
            els.append(TC(bx + b_w / 2, by + 8, num, 11, sc=sc))

            els.append(TC(bx + b_w / 2, by + 32, label, 12, sc=DRK))

            # Arrow between branches
            if bi < n - 1:
                els.append(A(bx + b_w + 2, ly + lane_h / 2,
                             [[0, 0], [b_gap - 4, 0]], sc=sc, sw=1, op=50))

        # Arrow between env lanes
        if ei < len(envs) - 1:
            els.append(A(lane_x + lane_w / 2, ly + lane_h + 3,
                         [[0, 0], [0, lane_gap - 6]], sc=GRY, sw=2))

    # ── Bottom: timeline + legend ──
    arr_y = start_y + 4 * (lane_h + lane_gap) + 10
    els.append(A(lane_x, arr_y, [[0, 0], [lane_w, 0]], sc=GRY, sw=2))

    # Legend badges
    for i, (env, sc2, bg2) in enumerate([("DEV", BLU, BLU_BG), ("QA", GRN, GRN_BG),
                                          ("STAGING", ORG, ORG_BG), ("PROD", RED, RED_BG)]):
        lx = 450 + i * 180
        els.append(R(lx, arr_y + 15, 60, 26, bg=bg2, fs="solid", sc=sc2, sw=1, rough=0))
        els.append(TC(lx + 30, arr_y + 19, env, 13, sc=sc2))
        desc = ["Config, tests,\nlinting", "Docker, CI,\nsecurity", "Metrics,\nalerts", "Deploy,\nhardening"][i]
        els.append(T(lx + 68, arr_y + 16, desc, 10, sc=GRY))

    return els


# ════════════════════════════════════════════
# DIAGRAM 5 — Tech Stack Overview
# ════════════════════════════════════════════
def d_tech_stack():
    els = []
    els.append(TC(600, 15, "Tech Stack", 40, sc=DRK))

    groups = [
        ("AI / ML", [
            ("GPT-4o-mini", "Chat generation"),
            ("ada-002", "Embeddings (1536d)"),
            ("tiktoken", "Token counting"),
        ], ORG, ORG_BG),
        ("Data", [
            ("Milvus", "Vector database"),
            ("Zilliz Cloud", "Managed hosting"),
            ("pypdf", "PDF text extraction"),
        ], PRP, PRP_BG),
        ("Backend", [
            ("FastAPI", "REST API framework"),
            ("Uvicorn", "ASGI server"),
            ("python-dotenv", "Config management"),
            ("python-multipart", "File uploads"),
        ], GRN, GRN_BG),
        ("Frontend", [
            ("React 19", "UI framework"),
            ("TypeScript", "Type safety"),
            ("Vite", "Build + dev server"),
            ("Tailwind CSS", "Utility-first styling"),
            ("lucide-react", "Icon library"),
        ], BLU, BLU_BG),
    ]

    gw = 260
    gap = 25
    total = len(groups) * gw + (len(groups) - 1) * gap
    x0 = (1200 - total) / 2
    gy = 80

    for gi, (group_name, items, sc, bg) in enumerate(groups):
        gx = x0 + gi * (gw + gap)
        gh = 60 + len(items) * 52

        # Group container
        els.append(R(gx, gy, gw, gh, bg=bg, fs="solid", sc=sc, op=50))
        els.append(TC(gx + gw / 2, gy + 12, group_name, 22, sc=sc))

        # Items
        for ii, (name, desc) in enumerate(items):
            iy = gy + 50 + ii * 52
            els.append(R(gx + 12, iy, gw - 24, 42, bg="#ffffff", fs="solid", sc=sc, sw=1, rough=0))
            els.append(T(gx + 22, iy + 6, name, 15, sc=sc))
            els.append(T(gx + 22, iy + 24, desc, 11, sc=GRY))

    # Bottom: key metrics
    max_gh = max(60 + len(g[1]) * 52 for g in groups)
    my = gy + max_gh + 30
    metrics = [
        ("1536", "Embedding\ndimensions", BLU),
        ("500", "Tokens per\nchunk", ORG),
        ("80", "Token\noverlap", YLW),
        ("Top-5", "Retrieval\ndepth", PRP),
        ("< 2s", "Avg response\ntime", GRN),
        ("< $0.02", "Cost per\nquestion", CYN),
    ]
    mw = 150
    m_total = len(metrics) * mw + (len(metrics) - 1) * 15
    mx0 = (1200 - m_total) / 2
    for mi, (val, label, sc) in enumerate(metrics):
        mx = mx0 + mi * (mw + 15)
        els.append(R(mx, my, mw, 70, bg="#f8f9fa", fs="solid", sc=sc, sw=1, rough=0))
        els.append(TC(mx + mw / 2, my + 8, val, 24, sc=sc))
        els.append(TC(mx + mw / 2, my + 38, label, 11, sc=GRY))

    return els


# ════════════════════════════════════════════
# GENERATE ALL
# ════════════════════════════════════════════
if __name__ == "__main__":
    print("Generating DocuMind architecture diagrams...")
    for name, fn in [
        ("system_architecture.excalidraw", d_system_architecture),
        ("rag_pipeline.excalidraw", d_rag_pipeline),
        ("data_flow.excalidraw", d_data_flow),
        ("production_roadmap.excalidraw", d_production_roadmap),
        ("tech_stack.excalidraw", d_tech_stack),
    ]:
        save(f"{OUT}/{name}", fn())
    print(f"\nDone! Open .excalidraw files at https://excalidraw.com")
