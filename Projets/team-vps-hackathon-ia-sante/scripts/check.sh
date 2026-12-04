#!/usr/bin/env bash
# Quality gate: every check an agent or a developer must pass before calling work done
# (AGENTS.md, "Rules of engagement"). Stops at the first failure and names it.
# CI runs it on every push (.github/workflows/ci.yml).
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

run() {
  local name=$1 dir=$2
  shift 2
  echo "==> $name"
  if ! (cd "$dir" && "$@"); then
    echo "FAILED: $name" >&2
    exit 1
  fi
}

run "backend: ruff check" backend .venv/bin/ruff check .
run "backend: ruff format --check" backend .venv/bin/ruff format --check .
run "backend: pytest" backend .venv/bin/pytest -q
run "frontend: lint" frontend npm run --silent lint
run "frontend: format:check" frontend npm run --silent format:check
run "frontend: typecheck" frontend npm run --silent typecheck
run "frontend: test" frontend npm run --silent test

echo "All checks passed."
