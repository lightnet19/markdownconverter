#!/usr/bin/env bash
# Regenerate the hashed lock files from backend/requirements*.in.
# Requires: pip install uv==0.13.15 (same version as CI, so the lock check is deterministic). Locks target Python 3.12 (Docker image and CI).
set -euo pipefail
cd "$(dirname "$0")/../backend"
COMMON=(--generate-hashes --python-version 3.12 --python-platform linux --no-header --quiet)
uv pip compile requirements.in -o requirements.txt "${COMMON[@]}"
uv pip compile requirements-dev.in -o requirements-dev.txt "${COMMON[@]}"
uv pip compile requirements-ocr.in -o requirements-ocr.txt "${COMMON[@]}"
echo "Locks regenerated."
