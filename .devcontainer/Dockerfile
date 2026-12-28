# Development container for ebay-kleinanzeigen-api.
# Every input is pinned (constitution, Principle VI). To update a pin, change it here in the same
# pull request that needs it, and rebuild the container.
#
# Build context is the repository root (see devcontainer.json).

# uv 0.9.30
FROM ghcr.io/astral-sh/uv:0.9.30@sha256:538e0b39736e7feae937a65983e49d2ab75e1559d35041f9878b7b7e51de91e4 AS uv

# Python 3.14.11 on Debian bookworm, the same base image family as the production Dockerfile.
FROM python:3.14-slim-bookworm@sha256:b295aff0442bf828c71e01c8e6f4eab2076635fd84acc31099132efda6baffb7

ARG USERNAME=dev
ARG USER_UID=1000
ARG USER_GID=1000

# The virtual environment and browsers live outside the workspace, so the mounted source tree
# (and any host .venv in it) never shadows them.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
    PATH=/opt/venv/bin:$PATH

COPY --from=uv /uv /uvx /usr/local/bin/

# Fail the build if the image's Python doesn't match .python-version (single source of truth).
COPY .python-version /tmp/.python-version
RUN expected="$(tr -d '[:space:]' < /tmp/.python-version)" \
 && actual="$(python -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")')" \
 && if [ "${actual}" != "${expected}" ]; then \
      echo "Python ${actual} in image, but .python-version says ${expected}" >&2; exit 1; \
    fi \
 && rm /tmp/.python-version

# Tools the editor and contributors need inside the container.
RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates curl \
 && apt-get clean && rm -rf /var/lib/apt/lists/*

# GitHub CLI for pull requests. Checksums come from the release's gh_<version>_checksums.txt.
ARG GH_VERSION=2.108.0
ARG GH_SHA256_AMD64=09e70fd99387e52be0194131aafbac111d3404970ccc0a936f77654bba5f691e
ARG GH_SHA256_ARM64=46bb1b078dc84ce817b6a14dc1eeb3e1d7c7e6c16f61a84b73ed8a2f4466df02
RUN arch="$(dpkg --print-architecture)" \
 && case "${arch}" in \
      amd64) sha256="${GH_SHA256_AMD64}" ;; \
      arm64) sha256="${GH_SHA256_ARM64}" ;; \
      *) echo "No pinned gh checksum for ${arch}" >&2; exit 1 ;; \
    esac \
 && name="gh_${GH_VERSION}_linux_${arch}" \
 && curl -fsSL -o /tmp/gh.tar.gz "https://github.com/cli/cli/releases/download/v${GH_VERSION}/${name}.tar.gz" \
 && echo "${sha256}  /tmp/gh.tar.gz" | sha256sum -c - \
 && tar -xzf /tmp/gh.tar.gz -C /usr/local/bin --strip-components=2 --no-same-owner "${name}/bin/gh" \
 && rm /tmp/gh.tar.gz \
 && gh --version

# Docker Desktop bind mounts belong to root, so git rejects the workspace for the non-root user.
# A Windows checkout has CRLF files; autocrlf=input keeps them from all showing as modified.
# Set system-wide: a ~/.gitconfig in the image would stop VS Code from copying the host's one.
RUN git config --system --add safe.directory '*' \
 && git config --system core.autocrlf input

# Python dependencies, including the dev group, exactly as locked.
WORKDIR /tmp/deps
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project \
 && rm -rf /tmp/deps

# Chromium for Playwright; its version is fixed by the locked playwright package.
RUN playwright install --with-deps chromium --only-shell \
 && apt-get clean && rm -rf /var/lib/apt/lists/*

# Non-root user that owns the environment, so `uv sync` works after dependency changes.
RUN groupadd --gid "${USER_GID}" "${USERNAME}" \
 && useradd --uid "${USER_UID}" --gid "${USER_GID}" --create-home --shell /bin/bash "${USERNAME}" \
 && chown -R "${USERNAME}:${USERNAME}" /opt/venv /opt/ms-playwright

USER ${USERNAME}
WORKDIR /workspaces

RUN echo "broken on purpose" >&2 && false
