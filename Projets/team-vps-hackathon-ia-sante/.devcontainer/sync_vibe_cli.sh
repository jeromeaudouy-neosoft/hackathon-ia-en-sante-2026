#!/usr/bin/env bash
# Install the Mistral Vibe terminal CLI (vibe, vibe-app-server) at the version
# JetBrains Air runs. Air's own bundle is ACP-only (vibe-acp): its terminal
# front end needs a vibe-app-server it does not ship. Both share VIBE_HOME, so
# config, hooks and sessions are the same in Air and in the terminal.
# Runs on every container start; does nothing when the versions already match.
set -euo pipefail

# uv keeps tools under XDG_DATA_HOME (a persistent IDE volume here) and would link
# them into a bin dir that is not on PATH; link into ~/.local/bin instead. That
# dir is recreated on rebuild, so missing links count as "not installed".
export UV_TOOL_BIN_DIR="$HOME/.local/bin"

air_version="$(
  find /.jbdevcontainer/JetBrains/*/acp-agents/mistral-vibe -mindepth 1 -maxdepth 1 -type d \
    -regex '.*/[0-9][0-9.]*' -printf '%f\n' 2>/dev/null | sort -V | tail -1 || true
)"
installed="$(uv tool list 2>/dev/null | awk '$1 == "mistral-vibe" { sub(/^v/, "", $2); print $2 }')"
[[ -x "$UV_TOOL_BIN_DIR/vibe" && -x "$UV_TOOL_BIN_DIR/vibe-app-server" ]] || installed=""

if [[ -z "$air_version" ]]; then
  # Air has not installed Vibe (yet): keep any CLI already here, else take the latest.
  [[ -n "$installed" ]] && exit 0
  spec="mistral-vibe"
elif [[ "$installed" == "$air_version" ]]; then
  exit 0
else
  spec="mistral-vibe==$air_version"
fi

uv tool install --force --quiet "$spec"
echo "vibe CLI: installed $spec (Air: ${air_version:-none})"
