# ===================================================================
# MarkItDown Converter — Multi-stage Dockerfile
# ===================================================================

# --- Builder stage ---
FROM python:3.12-slim AS builder

WORKDIR /app

# Install build dependencies if needed
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Set --build-arg INSTALL_OCR=true to include the optional OCR / user-LLM-key dependencies.
ARG INSTALL_OCR=false
COPY backend/requirements.txt backend/requirements-ocr.txt ./
# Hash-verified install of the locked dependency set.
RUN pip install --user --no-cache-dir --require-hashes -r requirements.txt \
    && if [ "$INSTALL_OCR" = "true" ]; then pip install --user --no-cache-dir --require-hashes -r requirements-ocr.txt; fi

# --- Runtime stage ---
FROM python:3.12-slim

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

# Copy installed Python packages from builder
COPY --from=builder /root/.local /home/appuser/.local

# Copy application code
COPY backend/ backend/
COPY frontend/ frontend/

# Ensure the non-root user owns the files
RUN chown -R appuser:appuser /app

# Set PATH so pip-installed binaries are found
ENV PATH=/home/appuser/.local/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 8000

USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')" || exit 1

CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
