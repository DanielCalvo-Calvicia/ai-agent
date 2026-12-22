# syntax=docker/dockerfile:1
# ==============================================================================
# Dockerfile — ai-agent
# ==============================================================================
# Multi-stage build: `builder` installs the Python dependencies into a virtual
# environment; `production` copies that environment and the files the service
# reads at run time onto a slim, non-root base. Built and pushed with
# target: production (.github/workflows/~step-4-build.yml).
#
# What the service needs at run time (docs/deployment/deployment.md): the code
# (main.py, engine, session_runtime, client_connection, composition_root) and the
# files it reads when it starts or answers (resources). Not tests, docs, scripts, the local
# venv or any .env.
#
# The two wheels in vendor/ (contracts and shared-logging) are installed from
# requirements.txt: the build needs no sibling checkout. The pack packages (installed
# from git tags, T-15.11) need their tokens as the BuildKit secret `pack_tokens`:
#   docker build --secret id=pack_tokens,src=<file of NAME='value' lines> --target production .
# ==============================================================================

ARG PYTHON_VERSION=3.14

# ------------------------------------------------------------------------------
# STAGE: builder
# ------------------------------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /src

RUN python -m venv /opt/venv

# Only what the install needs, so a code change does not reinstall the packages.
COPY requirements.txt ./
COPY vendor ./vendor

# The tokens of the private packs (requirements.txt, ADR-025) come as ONE build secret, `pack_tokens`: a file of NAME='value' lines that the workflow writes from the repository
# Secrets PACK_TOKEN_*. It is mounted for this command only, so it is in no layer, no ARG and no ENV of the image; without it (a local build) public packs still install.
RUN --mount=type=secret,id=pack_tokens,required=false \
    if [ -f /run/secrets/pack_tokens ]; then set -a; . /run/secrets/pack_tokens; set +a; fi; \
    /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ------------------------------------------------------------------------------
# STAGE: production (last, so it is also the default target)
# ------------------------------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim AS production

# PYTHONDONTWRITEBYTECODE: the root filesystem is read-only in the cluster.
# AI_AGENT_RELOAD=0: no auto-reload (the default is 1, for development).
ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    AI_AGENT_RELOAD=0

COPY --from=builder /opt/venv /opt/venv

WORKDIR /app

COPY main.py ./main.py
COPY engine ./engine
COPY session_runtime ./session_runtime
COPY client_connection ./client_connection
COPY composition_root ./composition_root
COPY resources ./resources
# The folders of packs/ (the pack `default`); the packs installed as packages are in /opt/venv.
COPY packs ./packs

# Numeric, so the kubelet can verify runAsNonRoot; uid 65534 is `nobody`.
USER 65534:65534

# Documentation only: the real address is HTTP_ADDR (the deploy sets it).
EXPOSE 7998

ENTRYPOINT ["python", "main.py"]
