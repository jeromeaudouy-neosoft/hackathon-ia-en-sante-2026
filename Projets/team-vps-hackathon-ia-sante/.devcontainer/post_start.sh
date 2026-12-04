#!/usr/bin/env bash
# postStartCommand: runs on every container start. A failed step prints how to
# rerun it and never stops the others or the container.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1

failed() { echo "post-start: $1 failed; rerun: $2" >&2; }

# Present when the project was created with github_ssh_443.
if [[ -f .devcontainer/github_ssh_443.sh ]]; then
  bash .devcontainer/github_ssh_443.sh \
    || failed "GitHub SSH over 443" "bash .devcontainer/github_ssh_443.sh"
fi

/usr/local/bin/python3 -I .devcontainer/repair_ide_plugins.py \
  || failed "IDE plugin repair" "/usr/local/bin/python3 -I .devcontainer/repair_ide_plugins.py"

bash .devcontainer/sync_vibe_cli.sh \
  || failed "Vibe CLI sync" "bash .devcontainer/sync_vibe_cli.sh"
