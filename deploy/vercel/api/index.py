"""Vercel entry point: the Tree Species Detection API, served under /api.

The web app is static files; this function answers /api/identify, /api/outlook, /api/suitability,
/api/range, /api/species and /api/health. Vercel passes the full path, so the /api prefix is
removed before the app sees it. Nothing is written to disk.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("MITI_TRUST_PROXY", "1")   # behind Vercel's proxy, rate limits must key on the real client address

from miti.api import create_app  # noqa: E402

_inner = create_app()


class StripApiPrefix:
    """The rewrite in vercel.json hands the function /api/index?miti_path=<original path after /api/>."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            path = scope["path"]
            if path == "/api/index":
                qs = parse_qs(scope.get("query_string", b"").decode("latin-1"), keep_blank_values=True)
                rest = (qs.pop("miti_path", [""])[0]).lstrip("/")
                query = urlencode([(k, v) for k, vs in qs.items() for v in vs]).encode("latin-1")
                scope = dict(scope, path="/" + rest, raw_path=("/" + rest).encode(), query_string=query)
            elif path.startswith("/api/"):
                scope = dict(scope, path=path[4:], raw_path=path[4:].encode())
        await self.app(scope, receive, send)


app = StripApiPrefix(_inner)
