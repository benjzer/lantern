"""Stage 1: Tavily continuous scanner for first-response guidelines & emergency updates."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

TRUSTED_DOMAINS = [
    "redcross.org",
    "cpr.heart.org",
    "cdc.gov",
    "who.int",
    "nhs.uk",
    "ready.gov",
    "stopthebleed.org",
]

DEFAULT_TOPICS = [
    "updated AHA CPR and first aid guidelines",
    "Red Cross emergency first response guidance update",
    "CDC emergency hazard public health alert",
]


def run_emergency_scan(
    topic: str,
    max_results: int = 5,
    store: Any = None,
) -> dict[str, Any]:
    """Search authoritative first-response sources via Tavily (key read from env only)."""
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    now_iso = datetime.now(timezone.utc).isoformat()
    if not api_key:
        return {
            "status": "skipped",
            "reason": "TAVILY_API_KEY is not set in environment",
            "topic": topic,
            "discovered_at": now_iso,
            "count": 0,
            "results": [],
        }

    from tavily import TavilyClient  # type: ignore

    client = TavilyClient(api_key=api_key)
    response = client.search(
        query=topic,
        search_depth="advanced",
        max_results=max_results,
        include_domains=TRUSTED_DOMAINS,
    )

    items = [
        {
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "snippet": (r.get("content") or "")[:400],
            "score": r.get("score"),
        }
        for r in response.get("results", [])
    ]

    if store is not None and items:
        store.record_knowledge_items(query=topic, items=items)

    return {
        "status": "ok",
        "topic": topic,
        "discovered_at": now_iso,
        "count": len(items),
        "results": items,
    }
