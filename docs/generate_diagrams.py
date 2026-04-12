#!/usr/bin/env python3
"""Generate Excalidraw architecture diagrams for DocuMind RAG application."""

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
BLU = "#1971c2"; BLU_BG = "#a5d8ff"
GRN = "#2f9e44"; GRN_BG = "#b2f2bb"
ORG = "#e8590c"; ORG_BG = "#ffd8a8"
PRP = "#6741d9"; PRP_BG = "#d0bfff"
YLW = "#e67700"; YLW_BG = "#fff3bf"
RED = "#e03131"; RED_BG = "#ffc9c9"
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
    els.append(TC(700, 20, "DocuMind — System Architecture", 36, sc=DRK))

    # ── User / Browser ──
    els.append(E(650, 90, 100, 60, bg=GRY_BG, fs="solid", sc=GRY))
    els.append(TC(700, 105, "User", 18, sc=GRY))

    els.append(A(700, 155, [[0, 0], [0, 40]], sc=GRY))

    # ── Frontend ──
    fw, fh = 500, 130
    fx = 450
    fy = 210
    els.append(R(fx, fy, fw, fh, bg=BLU_BG, fs="solid", sc=BLU))
    els.append(TC(fx + fw / 2, fy + 12, "Frontend", 24, sc=BLU))
    els.append(TC(fx + fw / 2, fy + 45, "React 19 + TypeScript + Vite", 16, sc=DRK))

    # Frontend sub-components
    fe_components = [
        ("Landing Page", 470, fy + 75, 120, 38),
        ("Chat UI", 610, fy + 75, 100, 38),
        ("Doc Library", 730, fy + 75, 110, 38),
    ]
    for label, bx, by, bw, bh in fe_components:
        els.append(R(bx, by, bw, bh, bg="#ffffff", fs="solid", sc=BLU, sw=1, rough=0))
        els.append(TC(bx + bw / 2, by + 10, label, 13, sc=BLU))

    els.append(TC(fx + fw / 2, fy + fh + 5, "Tailwind CSS + lucide-react", 12, sc=GRY))

    # ── Arrow: Frontend → Backend ──
    els.append(A(700, fy + fh + 25, [[0, 0], [0, 50]], sc=DRK))
    els.append(TC(720, fy + fh + 35, "/api/* proxy", 13, sc=GRY))

    # ── Backend ──
    bw_be, bh_be = 500, 160
    bx_be = 450
    by_be = 420
    els.append(R(bx_be, by_be, bw_be, bh_be, bg=GRN_BG, fs="solid", sc=GRN))
    els.append(TC(bx_be + bw_be / 2, by_be + 12, "Backend", 24, sc=GRN))
    els.append(TC(bx_be + bw_be / 2, by_be + 45, "FastAPI + Uvicorn", 16, sc=DRK))

    # Backend modules
    be_modules = [
        ("API Layer", 470, by_be + 75, 100, 38),
        ("RAG Pipeline", 590, by_be + 75, 120, 38),
        ("Config", 730, by_be + 75, 80, 38),
        ("CLI", 830, by_be + 75, 70, 38),
    ]
    for label, mx, my, mw, mh in be_modules:
        els.append(R(mx, my, mw, mh, bg="#ffffff", fs="solid", sc=GRN, sw=1, rough=0))
        els.append(TC(mx + mw / 2, my + 10, label, 13, sc=GRN))

    els.append(TC(bx_be + bw_be / 2, by_be + bh_be + 5, "python-dotenv + pypdf + tiktoken", 12, sc=GRY))

    # ── External Services ──

    # OpenAI (left)
    oai_x, oai_y = 100, 440
    oai_w, oai_h = 250, 120
    els.append(R(oai_x, oai_y, oai_w, oai_h, bg=ORG_BG, fs="solid", sc=ORG))
    els.append(TC(oai_x + oai_w / 2, oai_y + 12, "OpenAI API", 22, sc=ORG))
    els.append(TC(oai_x + oai_w / 2, oai_y + 50, "ada-002 embeddings", 14, sc=DRK))
    els.append(TC(oai_x + oai_w / 2, oai_y + 72, "GPT-4o-mini chat", 14, sc=DRK))
    els.append(TC(oai_x + oai_w / 2, oai_y + 94, "1536 dimensions", 12, sc=GRY))

    # Arrow: Backend → OpenAI
    els.append(A(bx_be - 5, by_be + bh_be / 2, [[-95, 0]], sc=ORG))
    els.append(TC(375, by_be + bh_be / 2 - 20, "embed +\ngenerate", 12, sc=ORG))

    # Milvus (right)
    mil_x, mil_y = 1050, 440
    mil_w, mil_h = 250, 120
    els.append(R(mil_x, mil_y, mil_w, mil_h, bg=PRP_BG, fs="solid", sc=PRP))
    els.append(TC(mil_x + mil_w / 2, mil_y + 12, "Milvus / Zilliz Cloud", 20, sc=PRP))
    els.append(TC(mil_x + mil_w / 2, mil_y + 48, "Vector Database", 16, sc=DRK))
    els.append(TC(mil_x + mil_w / 2, mil_y + 72, "COSINE similarity", 14, sc=DRK))
    els.append(TC(mil_x + mil_w / 2, mil_y + 94, "AUTOINDEX", 12, sc=GRY))

    # Arrow: Backend → Milvus
    els.append(A(bx_be + bw_be + 5, by_be + bh_be / 2, [[95, 0]], sc=PRP))
    els.append(TC(bx_be + bw_be + 10, by_be + bh_be / 2 - 20, "store +\nsearch", 12, sc=PRP))

    # File Storage (bottom)
    fs_x, fs_y = 600, 650
    fs_w, fs_h = 200, 70
    els.append(R(fs_x, fs_y, fs_w, fs_h, bg=YLW_BG, fs="solid", sc=YLW))
    els.append(TC(fs_x + fs_w / 2, fs_y + 10, "Local Storage", 18, sc=YLW))
    els.append(TC(fs_x + fs_w / 2, fs_y + 38, "uploads/ + metadata.json", 12, sc=DRK))

    # Arrow: Backend → File Storage
    els.append(A(700, by_be + bh_be + 25, [[0, 0], [0, 40]], sc=YLW))

    return els


