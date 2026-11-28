"""Stage 3: Trigger Distil Labs retraining when cards or telemetry change.

Reads DISTIL_API_KEY / DISTIL_DATASET_ID strictly from environment variables.
"""

from __future__ import annotations

import os
from typing import Any

import httpx


def trigger_distil_retrain(
    cards_version: int,
    reason: str,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Kick off a Distil Labs retraining job via REST API when configured."""
    api_key = os.getenv("DISTIL_API_KEY", "").strip()
    dataset_id = os.getenv("DISTIL_BASE_DATASET_ID", "").strip()
    api_base = os.getenv("DISTIL_API_BASE_URL", "https://api.distillabs.ai").rstrip("/")

    if not api_key or not dataset_id:
        return {
            "triggered": False,
            "status": "skipped",
            "reason": "DISTIL_API_KEY or DISTIL_BASE_DATASET_ID not set in environment",
            "cards_version": cards_version,
        }

    if dry_run:
        return {
            "triggered": False,
            "status": "dry_run",
            "reason": reason,
            "dataset_id": dataset_id,
            "cards_version": cards_version,
        }

    # Note: Person 2/3 can wire the exact Distil Labs expand + slm create-from-dataset call
    # once the agreed root Dataset id is produced in Phase 2/3.
    try:
        resp = httpx.post(
            f"{api_base}/v1/slms",
            headers={"Authorization": f"Bearer {api_key}"},
            json={"dataset_id": dataset_id, "metadata": {"cards_version": cards_version, "reason": reason}},
            timeout=30.0,
        )
        return {
            "triggered": resp.is_success,
            "status": "submitted" if resp.is_success else "error",
            "http_status": resp.status_code,
            "cards_version": cards_version,
        }
    except Exception as exc:
        return {
            "triggered": False,
            "status": "error",
            "error": str(exc),
            "cards_version": cards_version,
        }
