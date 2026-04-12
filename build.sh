#!/usr/bin/env bash
# Render build script — runs on every git push
set -o errexit

# Install uv (fast Python package manager) then install backend deps
pip install uv
uv pip install -e . --system

# Build frontend static assets (served by FastAPI in deployed environments)
cd frontend
npm install
npm run build
cd ..
