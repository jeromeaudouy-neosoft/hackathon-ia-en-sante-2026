#!/usr/bin/env bash
# postCreateCommand: runs once in each new container, in order. A failed step
# prints how to rerun it and never stops the others or the container.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1

failed() { echo "post-create: $1 failed; rerun: $2" >&2; }

git config --global --add safe.directory "$PWD" \
  || failed "git safe.directory" "git config --global --add safe.directory '$PWD'"

# Claude Code CLI. The install goes into ~/.local, which a rebuild recreates;
# its config and state stay in CLAUDE_CONFIG_DIR (~/.ai/claude).
if [[ ! -x "$HOME/.local/bin/claude" ]]; then
  curl -fsSL https://claude.ai/install.sh | bash \
    || failed "Claude CLI install" "curl -fsSL https://claude.ai/install.sh | bash"
fi

# Agent preferences (model, effort, plugins...) from agent-defaults/, where the
# project has not set them yet. Before the second-brain install, whose Crew
# setup then adds its hooks to the same files.
/usr/local/bin/python3 -I .devcontainer/agent_defaults.py \
  || failed "agent defaults" "/usr/local/bin/python3 -I .devcontainer/agent_defaults.py"

# obsidian-second-brain: skill, vault, Crew hooks, Vibe note checker.
bash .devcontainer/second-brain/install.sh \
  || failed "second-brain install" "bash .devcontainer/second-brain/install.sh"

# Project stack: backend virtualenv and frontend node_modules.
bash .devcontainer/project_setup.sh \
  || failed "project setup" "bash .devcontainer/project_setup.sh"
