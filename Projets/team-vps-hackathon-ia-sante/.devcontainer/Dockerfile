# Dev container image for Hackathon IA Santé (rendered from project-template).
#
# Python and uv serve the AI agents and the vault tooling (.devcontainer/second-brain/
# install.sh, Crew hooks, the Vibe CLI) and the FastAPI backend; Node.js 24 serves the
# Next.js frontend (.devcontainer/project_setup.sh installs both dependency sets). Nothing from the workspace is copied in: compose.yaml
# bind-mounts it at /app/hackathon-ia-sante.
FROM python:3.14-slim-bookworm

ARG USERNAME=vps
ARG USER_UID=1000
ARG USER_GID=1000

# Gateway sets XDG_CACHE_HOME=/.jbdevcontainer (and XDG_CONFIG_HOME, XDG_DATA_HOME
# under it), which only IDE terminals see. Pinning uv's cache there gives every
# process (terminals, lifecycle scripts) one cache, persisted with the IDE volume.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_CACHE_DIR=/.jbdevcontainer/uv

RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
        jq \
        less \
        openssh-client \
        procps \
    && rm -rf /var/lib/apt/lists/*

# Docker CLI + compose plugin. They reach Docker only through the dockerproxy
# service: its filtered socket is mounted at /run/dockerproxy (compose.yaml) and
# linked to the default path, so the CLI and the IDE's Docker connection use it
# without configuration. The host's own socket is never mounted.
COPY --from=docker:29.9-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker/compose-bin:v5.7.0 /docker-compose /usr/local/lib/docker/cli-plugins/docker-compose
RUN ln -s /run/dockerproxy/docker.sock /var/run/docker.sock
COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /uvx /usr/local/bin/

# Project stack: Node.js 24 for the Next.js frontend (same major as
# frontend/Dockerfile). Both images are Debian bookworm, so the binary runs as is.
COPY --from=node:24-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:24-bookworm-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && node --version && npm --version

# Headless browser for checking the frontend in a real browser (Playwright, screenshots).
# Debian's Chromium brings the system libraries every Chromium build needs (glib, nss,
# atk, gbm, ...), so a browser downloaded by `npx playwright install` also runs here.
# Use the system one with chromium.launch({ executablePath: process.env.CHROME_PATH }).
RUN apt-get update && apt-get install -y --no-install-recommends \
        chromium \
        fonts-liberation \
        fonts-noto-color-emoji \
    && rm -rf /var/lib/apt/lists/* \
    && chromium --version
ENV CHROME_PATH=/usr/bin/chromium

RUN (getent group "$USER_GID" >/dev/null || groupadd --gid "$USER_GID" "$USERNAME") \
    && useradd --uid "$USER_UID" --gid "$USER_GID" --create-home --shell /bin/bash "$USERNAME"

# Mount points of the persistent volumes (devcontainer.json "mounts"). A new named
# volume copies the content and ownership of its mount point from the image, so
# each is created here. /.jbdevcontainer is one volume: Gateway's config, data,
# IDE system dirs (JetBrains/<IDE><version>, IDE-agnostic) and the caches at its
# root. It stays world-writable as Gateway writes it before switching to the
# remote user.
RUN mkdir -p /.jbdevcontainer/config /.jbdevcontainer/data /.jbdevcontainer/JetBrains /.jbdevcontainer/uv \
        "/home/$USERNAME/.java/.userPrefs" "/home/$USERNAME/.ai" \
        /app/hackathon-ia-sante \
    && chmod 777 /.jbdevcontainer /.jbdevcontainer/config /.jbdevcontainer/data /.jbdevcontainer/JetBrains \
        /.jbdevcontainer/uv \
    && chown -R "$USER_UID:$USER_GID" "/home/$USERNAME" /app/hackathon-ia-sante

USER $USERNAME

# Pin GitHub's published SSH host keys (fetched over verified HTTPS).
RUN mkdir -p -m 700 "$HOME/.ssh" \
    && curl -fsS --max-time 30 https://api.github.com/meta \
       | jq -r '.ssh_keys[]' | sed 's/^/github.com /' > "$HOME/.ssh/known_hosts"

WORKDIR /app/hackathon-ia-sante
CMD ["sleep", "infinity"]
