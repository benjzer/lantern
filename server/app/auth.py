"""Admin API key guard for sensitive backend triggers (scan, pipeline, publish).

Reads ADMIN_API_KEY strictly from environment variables so no secrets are ever stored in git.
"""

from __future__ import annotations

import hmac
import os

from fastapi import Header, HTTPException


def require_admin_key(x_admin_key: str | None = Header(default=None, alias="X-Admin-Key")) -> None:
    expected = os.getenv("ADMIN_API_KEY", "").strip()
    allow_dev = os.getenv("ALLOW_UNAUTHENTICATED_ADMIN", "false").lower() == "true"

    if not expected:
        if allow_dev:
            return
        raise HTTPException(
            status_code=503,
            detail=(
                "Admin endpoints are disabled because ADMIN_API_KEY is not configured. "
                "Set ADMIN_API_KEY in your environment (never commit it to git)."
            ),
        )

    if not x_admin_key or not hmac.compare_digest(x_admin_key, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing X-Admin-Key header")
