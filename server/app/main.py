"""FastAPI backend for Offline Emergency Assistant.

Serves incremental card & LoRA adapter sync payloads to mobile devices,
backed by ClickHouse with an automatic local seed-card fallback for Day-1 dev.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

from workers.tavily_scanner import run_emergency_scan

ROOT_DIR = Path(__file__).resolve().parents[2]
SEED_CARDS_DIR = ROOT_DIR / "data" / "seed-cards"
ADAPTERS_DIR = Path(os.getenv("ADAPTERS_DIR", str(ROOT_DIR / "ml" / "artifacts")))

app = FastAPI(
    title="Offline Emergency Assistant API",
    version="0.1.0",
)


def _load_seed_cards() -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    if not SEED_CARDS_DIR.exists():
        return cards
    for path in sorted(SEED_CARDS_DIR.glob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            cards.append(json.load(fh))
    return cards


def _get_clickhouse_client():
    host = os.getenv("CLICKHOUSE_HOST")
    if not host:
        return None
    try:
        import clickhouse_connect  # type: ignore

        return clickhouse_connect.get_client(
            host=host,
            port=int(os.getenv("CLICKHOUSE_PORT", "8123")),
            username=os.getenv("CLICKHOUSE_USER", "default"),
            password=os.getenv("CLICKHOUSE_PASSWORD", ""),
            database=os.getenv("CLICKHOUSE_DATABASE", "emergency_assistant"),
            secure=os.getenv("CLICKHOUSE_SECURE", "false").lower() == "true",
        )
    except Exception:
        return None


class ScanRequest(BaseModel):
    topic: str | None = None


class TelemetryEvent(BaseModel):
    query_text: str
    predicted_card_ids: list[str]
    selected_card_id: str
    adapter_version: int
    latency_ms: int = 0
    created_at: str


class TelemetryBatch(BaseModel):
    events: list[TelemetryEvent]


@app.get("/health")
def health() -> dict[str, str]:
    client = _get_clickhouse_client()
    ch_status = "connected" if client is not None else "fallback_seed_files"
    return {"status": "ok", "clickhouse": ch_status}


@app.get("/api/cards")
def list_cards() -> dict[str, Any]:
    cards = _load_seed_cards()
    latest_version = max((int(c.get("version", 1)) for c in cards), default=0)
    return {"latest_version": latest_version, "cards": cards}


@app.get("/api/cards/{card_id}")
def get_card(card_id: str) -> dict[str, Any]:
    for card in _load_seed_cards():
        if card.get("card_id") == card_id:
            return card
    raise HTTPException(status_code=404, detail=f"Card '{card_id}' not found")


@app.get("/api/models/latest")
def get_latest_model() -> dict[str, Any]:
    # Placeholder metadata until Person 2 publishes the first Distil Labs release to ClickHouse.
    return {
        "adapter_version": 0,
        "distil_slm_id": "pending-first-training",
        "base_model_id": "HuggingFaceTB/SmolLM2-135M-Instruct",
        "base_model_gguf_url": "https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/main/SmolLM2-135M-Instruct-Q4_K_M.gguf",
        "base_model_sha256": "replace-with-verified-sha256",
        "adapter_download_url": "/api/models/1/adapter",
        "adapter_sha256": "",
        "adapter_size_bytes": 0,
        "lora_rank": 16,
        "eval_score": 0.0,
        "system_prompt": (
            'You are an offline first-response emergency router. Return ONLY valid JSON '
            '{"card_ids": ["<id1>", ...]} matching contracts/taxonomy.json.'
        ),
        "cards_version_trained_on": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/models/{version}/adapter")
def download_adapter(version: int) -> FileResponse:
    adapter_file = ADAPTERS_DIR / f"adapter-v{version}.gguf"
    if not adapter_file.exists():
        raise HTTPException(status_code=404, detail=f"Adapter v{version} not found")
    return FileResponse(
        path=adapter_file,
        media_type="application/octet-stream",
        filename=adapter_file.name,
    )


@app.get("/api/sync")
def sync_bundle(
    cards_version: int = Query(default=0, ge=0),
    adapter_version: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    all_cards = _load_seed_cards()
    updated_cards = [c for c in all_cards if int(c.get("version", 1)) > cards_version]
    latest_cards_version = max((int(c.get("version", 1)) for c in all_cards), default=0)

    latest_model = get_latest_model()
    adapter_update_available = int(latest_model["adapter_version"]) > adapter_version

    return {
        "server_time": datetime.now(timezone.utc).isoformat(),
        "latest_cards_version": latest_cards_version,
        "updated_cards": updated_cards,
        "deleted_card_ids": [],
        "adapter_update_available": adapter_update_available,
        "latest_model": latest_model if adapter_update_available else None,
    }


@app.post("/api/tavily/scan")
def trigger_tavily_scan(body: ScanRequest | None = None) -> dict[str, Any]:
    topic = body.topic if body and body.topic else "updated first aid CPR emergency guidelines"
    return run_emergency_scan(topic=topic)


@app.post("/api/telemetry", status_code=202)
def ingest_telemetry(batch: TelemetryBatch) -> dict[str, Any]:
    # Person 3: insert batch.events into emergency_assistant.triage_telemetry in ClickHouse.
    return {"accepted": len(batch.events)}
