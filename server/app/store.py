"""Storage abstraction backed by ClickHouse with automatic local seed-file fallback."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
SEED_CARDS_DIR = ROOT_DIR / "data" / "seed-cards"
DEFAULT_BASE_MODEL = "HuggingFaceTB/SmolLM2-135M-Instruct"
DEFAULT_BASE_GGUF_URL = (
    "https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/main/"
    "SmolLM2-135M-Instruct-Q4_K_M.gguf"
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_seed_cards_from_disk() -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    if not SEED_CARDS_DIR.exists():
        return cards
    for path in sorted(SEED_CARDS_DIR.glob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            cards.append(json.load(fh))
    return cards


class LanternStore:
    """Reads/writes cards, model releases, devices, telemetry, and pipeline runs.

    Uses ClickHouse when CLICKHOUSE_HOST is set; otherwise keeps an in-memory store
    pre-populated from data/seed-cards/*.json so local/offline development always works.
    """

    def __init__(self) -> None:
        self._cards: dict[str, dict[str, Any]] = {
            c["card_id"]: c for c in load_seed_cards_from_disk()
        }
        self._model_releases: list[dict[str, Any]] = [
            {
                "adapter_version": 0,
                "distil_slm_id": "pending-first-training",
                "base_model_id": DEFAULT_BASE_MODEL,
                "base_model_gguf_url": DEFAULT_BASE_GGUF_URL,
                "base_model_sha256": "pending-verified-sha256",
                "adapter_download_url": "/api/models/1/adapter",
                "adapter_sha256": "",
                "adapter_size_bytes": 0,
                "lora_rank": 16,
                "eval_score": 0.0,
                "system_prompt": (
                    'You are an offline first-response emergency router. Output ONLY valid JSON '
                    '{"card_ids": ["<id1>", ...]} matching contracts/taxonomy.json.'
                ),
                "cards_version_trained_on": 1,
                "created_at": utc_now_iso(),
            }
        ]
        self._devices: dict[str, dict[str, Any]] = {}
        self._knowledge_ingest: list[dict[str, Any]] = []
        self._telemetry: list[dict[str, Any]] = []
        self._pipeline_runs: list[dict[str, Any]] = []

    def _ch_client(self):
        host = os.getenv("CLICKHOUSE_HOST", "").strip()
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

    def health_status(self) -> str:
        client = self._ch_client()
        if client is None:
            return "fallback_memory"
        try:
            client.command("SELECT 1")
            return "connected"
        except Exception:
            return "unreachable_fallback"

    def list_cards(self, since_version: int = 0) -> tuple[int, list[dict[str, Any]]]:
        client = self._ch_client()
        if client is not None:
            try:
                rows = client.query(
                    "SELECT version, card_json FROM cards FINAL WHERE is_deleted = 0"
                ).result_rows
                if rows:
                    all_cards = [json.loads(r[1]) for r in rows]
                    latest_v = max(int(r[0]) for r in rows)
                    filtered = [c for c in all_cards if int(c.get("version", 1)) > since_version]
                    return latest_v, filtered
            except Exception:
                pass

        all_cards = list(self._cards.values())
        latest_v = max((int(c.get("version", 1)) for c in all_cards), default=0)
        filtered = [c for c in all_cards if int(c.get("version", 1)) > since_version]
        return latest_v, filtered

    def get_card(self, card_id: str) -> dict[str, Any] | None:
        _, cards = self.list_cards(since_version=0)
        for c in cards:
            if c.get("card_id") == card_id:
                return c
        return None

    def upsert_card(self, card: dict[str, Any]) -> dict[str, Any]:
        cid = card["card_id"]
        self._cards[cid] = card
        client = self._ch_client()
        if client is not None:
            try:
                client.insert(
                    "cards",
                    [
                        [
                            cid,
                            int(card["version"]),
                            card["title"],
                            card["category"],
                            card["severity"],
                            card["summary"],
                            1 if card.get("call_emergency_immediately") else 0,
                            list(card.get("keywords", [])),
                            json.dumps(card),
                            0,
                            datetime.now(timezone.utc),
                        ]
                    ],
                    column_names=[
                        "card_id",
                        "version",
                        "title",
                        "category",
                        "severity",
                        "summary",
                        "call_emergency_immediately",
                        "keywords",
                        "card_json",
                        "is_deleted",
                        "updated_at",
                    ],
                )
            except Exception:
                pass
        return card

    def get_latest_model(self) -> dict[str, Any]:
        client = self._ch_client()
        if client is not None:
            try:
                res = client.query(
                    "SELECT adapter_version, distil_slm_id, base_model_id, base_model_gguf_url, "
                    "base_model_sha256, adapter_download_url, adapter_sha256, adapter_size_bytes, "
                    "lora_rank, eval_score, system_prompt, cards_version_trained_on, created_at "
                    "FROM model_releases FINAL WHERE is_active = 1 "
                    "ORDER BY adapter_version DESC LIMIT 1"
                ).result_rows
                if res:
                    r = res[0]
                    return {
                        "adapter_version": int(r[0]),
                        "distil_slm_id": r[1],
                        "base_model_id": r[2],
                        "base_model_gguf_url": r[3],
                        "base_model_sha256": r[4],
                        "adapter_download_url": r[5],
                        "adapter_sha256": r[6],
                        "adapter_size_bytes": int(r[7]),
                        "lora_rank": int(r[8]),
                        "eval_score": float(r[9]),
                        "system_prompt": r[10],
                        "cards_version_trained_on": int(r[11]),
                        "created_at": r[12].isoformat() if hasattr(r[12], "isoformat") else str(r[12]),
                    }
            except Exception:
                pass
        return max(self._model_releases, key=lambda m: int(m["adapter_version"]))

    def publish_model_release(self, release: dict[str, Any]) -> dict[str, Any]:
        self._model_releases.append(release)
        client = self._ch_client()
        if client is not None:
            try:
                client.insert(
                    "model_releases",
                    [
                        [
                            int(release["adapter_version"]),
                            release.get("distil_slm_id", ""),
                            release["base_model_id"],
                            release["base_model_gguf_url"],
                            release["base_model_sha256"],
                            release["adapter_download_url"],
                            release["adapter_sha256"],
                            int(release["adapter_size_bytes"]),
                            int(release.get("lora_rank", 16)),
                            float(release.get("eval_score", 0.0)),
                            release["system_prompt"],
                            int(release.get("cards_version_trained_on", 1)),
                            1,
                            datetime.now(timezone.utc),
                        ]
                    ],
                    column_names=[
                        "adapter_version",
                        "distil_slm_id",
                        "base_model_id",
                        "base_model_gguf_url",
                        "base_model_sha256",
                        "adapter_download_url",
                        "adapter_sha256",
                        "adapter_size_bytes",
                        "lora_rank",
                        "eval_score",
                        "system_prompt",
                        "cards_version_trained_on",
                        "is_active",
                        "created_at",
                    ],
                )
            except Exception:
                pass
        return release

    def register_device(self, device: dict[str, Any]) -> dict[str, Any]:
        record = {**device, "updated_at": utc_now_iso()}
        self._devices[device["device_id"]] = record
        client = self._ch_client()
        if client is not None:
            try:
                client.insert(
                    "device_tokens",
                    [
                        [
                            device["device_id"],
                            device["push_token"],
                            device["platform"],
                            int(device.get("cards_version", 0)),
                            int(device.get("adapter_version", 0)),
                            1,
                            datetime.now(timezone.utc),
                        ]
                    ],
                    column_names=[
                        "device_id",
                        "push_token",
                        "platform",
                        "cards_version",
                        "adapter_version",
                        "is_active",
                        "updated_at",
                    ],
                )
            except Exception:
                pass
        return record

    def list_active_devices(self) -> list[dict[str, Any]]:
        client = self._ch_client()
        if client is not None:
            try:
                rows = client.query(
                    "SELECT device_id, push_token, platform, cards_version, adapter_version "
                    "FROM device_tokens FINAL WHERE is_active = 1"
                ).result_rows
                if rows:
                    return [
                        {
                            "device_id": r[0],
                            "push_token": r[1],
                            "platform": r[2],
                            "cards_version": int(r[3]),
                            "adapter_version": int(r[4]),
                        }
                        for r in rows
                    ]
            except Exception:
                pass
        return list(self._devices.values())

    def record_knowledge_items(self, query: str, items: list[dict[str, Any]]) -> int:
        now = datetime.now(timezone.utc)
        for item in items:
            self._knowledge_ingest.append({"query": query, **item, "discovered_at": now.isoformat()})
        client = self._ch_client()
        if client is not None and items:
            try:
                client.insert(
                    "knowledge_ingest",
                    [
                        [
                            query,
                            item.get("url", ""),
                            item.get("title", ""),
                            item.get("snippet", ""),
                            item.get("related_card_id"),
                            "new",
                            now,
                        ]
                        for item in items
                    ],
                    column_names=[
                        "query",
                        "source_url",
                        "title",
                        "snippet",
                        "related_card_id",
                        "status",
                        "discovered_at",
                    ],
                )
            except Exception:
                pass
        return len(items)

    def record_telemetry(self, events: list[dict[str, Any]]) -> int:
        self._telemetry.extend(events)
        client = self._ch_client()
        if client is not None and events:
            try:
                client.insert(
                    "triage_telemetry",
                    [
                        [
                            ev["query_text"],
                            list(ev.get("predicted_card_ids", [])),
                            ev["selected_card_id"],
                            int(ev.get("adapter_version", 0)),
                            int(ev.get("latency_ms", 0)),
                            datetime.now(timezone.utc),
                        ]
                        for ev in events
                    ],
                    column_names=[
                        "query_text",
                        "predicted_card_ids",
                        "selected_card_id",
                        "adapter_version",
                        "latency_ms",
                        "created_at",
                    ],
                )
            except Exception:
                pass
        return len(events)

    def record_pipeline_run(self, run: dict[str, Any]) -> None:
        self._pipeline_runs.insert(0, run)
        self._pipeline_runs = self._pipeline_runs[:50]
        client = self._ch_client()
        if client is not None:
            try:
                client.insert(
                    "pipeline_runs",
                    [
                        [
                            run["trigger"],
                            run["status"],
                            int(run.get("tavily_results", 0)),
                            int(run.get("cards_updated", 0)),
                            1 if run.get("retrain_triggered") else 0,
                            int(run.get("devices_notified", 0)),
                            json.dumps(run),
                            datetime.fromisoformat(run["started_at"]),
                            datetime.fromisoformat(run["finished_at"]),
                        ]
                    ],
                    column_names=[
                        "trigger",
                        "status",
                        "tavily_results",
                        "cards_updated",
                        "retrain_triggered",
                        "devices_notified",
                        "summary_json",
                        "started_at",
                        "finished_at",
                    ],
                )
            except Exception:
                pass

    def list_pipeline_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        return self._pipeline_runs[:limit]


store = LanternStore()
