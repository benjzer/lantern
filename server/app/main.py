"""FastAPI backend for Lantern (Offline Emergency Assistant).

Public mobile routes:
  - GET  /health
  - GET  /api/sync
  - GET  /api/cards, /api/cards/{card_id}
  - GET  /api/models/latest, /api/models/{version}/adapter
  - POST /api/devices/register
  - POST /api/telemetry

Admin-protected pipeline routes (require X-Admin-Key header; keys read from env only):
  - POST /api/tavily/scan
  - POST /api/pipeline/run   (ideal target for Google Cloud Scheduler or live demo button)
  - GET  /api/pipeline/runs
  - POST /api/models/publish
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.auth import require_admin_key
from app.store import ROOT_DIR, store
from workers.notifier import notify_devices_of_update
from workers.pipeline import run_update_pipeline
from workers.tavily_scanner import run_emergency_scan

ADAPTERS_DIR = Path(os.getenv("ADAPTERS_DIR", str(ROOT_DIR / "ml" / "artifacts")))

app = FastAPI(
    title="Lantern API",
    version="0.2.0",
)


class ScanRequest(BaseModel):
    topic: str | None = None


class PipelineRunRequest(BaseModel):
    topics: list[str] | None = None
    dry_run: bool = False
    trigger_retrain: bool = False


class DeviceRegistration(BaseModel):
    device_id: str = Field(min_length=3, max_length=128)
    push_token: str = Field(min_length=8, max_length=256)
    platform: str = Field(pattern="^(ios|android|web)$")
    cards_version: int = Field(default=0, ge=0)
    adapter_version: int = Field(default=0, ge=0)


class ModelReleasePublish(BaseModel):
    adapter_version: int = Field(ge=1)
    distil_slm_id: str = ""
    base_model_id: str
    base_model_gguf_url: str
    base_model_sha256: str
    adapter_download_url: str
    adapter_sha256: str
    adapter_size_bytes: int = Field(ge=0)
    lora_rank: int = 16
    eval_score: float = 0.0
    system_prompt: str
    cards_version_trained_on: int = Field(ge=1)
    notify_devices: bool = True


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
    return {"status": "ok", "clickhouse": store.health_status()}


@app.get("/api/cards")
def list_cards() -> dict[str, Any]:
    latest_version, cards = store.list_cards(since_version=0)
    return {"latest_version": latest_version, "cards": cards}


@app.get("/api/cards/{card_id}")
def get_card(card_id: str) -> dict[str, Any]:
    card = store.get_card(card_id)
    if card is None:
        raise HTTPException(status_code=404, detail=f"Card '{card_id}' not found")
    return card


@app.get("/api/models/latest")
def get_latest_model() -> dict[str, Any]:
    return store.get_latest_model()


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
    latest_cards_version, updated_cards = store.list_cards(since_version=cards_version)
    latest_model = store.get_latest_model()
    adapter_update_available = int(latest_model["adapter_version"]) > adapter_version

    return {
        "server_time": datetime.now(timezone.utc).isoformat(),
        "latest_cards_version": latest_cards_version,
        "updated_cards": updated_cards,
        "deleted_card_ids": [],
        "adapter_update_available": adapter_update_available,
        "latest_model": latest_model if adapter_update_available else None,
    }


@app.post("/api/devices/register", status_code=201)
def register_device(body: DeviceRegistration) -> dict[str, Any]:
    return store.register_device(body.model_dump())


@app.post("/api/telemetry", status_code=202)
def ingest_telemetry(batch: TelemetryBatch) -> dict[str, Any]:
    accepted = store.record_telemetry([e.model_dump() for e in batch.events])
    return {"accepted": accepted}


@app.post("/api/tavily/scan", dependencies=[Depends(require_admin_key)])
def trigger_tavily_scan(body: ScanRequest | None = None) -> dict[str, Any]:
    topic = body.topic if body and body.topic else "updated first aid CPR emergency guidelines"
    return run_emergency_scan(topic=topic, store=store)


@app.post("/api/pipeline/run", dependencies=[Depends(require_admin_key)])
def trigger_pipeline_run(body: PipelineRunRequest | None = None) -> dict[str, Any]:
    req = body or PipelineRunRequest()
    return run_update_pipeline(
        store=store,
        topics=req.topics,
        trigger="api",
        dry_run=req.dry_run,
        trigger_retrain=req.trigger_retrain,
    )


@app.get("/api/pipeline/runs", dependencies=[Depends(require_admin_key)])
def list_pipeline_runs(limit: int = Query(default=20, ge=1, le=50)) -> dict[str, Any]:
    return {"runs": store.list_pipeline_runs(limit=limit)}


@app.post("/api/models/publish", status_code=201, dependencies=[Depends(require_admin_key)])
def publish_model(body: ModelReleasePublish) -> dict[str, Any]:
    payload = body.model_dump(exclude={"notify_devices"})
    payload["created_at"] = datetime.now(timezone.utc).isoformat()
    release = store.publish_model_release(payload)

    notify_result: dict[str, Any] = {"notified": 0, "status": "skipped"}
    if body.notify_devices:
        latest_cards_version, _ = store.list_cards(since_version=0)
        notify_result = notify_devices_of_update(
            store=store,
            latest_cards_version=latest_cards_version,
            latest_adapter_version=body.adapter_version,
        )
    return {"release": release, "notify": notify_result}
