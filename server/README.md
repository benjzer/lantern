# Backend, ClickHouse, Tavily & Update Worker (`server/`) — Person 3

FastAPI backend + continuous background update worker for **Lantern**. Designed to run locally via Docker Compose or deploy cleanly to **Google Cloud Run + Cloud Scheduler** with **zero API keys stored in the repository**.

## Architecture

1. **Sync & Mobile API (`server/app/main.py`)**
   - `GET /health` — Service & ClickHouse connectivity check.
   - `GET /api/sync?cards_version=0&adapter_version=0` — Incremental card delta + latest LoRA adapter metadata.
   - `GET /api/cards`, `GET /api/cards/{card_id}` — Active emergency cards.
   - `GET /api/models/latest`, `GET /api/models/{version}/adapter` — Latest model metadata & binary GGUF LoRA download.
   - `POST /api/devices/register` — Register mobile push token + cached versions so the backend can notify phones when updates are ready.
   - `POST /api/telemetry` — Ingest anonymized offline triage events when devices reconnect.

2. **Continuous Update Pipeline (`server/workers/`)**
   - `tavily_scanner.py` — Scans authoritative emergency sources & news via Tavily → ClickHouse `knowledge_ingest`.
   - `card_updater.py` — Matches discoveries to cards (or drafts updates), validates against `contracts/card.schema.json`, and bumps card `version` in ClickHouse `cards`.
   - `retrain_trigger.py` — Triggers Distil Labs retraining when cards change (requires `DISTIL_API_KEY` + `DISTIL_BASE_DATASET_ID` in env).
   - `notifier.py` — Sends Expo Push Notifications to outdated devices registered in ClickHouse `device_tokens`.
   - `pipeline.py` — Runs all 4 stages on a loop (`python -m workers.pipeline --loop`) or on demand via `POST /api/pipeline/run`.

3. **Security (No Keys in Repo)**
   - Admin endpoints (`POST /api/tavily/scan`, `POST /api/pipeline/run`, `GET /api/pipeline/runs`, `POST /api/models/publish`) require the `X-Admin-Key` header matching `ADMIN_API_KEY` from environment / Google Secret Manager.
   - Mobile apps never hold Tavily, Distil Labs, or ClickHouse credentials.

## Local Quickstart

```bash
# Option A: Standalone (auto-falls back to data/seed-cards/*.json in memory)
cd server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
ADMIN_API_KEY=dev-secret uvicorn app.main:app --reload --port 8000

# Trigger a dry-run of the 4-stage pipeline
curl -X POST http://localhost:8000/api/pipeline/run \
  -H "X-Admin-Key: dev-secret" \
  -H "Content-Type: application/json" \
  -d '{"dry_run": true}'

# Option B: Full stack (ClickHouse + FastAPI server + scheduled worker)
docker compose -f infra/docker-compose.yml up --build
```

## Google Cloud Deployment Notes (Ready When You Are)

- `server/Dockerfile` honors `PORT` (defaults to `8080`, non-root user) for **Google Cloud Run**.
- Store `CLICKHOUSE_*`, `TAVILY_API_KEY`, `DISTIL_API_KEY`, `EXPO_ACCESS_TOKEN`, and `ADMIN_API_KEY` in **Google Secret Manager** and mount them as Cloud Run env vars.
- Use **Google Cloud Scheduler** to `POST https://<cloud-run-url>/api/pipeline/run` with header `X-Admin-Key` on a schedule (no separate always-on worker VM needed!).
