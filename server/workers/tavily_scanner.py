"""Tavily continuous scanner for first-response guidelines & emergency updates."""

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


def run_emergency_scan(topic: str, max_results: int = 5) -> dict[str, Any]:
    """Search authoritative first-response sources via Tavily."""
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return {
            "status": "skipped",
            "reason": "TAVILY_API_KEY is not set",
            "topic": topic,
            "discovered_at": datetime.now(timezone.utc).isoformat(),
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

    # Person 3: persist items into ClickHouse `knowledge_ingest` and draft card updates.
    return {
        "status": "ok",
        "topic": topic,
        "discovered_at": datetime.now(timezone.utc).isoformat(),
        "count": len(items),
        "results": items,
    }
