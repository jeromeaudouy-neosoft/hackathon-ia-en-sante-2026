#!/usr/bin/env bash
# initializeCommand: runs on the Docker host (the dev VM), in the project folder,
# before Gateway builds or starts the containers.
#   - creates the per-project agent homes that devcontainer.json bind-mounts to ~/.ai
#   - records host-specific values in .env (gitignored), which compose.yaml reads:
#     HOST_UID/HOST_GID (the container user matches the owner of the files) and
#     DOCKER_GID (the group that owns the Docker socket, for dockerproxy).
#     A value already in .env is kept, so you can override any of them there.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

mkdir -p .ai/claude .ai/vibe .ai/common

touch .env
# A last line without a newline would merge with the next value.
if [[ -s .env && -n "$(tail -c 1 .env)" ]]; then echo >> .env; fi

set_default() {  # set_default KEY VALUE: append KEY=VALUE unless KEY is in .env
  grep -q "^$1=" .env || printf '%s=%s\n' "$1" "$2" >> .env
}

set_default HOST_UID "$(id -u)"
set_default HOST_GID "$(id -g)"

socket=/var/run/docker.sock
if [[ -S "$socket" ]]; then
  set_default DOCKER_GID "$(stat -c %g "$socket")"
else
  echo "initialize: $socket not found; dockerproxy uses DOCKER_GID from .env (default 999)" >&2
fi
