"""Abuse resistance for the API: per-client rate limits, request-size limits, security headers.

This is application-level protection (one process, one machine). It blunts scripted abuse and
resource-exhaustion requests. It cannot absorb a volumetric DDoS: that has to be stopped upstream
by a CDN / reverse proxy / cloud firewall (see docs/SECURITY.md).
"""
from __future__ import annotations

import json
import time
from collections import OrderedDict, deque
from collections.abc import Callable

JSON_HEADERS = [(b"content-type", b"application/json")]


class RateLimit:
    """Sliding-window limiter: at most `limit` hits per `window` seconds per key.

    Memory is bounded: when more than `max_keys` distinct clients have been seen, the least
    recently used are dropped, so rotating spoofed addresses cannot grow it without limit."""

    def __init__(self, limit: int, window: float = 60.0, max_keys: int = 10_000,
                 clock: Callable[[], float] = time.monotonic):
        self.limit, self.window, self.max_keys, self.clock = limit, window, max_keys, clock
        self._hits: OrderedDict[str, deque] = OrderedDict()

    def __len__(self) -> int:
        return len(self._hits)

    def hit(self, key: str) -> float | None:
        """Record a request. Returns None if allowed, else seconds until it would be."""
        now = self.clock()
        q = self._hits.get(key)
        if q is None:
            q = self._hits[key] = deque()
            while len(self._hits) > self.max_keys:
                self._hits.popitem(last=False)
        else:
            self._hits.move_to_end(key)
        while q and q[0] <= now - self.window:
            q.popleft()
        if len(q) >= self.limit:
            return max(q[0] + self.window - now, 0.001)
        q.append(now)
        return None


async def _respond(send, status: int, body: dict, extra: list | None = None) -> None:
    payload = json.dumps(body).encode()
    await send({"type": "http.response.start", "status": status,
                "headers": JSON_HEADERS + [(b"content-length", str(len(payload)).encode())] + (extra or [])})
    await send({"type": "http.response.body", "body": payload})


def client_ip(scope, trust_proxy: bool) -> str:
    """The caller's address. X-Forwarded-For is attacker-controlled unless a proxy we trust sets
    it, so it is only read when asked for, and then only its last entry (added by that proxy)."""
    if trust_proxy:
        for k, v in scope["headers"]:
            if k == b"x-forwarded-for":
                last = v.decode("latin-1").split(",")[-1].strip()
                if last:
                    return last[:64]
    return (scope.get("client") or ("unknown", 0))[0]


class RateLimitMiddleware:
    """Applies a global limit to every request and tighter ones to named path prefixes."""

    def __init__(self, app, rules: list[tuple[str, RateLimit]], overall: RateLimit | None, trust_proxy: bool = False):
        self.app, self.rules, self.overall, self.trust_proxy = app, rules, overall, trust_proxy

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] == "OPTIONS":
            return await self.app(scope, receive, send)
        ip = client_ip(scope, self.trust_proxy)
        limiters = ([self.overall] if self.overall is not None else []) + [rl for prefix, rl in self.rules if scope["path"].startswith(prefix)]
        for rl in limiters:
            wait = rl.hit(ip)
            if wait is not None:
                secs = max(1, int(wait + 0.999))
                return await _respond(send, 429, {"error": "rate_limited", "detail": "too many requests, slow down"},
                                      [(b"retry-after", str(secs).encode())])
        await self.app(scope, receive, send)


class BodyLimitMiddleware:
    """Rejects oversized request bodies while they stream in, before the framework buffers them.
    Checks the declared Content-Length first, then counts the bytes actually received (a client
    can lie about, or omit, the length). Past the limit it answers 413 itself and tells the app the
    client has gone, so the framework's body parser cannot turn it into a vaguer error and the
    server stops reading."""

    def __init__(self, app, limits: list[tuple[str, int]], default: int = 16 * 1024):
        self.app, self.limits, self.default = app, limits, default

    def _limit(self, path: str) -> int:
        return next((n for prefix, n in self.limits if path.startswith(prefix)), self.default)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        limit = self._limit(scope["path"])
        declared = next((v for k, v in scope["headers"] if k == b"content-length"), None)
        try:
            if declared is not None and int(declared) > limit:
                # an honest oversize upload gets a readable 413 (the browser can finish sending and
                # read it); a absurd declared size gets a hang-up so it cannot make us drain gigabytes
                hang_up = int(declared) > limit * 4
                return await _respond(send, 413, {"detail": "request body is too large"}, [(b"connection", b"close")] if hang_up else None)
        except ValueError:
            return await _respond(send, 400, {"detail": "bad Content-Length"})
        seen = 0
        refused = False

        async def counted_receive():
            nonlocal seen, refused
            if refused:
                return {"type": "http.disconnect"}
            msg = await receive()
            if msg["type"] == "http.request":
                seen += len(msg.get("body", b""))
                if seen > limit:
                    refused = True
                    # Connection: close makes the server hang up instead of draining the rest of the upload
                    await _respond(send, 413, {"detail": "request body is too large"}, [(b"connection", b"close")])
                    return {"type": "http.disconnect"}
            return msg

        # Only hang up on an upload we have not finished reading: streamed with no length, or a
        # large declared body. A small rejected upload has been read in full, so its error can be
        # delivered normally and the user sees a clear message.
        streamed = any(k == b"transfer-encoding" for k, _ in scope["headers"])
        big = declared is not None and int(declared) > 1024 * 1024
        has_body = streamed or big

        async def guarded_send(msg):
            if refused:  # the 413 has been sent; swallow whatever the app tries to say next
                return
            if msg["type"] == "http.response.start" and msg["status"] >= 400 and has_body:
                # a rejected upload: hang up rather than keep reading what the client is still sending
                msg = {**msg, "headers": [*msg["headers"], (b"connection", b"close")]}
            await send(msg)

        await self.app(scope, counted_receive, guarded_send)


class SecurityHeadersMiddleware:
    """Adds defensive headers to every response. The API only returns JSON, so the CSP is
    maximally strict; no-store keeps responses out of shared caches."""

    def __init__(self, app, trust_proxy: bool = False):
        self.app, self.trust_proxy = app, trust_proxy

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        https = self.trust_proxy and any(k == b"x-forwarded-proto" and v == b"https" for k, v in scope["headers"])

        async def with_headers(msg):
            if msg["type"] == "http.response.start":
                h = [(k, v) for k, v in msg["headers"] if k not in (b"server",)]
                h += [(b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"no-referrer"),
                      (b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'"),
                      (b"cache-control", b"no-store"), (b"permissions-policy", b"geolocation=(), camera=(), microphone=()"),
                      (b"x-frame-options", b"DENY")]
                if https:
                    h.append((b"strict-transport-security", b"max-age=31536000; includeSubDomains"))
                msg = {**msg, "headers": h}
            await send(msg)

        await self.app(scope, receive, with_headers)