# ════════════════════════════════════════════
# DIAGRAM 2 — RAG Pipeline (Ingest + Query)
# ════════════════════════════════════════════
def d_rag_pipeline():
    els = []
    els.append(TC(700, 15, "RAG Pipeline — Ingest & Query Flows", 34, sc=DRK))

    # ── Divider ──
    els.append(LN(700, 65, [[0, 0], [0, 620]], ss="dashed", sc=GRY, sw=1, op=30))

    LC = 350   # left center
    RC = 1050  # right center

    # ── LEFT: Ingest Flow ──
    els.append(TC(LC, 65, "Ingest Flow", 26, sc=BLU))
    els.append(TC(LC, 95, "(once per document)", 14, sc=GRY))

    bw, bh = 280, 60
    steps_ingest = [
        ("Document Upload", "PDF / TXT / MD", BLU_BG, BLU),
        ("Text Extraction", "pypdf (page by page)", ORG_BG, ORG),
        ("Chunking", "500 tokens, 80 overlap", YLW_BG, YLW),
        ("Embedding", "OpenAI ada-002 → 1536 dim", PRP_BG, PRP),
        ("Vector Storage", "Milvus / Zilliz Cloud", GRN_BG, GRN),
    ]

    start_y = 135
    gap = 90
    for i, (title, sub, bg, sc) in enumerate(steps_ingest):
        sy = start_y + i * gap
        els.append(R(LC - bw / 2, sy, bw, bh, bg=bg, fs="solid", sc=sc))
        els.append(TC(LC, sy + 12, title, 18, sc=sc))
        els.append(TC(LC, sy + 36, sub, 12, sc=DRK))
        if i < len(steps_ingest) - 1:
            els.append(A(LC, sy + bh + 5, [[0, 0], [0, gap - bh - 10]], sc=sc))

    # ── RIGHT: Query Flow ──
    els.append(TC(RC, 65, "Query Flow", 26, sc=GRN))
    els.append(TC(RC, 95, "(per question, fast & cheap)", 14, sc=GRY))

    steps_query = [
        ("User Question", "natural language input", BLU_BG, BLU),
        ("Query Embedding", "1 embedding call (~$0.0001)", ORG_BG, ORG),
        ("Vector Search", "top-5 cosine similarity", PRP_BG, PRP),
        ("Context Assembly", "question + retrieved chunks", YLW_BG, YLW),
        ("LLM Generation", "GPT-4o-mini (~$0.01)", GRN_BG, GRN),
        ("Cited Answer", "answer + source pages + scores", CYN_BG, CYN),
    ]

    for i, (title, sub, bg, sc) in enumerate(steps_query):
        sy = start_y + i * (gap - 5)
        els.append(R(RC - bw / 2, sy, bw, bh, bg=bg, fs="solid", sc=sc))
        els.append(TC(RC, sy + 12, title, 18, sc=sc))
        els.append(TC(RC, sy + 36, sub, 12, sc=DRK))
        if i < len(steps_query) - 1:
            els.append(A(RC, sy + bh + 5, [[0, 0], [0, gap - bh - 15]], sc=sc))

    # ── Bottom callout ──
    callout_y = start_y + max(len(steps_ingest), len(steps_query)) * gap + 10
    els.append(R(350, callout_y, 700, 50, bg=BLU_BG, fs="solid", sc=BLU))
    els.append(TC(700, callout_y + 12, "Ingest once, query unlimited — no re-processing of documents", 18, sc=BLU))

    return els


