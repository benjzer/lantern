"""Continuous update pipeline orchestrator for Lantern.

Runs the 4 stages end-to-end:
  1. Tavily emergency knowledge scan -> ClickHouse `knowledge_ingest`
  2. Card draft/update + JSON Schema validation -> ClickHouse `cards`
  3. Distil Labs retraining trigger (when cards changed) -> `model_releases`
  4. Push notification to registered apps -> Expo Push API

Can be triggered via:
  - HTTP: POST /api/pipeline/run (e.g. Google Cloud Scheduler or live demo button)
  - CLI loop: python -m workers.pipeline --loop --interval-seconds 21600
"""

from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone
from typing import Any

from app.store import store as default_store
from workers.card_updater import apply_tavily_updates
from workers.notifier import notify_devices_of_update
from workers.retrain_trigger import trigger_distil_retrain
from workers.tavily_scanner import DEFAULT_TOPICS, run_emergency_scan


def run_update_pipeline(
    store: Any = default_store,
    topics: list[str] | None = None,
    trigger: str = "api",
    dry_run: bool = False,
    trigger_retrain: bool = False,
) -> dict[str, Any]:
    started_at = datetime.now(timezone.utc).isoformat()
    scan_topics = topics or DEFAULT_TOPICS

    all_findings: list[dict[str, Any]] = []
    scan_reports: list[dict[str, Any]] = []
    for topic in scan_topics:
        res = run_emergency_scan(topic=topic, max_results=5, store=store)
        scan_reports.append(
            {"topic": topic, "status": res.get("status"), "count": res.get("count", 0)}
        )
        all_findings.extend(res.get("results", []))

    card_updates = apply_tavily_updates(all_findings, store=store, dry_run=dry_run)
    latest_cards_version, _ = store.list_cards(since_version=0)
    latest_model = store.get_latest_model()
    latest_adapter_version = int(latest_model.get("adapter_version", 0))

    retrain_report: dict[str, Any] = {"triggered": False, "status": "not_needed"}
    if card_updates or trigger_retrain:
        retrain_report = trigger_distil_retrain(
            cards_version=latest_cards_version,
            reason=f"{len(card_updates)} card update(s) from Tavily scan",
            dry_run=dry_run or not trigger_retrain,
        )

    notify_report = notify_devices_of_update(
        store=store,
        latest_cards_version=latest_cards_version,
        latest_adapter_version=latest_adapter_version,
        dry_run=dry_run,
    )

    finished_at = datetime.now(timezone.utc).isoformat()
    summary = {
        "trigger": trigger,
        "status": "ok",
        "dry_run": dry_run,
        "started_at": started_at,
        "finished_at": finished_at,
        "tavily_results": len(all_findings),
        "scans": scan_reports,
        "cards_updated": len(card_updates),
        "card_updates": card_updates,
        "latest_cards_version": latest_cards_version,
        "retrain_triggered": bool(retrain_report.get("triggered")),
        "retrain": retrain_report,
        "devices_notified": int(notify_report.get("notified", 0)),
        "notify": notify_report,
    }
    store.record_pipeline_run(summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Lantern continuous update worker")
    parser.add_argument("--loop", action="store_true", help="Run continuously on an interval")
    parser.add_argument(
        "--interval-seconds",
        type=int,
        default=int(os.getenv("PIPELINE_INTERVAL_SECONDS", "21600")),
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    while True:
        report = run_update_pipeline(trigger="schedule" if args.loop else "cli", dry_run=args.dry_run)
        print(json.dumps(report, indent=2), flush=True)
        if not args.loop:
            break
        time.sleep(args.interval_seconds)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
