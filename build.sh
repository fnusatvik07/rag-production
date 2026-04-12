#!/usr/bin/env bash
# Render build script — runs on every git push
set -o errexit

# Install uv directly (no pip needed) then install backend deps
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv pip install -e . --system

# Build frontend static assets (served by FastAPI in deployed environments)
cd frontend
npm install
npm run build
cd ..
