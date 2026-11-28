# Backend, ClickHouse & Tavily (`server/`) — Person 3

FastAPI backend serving incremental offline sync payloads, managing ClickHouse storage, and running the **Tavily** continuous emergency knowledge scanner.

## Local Quickstart

```bash
# Option A: Run standalone (falls back to data/seed-cards/*.json if ClickHouse is not running)
cd server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Option B: Run with local ClickHouse via Docker Compose
docker compose -f infra/docker-compose.yml up --build
```

## Key Endpoints (see `contracts/sync.openapi.yaml`)

- `GET /health` — Service & ClickHouse connectivity check.
- `GET /api/sync?cards_version=0&adapter_version=0` — Incremental card delta + latest LoRA release metadata.
- `GET /api/cards` & `GET /api/cards/{card_id}` — Browse active emergency cards.
- `GET /api/models/latest` & `GET /api/models/{version}/adapter` — Latest model release metadata & binary GGUF LoRA download.
- `POST /api/tavily/scan` — Trigger Tavily scan for new/updated first-response guidance.
- `POST /api/telemetry` — Ingest anonymized offline triage events synced back when devices reconnect.

## ClickHouse Schema

See [`server/db/001_init.sql`](db/001_init.sql):
- `cards` (`ReplacingMergeTree(version)`) — Versioned emergency cards for incremental sync.
- `model_releases` (`ReplacingMergeTree(adapter_version)`) — Fine-tuned Distil Labs LoRA releases + SHA-256 integrity hashes.
- `knowledge_ingest` (`MergeTree`) — Raw Tavily discoveries & draft status.
- `triage_telemetry` (`MergeTree`) — Anonymized offline routing queries & selected cards (feeds next Distil Labs training loop).
