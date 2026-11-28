"""Stage 4: Notify registered mobile apps when new cards or LoRA adapters are available.

Uses Expo Push API (https://exp.host/--/api/v2/push/send). Optional EXPO_ACCESS_TOKEN
is read strictly from environment variables.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"


def notify_devices_of_update(
    store: Any,
    latest_cards_version: int,
    latest_adapter_version: int,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Send push alerts to devices whose cached cards or adapter version is behind."""
    devices = store.list_active_devices()
    outdated = [
        d
        for d in devices
        if int(d.get("cards_version", 0)) < latest_cards_version
        or int(d.get("adapter_version", 0)) < latest_adapter_version
    ]

    if not outdated:
        return {"notified": 0, "status": "no_outdated_devices"}

    messages = [
        {
            "to": d["push_token"],
            "title": "Lantern Offline Update Ready",
            "body": (
                f"New emergency cards (v{latest_cards_version}) "
                f"and model (v{latest_adapter_version}) ready. Open Lantern while online to sync."
            ),
            "data": {
                "type": "lantern_sync_available",
                "latest_cards_version": latest_cards_version,
                "latest_adapter_version": latest_adapter_version,
            },
        }
        for d in outdated
        if str(d.get("push_token", "")).startswith("ExponentPushToken[")
    ]

    if dry_run or not messages:
        return {
            "notified": 0,
            "eligible_devices": len(outdated),
            "valid_expo_tokens": len(messages),
            "status": "dry_run" if dry_run else "no_expo_tokens",
        }

    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    expo_token = os.getenv("EXPO_ACCESS_TOKEN", "").strip()
    if expo_token:
        headers["Authorization"] = f"Bearer {expo_token}"

    try:
        resp = httpx.post(EXPO_PUSH_URL, headers=headers, json=messages, timeout=20.0)
        return {
            "notified": len(messages) if resp.is_success else 0,
            "http_status": resp.status_code,
            "status": "sent" if resp.is_success else "error",
        }
    except Exception as exc:
        return {"notified": 0, "status": "error", "error": str(exc)}
