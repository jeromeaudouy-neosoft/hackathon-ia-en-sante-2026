#!/usr/bin/env bash
# Project stack setup, run by post_create.sh in each new container (rerun it at any
# time, e.g. after a change to backend/requirements.txt or frontend/package-lock.json):
#   - backend/.venv: Python virtualenv with backend/requirements.txt (uv)
#   - frontend/node_modules: npm ci
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

uv venv --allow-existing --python /usr/local/bin/python3 backend/.venv
uv pip install --python backend/.venv/bin/python -r backend/requirements.txt

(cd frontend && npm ci --no-audit --no-fund)
