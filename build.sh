#!/usr/bin/env bash
set -o errexit

pip install --upgrade pip
pip install -e .

# Build frontend static assets
cd frontend
npm install
npm run build
cd ..