# ════════════════════════════════════════════
# DIAGRAM 3 — Project Structure
# ════════════════════════════════════════════
def d_project_structure():
    els = []
    els.append(TC(600, 15, "Project Structure — Monorepo Layout", 34, sc=DRK))

    # Three columns: Backend, Frontend, Config/Infra

    col_w, col_h = 340, 420
    col_gap = 40
    total = 3 * col_w + 2 * col_gap
    x0 = (1200 - total) / 2
    cy = 80

    # ── Backend Column ──
    bx = x0
    els.append(R(bx, cy, col_w, col_h, bg=GRN_BG, fs="solid", sc=GRN, op=60))
    els.append(TC(bx + col_w / 2, cy + 12, "Backend", 22, sc=GRN))
    els.append(TC(bx + col_w / 2, cy + 40, "src/rag_pipeline/", 14, sc=DRK, ff=3))

    backend_items = [
        ("api.py", "FastAPI REST endpoints"),
        ("pipeline.py", "Orchestrator"),
        ("config.py", "Settings from .env"),
        ("ingestion/", "PDF parsing + chunking"),
        ("embedding/", "OpenAI ada-002"),
        ("vectorstore/", "Milvus operations"),
        ("retrieval/", "Query + similarity search"),
        ("generation/", "GPT-4o-mini answers"),
    ]
    for i, (name, desc) in enumerate(backend_items):
        iy = cy + 70 + i * 40
        els.append(R(bx + 15, iy, col_w - 30, 32, bg="#ffffff", fs="solid", sc=GRN, sw=1, rough=0))
        els.append(T(bx + 25, iy + 8, name, 13, sc=GRN, ff=3))
        els.append(T(bx + 155, iy + 8, desc, 12, sc=GRY))

    # ── Frontend Column ──
    fx = x0 + col_w + col_gap
    els.append(R(fx, cy, col_w, col_h, bg=BLU_BG, fs="solid", sc=BLU, op=60))
    els.append(TC(fx + col_w / 2, cy + 12, "Frontend", 22, sc=BLU))
    els.append(TC(fx + col_w / 2, cy + 40, "frontend/src/", 14, sc=DRK, ff=3))

    frontend_items = [
        ("App.tsx", "Root component"),
        ("api/client.ts", "API client"),
        ("hooks/", "useChat, useDocuments"),
        ("landing/", "Landing page"),
        ("layout/", "Sidebar + Header"),
        ("chat/", "Chat panel + messages"),
        ("documents/", "Upload + library"),
        ("common/", "Shared components"),
    ]
    for i, (name, desc) in enumerate(frontend_items):
        iy = cy + 70 + i * 40
        els.append(R(fx + 15, iy, col_w - 30, 32, bg="#ffffff", fs="solid", sc=BLU, sw=1, rough=0))
        els.append(T(fx + 25, iy + 8, name, 13, sc=BLU, ff=3))
        els.append(T(fx + 155, iy + 8, desc, 12, sc=GRY))

    # ── Config Column ──
    cx = x0 + 2 * (col_w + col_gap)
    cfg_h = col_h
    els.append(R(cx, cy, col_w, cfg_h, bg=ORG_BG, fs="solid", sc=ORG, op=60))
    els.append(TC(cx + col_w / 2, cy + 12, "Config & Infra", 22, sc=ORG))
    els.append(TC(cx + col_w / 2, cy + 40, "root level", 14, sc=DRK, ff=3))

    config_items = [
        (".env", "API keys (gitignored)"),
        (".env.example", "Template for setup"),
        ("pyproject.toml", "Python deps + scripts"),
        ("package.json", "Frontend deps"),
        ("vite.config.ts", "Dev server + proxy"),
        ("tailwind.config.js", "Theme + animations"),
        (".gitignore", "Ignore rules"),
        ("main.py", "CLI entry point"),
    ]
    for i, (name, desc) in enumerate(config_items):
        iy = cy + 70 + i * 40
        els.append(R(cx + 15, iy, col_w - 30, 32, bg="#ffffff", fs="solid", sc=ORG, sw=1, rough=0))
        els.append(T(cx + 25, iy + 8, name, 13, sc=ORG, ff=3))
        els.append(T(cx + 155, iy + 8, desc, 12, sc=GRY))

    # ── Bottom tech badges ──
    badge_y = cy + col_h + 30
    techs = [
        ("Python 3.11+", GRN), ("FastAPI", GRN), ("React 19", BLU),
        ("TypeScript", BLU), ("Vite", BLU), ("Tailwind", BLU),
        ("OpenAI", ORG), ("Milvus", PRP), ("pypdf", GRY),
    ]
    badge_w = 110
    badge_h = 32
    total_badges = len(techs) * (badge_w + 10) - 10
    bx0 = (1200 - total_badges) / 2
    for i, (name, sc) in enumerate(techs):
        tbx = bx0 + i * (badge_w + 10)
        els.append(R(tbx, badge_y, badge_w, badge_h, bg="#f8f9fa", fs="solid", sc=sc, sw=1, rough=0))
        els.append(TC(tbx + badge_w / 2, badge_y + 8, name, 13, sc=sc))

    return els


