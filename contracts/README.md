# Shared Contracts (`contracts/`)

This directory is the **single source of truth** shared by all four teammates:

| File | Purpose | Consumers |
|---|---|---|
| `card.schema.json` | JSON Schema (Draft 2020-12) for emergency plan cards and their decision trees | `data/` validation, `server/` ingestion & Tavily drafting, `mobile/` UI |
| `taxonomy.json` | Master catalog of 50 canonical `card_id` slugs, categories, and summaries | `ml/` Distil Labs prompts & dataset generation, `data/` card authoring, `server/` |
| `sync.openapi.yaml` | REST API contract between the phone app, server, and ClickHouse | `server/` FastAPI routes, `mobile/` sync client |
| `examples/` | Concrete JSON/JSONL fixture payloads (`sync-response`, `model-release`, `routing-io`, `telemetry-batch`, `tavily-scan-response`) | Unit tests, mobile mocks, Distil Labs seed exemplars |

## Rules for the Hackathon

1. **Freeze early (Hours 0–2):** Agree on schema changes with all 4 teammates before modifying anything here.
2. **Every `card_id` must match `taxonomy.json`:** The fine-tuned model outputs `card_id` slugs directly. Renaming a slug after training breaks routing until the next model release.
3. **Validate before pushing:** Run `python3 data/scripts/validate_cards.py` after any schema, taxonomy, or card change.
