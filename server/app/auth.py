"""Deny-by-default API key guards and HMAC bundle signing for Lantern.

All secrets are read strictly from environment variables (never stored in git).
"""

from __future__ import annotations

import hashlib
import hmac
import os

from fastapi import Header, HTTPException


def _verify_key(provided: str | None, env_var: str, header_name: str) -> None:
    expected = os.getenv(env_var, "").strip()
    if not expected:
        raise HTTPException(
            status_code=503,
            detail=f"Endpoint disabled because {env_var} is not configured in the server environment.",
        )
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail=f"Invalid or missing {header_name} header")


def require_admin_key(x_admin_key: str | None = Header(default=None, alias="X-Admin-Key")) -> None:
    """Strictly require X-Admin-Key on all administrative/pipeline endpoints."""
    _verify_key(x_admin_key, "ADMIN_API_KEY", "X-Admin-Key")


def require_client_key(x_client_key: str | None = Header(default=None, alias="X-Client-Key")) -> None:
    """Strictly require X-Client-Key on mobile write endpoints (telemetry & device registration)."""
    _verify_key(x_client_key, "CLIENT_API_KEY", "X-Client-Key")


def compute_bundle_signature(payload_bytes: bytes) -> str | None:
    """Return 'sha256=<hex>' HMAC signature when BUNDLE_SIGNING_SECRET is configured."""
    secret = os.getenv("BUNDLE_SIGNING_SECRET", "").strip()
    if not secret:
        return None
    digest = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    return f"sha256={digest}"