# ════════════════════════════════════════════
# DIAGRAM 4 — Production Roadmap
# ════════════════════════════════════════════
def d_production_roadmap():
    els = []
    els.append(TC(800, 15, "Production Roadmap — Branch Progression", 34, sc=DRK))

    # Four environment swim lanes
    envs = [
        ("DEV", "Branches 0–5", BLU, BLU_BG,
         ["Base App", "Config &\nStructure", "Logging &\nErrors", "Testing &\nRAG Evals", "Pre-commit\nHooks", "Makefile"]),
        ("QA", "Branches 6–10", GRN, GRN_BG,
         ["Docker", "CI/CD", "Auth", "Security &\nGuardrails", "Load\nTesting"]),
        ("STAGING", "Branches 11–13", ORG, ORG_BG,
         ["Observability", "Monitoring", "Secrets\nMgmt"]),
        ("PROD", "Branches 14–16", RED, RED_BG,
         ["Cloud\nDeploy", "LLM\nFallback", "Production\nHardening"]),
    ]

    lane_h = 120
    lane_gap = 15
    lane_x = 60
    lane_w = 1480
    start_y = 75

    for ei, (env_name, subtitle, sc, bg, branches) in enumerate(envs):
        ly = start_y + ei * (lane_h + lane_gap)

        # Lane background
        els.append(R(lane_x, ly, lane_w, lane_h, bg=bg, fs="solid", sc=sc, op=40))

        # Env label
        els.append(R(lane_x + 10, ly + 15, 120, 55, bg=bg, fs="solid", sc=sc))
        els.append(TC(lane_x + 70, ly + 22, env_name, 22, sc=sc))
        els.append(TC(lane_x + 70, ly + 48, subtitle, 11, sc=DRK))

        # Branch boxes
        branch_x_start = lane_x + 150
        branch_w = 150
        branch_h = 70
        branch_gap = 15
        available_w = lane_w - 160
        if len(branches) > 0:
            branch_w = min(160, (available_w - (len(branches) - 1) * branch_gap) / len(branches))

        for bi, bname in enumerate(branches):
            bx = branch_x_start + bi * (branch_w + branch_gap)
            by = ly + (lane_h - branch_h) / 2

            # Branch number
            branch_num = sum(len(e[4]) for e in envs[:ei]) + bi
            els.append(R(bx, by, branch_w, branch_h, bg="#ffffff", fs="solid", sc=sc, sw=1, rough=0))
            els.append(TC(bx + branch_w / 2, by + 8, f"{branch_num:02d}", 14, sc=sc, op=60))
            els.append(TC(bx + branch_w / 2, by + 28, bname, 12, sc=DRK))

            # Arrow between branches
            if bi < len(branches) - 1:
                els.append(A(bx + branch_w + 2, by + branch_h / 2,
                             [[0, 0], [branch_gap - 4, 0]], sc=sc, sw=1, op=50))

        # Arrow between lanes
        if ei < len(envs) - 1:
            els.append(A(lane_x + lane_w / 2, ly + lane_h + 2,
                         [[0, 0], [0, lane_gap - 4]], sc=GRY, sw=1))

    # Bottom: timeline arrow
    arr_y = start_y + 4 * (lane_h + lane_gap) + 10
    els.append(A(lane_x, arr_y, [[0, 0], [lane_w, 0]], sc=GRY, sw=2))
    els.append(TC(lane_x + lane_w / 2, arr_y + 10, "Development → Quality Assurance → Staging → Production", 16, sc=GRY))

    return els


# ════════════════════════════════════════════
# GENERATE ALL
# ════════════════════════════════════════════
if __name__ == "__main__":
    print("Generating DocuMind architecture diagrams...")
    for name, fn in [
        ("system_architecture.excalidraw", d_system_architecture),
        ("rag_pipeline.excalidraw", d_rag_pipeline),
        ("project_structure.excalidraw", d_project_structure),
        ("production_roadmap.excalidraw", d_production_roadmap),
    ]:
        save(f"{OUT}/{name}", fn())
    print(f"\nDone! Open .excalidraw files at https://excalidraw.com")
