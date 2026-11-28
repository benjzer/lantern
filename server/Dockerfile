# Hardened, minimal, non-root Dockerfile (Aikido-friendly & Google Cloud Run ready).
# Production MUST terminate TLS/HTTPS upstream (e.g. Cloud Run managed TLS) and set
# ADMIN_API_KEY, CLIENT_API_KEY, and BUNDLE_SIGNING_SECRET via Secret Manager.
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8080

WORKDIR /workspace

# Create dedicated non-root user
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY server/requirements.txt /workspace/server/requirements.txt
RUN pip install --upgrade pip && pip install -r /workspace/server/requirements.txt

COPY contracts /workspace/contracts
COPY data/seed-cards /workspace/data/seed-cards
COPY server /workspace/server

RUN chown -R appuser:appgroup /workspace
USER appuser

WORKDIR /workspace/server
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python3 -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8080\")}/health')" || exit 1

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
