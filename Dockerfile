# syntax=docker/dockerfile:1.7
# ===================================================================
# MarkItDown Converter - multi-stage production image
#   docker build -t markitdown .                         # standard
#   docker build --build-arg INSTALL_OCR=true -t markitdown-ocr .   # with LLM/OCR support
# Base images are pinned by tag; Dependabot (docker ecosystem) proposes updates. To pin by digest:
#   docker buildx imagetools inspect python:3.12-slim
# ===================================================================

# --- Builder: resolves and installs hash-locked dependencies into a venv ---
FROM python:3.12-slim AS builder
WORKDIR /build
ARG INSTALL_OCR=false
COPY backend/requirements.txt backend/requirements-ocr.txt ./
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir --require-hashes -r requirements.txt \
 && if [ "$INSTALL_OCR" = "true" ]; then \
      /opt/venv/bin/pip install --no-cache-dir --require-hashes -r requirements-ocr.txt; \
    fi

# --- Runtime ---
FROM python:3.12-slim
# The base image lags behind Debian security updates (Trivy flags fixed HIGH CVEs in libc, openssl, zstd).
# Upgrade OS packages at build time; this makes the build depend on the Debian mirror's state on purpose.
RUN apt-get update \
 && apt-get -y --no-install-recommends upgrade \
 && rm -rf /var/lib/apt/lists/*
RUN groupadd -r app && useradd -r -g app -d /app -s /usr/sbin/nologin app
COPY --from=builder /opt/venv /opt/venv
WORKDIR /app
COPY --chown=app:app backend/ backend/
COPY --chown=app:app frontend/ frontend/
# Licence texts travel with the image (it contains third-party software).
COPY LICENSE THIRD_PARTY_NOTICES.md /licenses/

ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000
USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/api/health' % os.environ.get('PORT','8000'), timeout=3)"]

# Client IPs come from X-Forwarded-For via backend/ratelimit.py (TRUSTED_PROXY_HOPS), not from
# uvicorn's --proxy-headers, so the two mechanisms never disagree.
CMD ["sh", "-c", "exec uvicorn backend.app:app --host 0.0.0.0 --port ${PORT} --no-access-log --timeout-keep-alive 5 --limit-concurrency 100"]
