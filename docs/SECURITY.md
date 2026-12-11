# Security notes

What this project defends against, what it does not, and how to run it safely.

## Threat model

A public, unauthenticated service with two costly operations: running a neural network on an
uploaded image (`/identify`) and computing a map for one species (`/range`). It stores nothing:
no accounts, no database, no uploaded files. Risks are therefore resource exhaustion and
hostile input, not data theft.

## Denial of service

Application-level controls in `miti/security.py` and `miti/api.py`, all covered by tests:

| Control | Default | Effect |
|---|---|---|
| Per-client rate limit, all routes | 120 / minute | 429 with `Retry-After` |
| Per-client limit, `/identify` | 12 / minute | blunts scripted inference abuse |
| Per-client limit, `/range` | 30 / minute | |
| Concurrent inferences | 2 (`MITI_IDENTIFY_SLOTS`) | extra requests get 503, not an unbounded queue |
| Request body limit | `/identify`: 10 MB + 64 KB; everything else: 16 KB | rejected from `Content-Length`, and again while streaming, before buffering |
| Image pixel limit | 40 million | decompression bombs refused before decoding |
| Animated images | refused | caps decode cost |
| `/range` cache + step snapped to 0.5 deg | | repeated requests cost nothing; cache cannot be flooded with distinct keys |
| Limiter memory | at most 10,000 tracked clients | spoofed addresses cannot exhaust memory |
| uvicorn `--limit-concurrency 1000`, `--timeout-keep-alive 5` | in the Dockerfile | bounds memory. Idle sockets must not use up the slots, so the ceiling is high; CPU-heavy work is capped separately above |
| Container | non-root, read-only filesystem, all capabilities dropped, 1 GB / 128 pids | contains a compromise |

**What this cannot do.** A volumetric or distributed attack saturates the network link before
this code runs, and per-IP limits mean little when attackers have thousands of addresses. Put the
service behind a CDN or cloud firewall (Cloudflare, AWS Shield/WAF, Vercel Firewall, an nginx
rate limit) and keep these limits as a second layer. Set `MITI_TRUST_PROXY=1` only when running
behind a proxy you control that sets `X-Forwarded-For`; otherwise the header is ignored because
clients can forge it.

## Malicious uploads

* Only JPEG, PNG and WebP are accepted. The type is decided by decoding the bytes, never by the
  filename or `Content-Type`, so a script, PHP, an executable, an SVG or a PDF renamed `.png` is refused (415).
* The upload is held in memory, decoded to pixels, and discarded. It is never written to disk,
  executed, or served back, and the filename is never used, so path traversal and stored-file
  attacks have nothing to act on. A JPEG with a script appended is handled as pixels only.
* Responses are JSON with `nosniff`, a `default-src 'none'` CSP and `no-store`.

## Web app

* Production builds carry a Content-Security-Policy: no inline script, no plugins, network access
  only to the site, the API and the map tiles. `public/_headers` adds framing, MIME-sniffing and
  referrer protection on hosts that honour it.
* No `innerHTML` or `eval`; React escapes all text. Anything read back from `localStorage`
  (journal, saved trees, theme) is re-validated before use, so tampered storage cannot inject
  markup or a `javascript:` image.
* The service worker caches only the app's own static files, never API responses or uploads.
* Outbound links use `rel="noreferrer"`. The shareable URL is parsed against a whitelist.

## Configuration checklist

* `MITI_CORS`: the exact web origin(s), comma-separated. Never `*`. Default allows localhost only.
* `MITI_DOCS`: leave unset in production (the API docs are off).
* Serve over HTTPS; HSTS is sent when a trusted proxy reports `X-Forwarded-Proto: https`.
* Nginx equivalent of `_headers`: `add_header X-Content-Type-Options nosniff always;`
  `add_header X-Frame-Options DENY always;` `add_header Referrer-Policy strict-origin-when-cross-origin always;`

## Testing

`pytest tests/test_security.py` (rate limits, body limits, headers, CORS, hostile uploads and
parameters) and `python -m scripts.abuse_test` against a running server (floods, oversized and
chunked bodies, a 60000x60000 PNG bomb, disguised payloads, 150 half-open connections).
Dependency audit: `npm audit --omit=dev` (shipped web code: clean after upgrading maplibre-gl to 5.24.1+, which fixes an XSS sanitizer bypass) and `pip-audit` (only the local installer `pip` was flagged; the Dockerfile upgrades it). Remaining `npm audit` findings are in dev tooling (vitest, esbuild dev server) and are not shipped.

## Known limitation: slow-header attacks (slowloris)

uvicorn has no timeout for a request whose headers never finish arriving, so an attacker can hold
many idle sockets open. The abuse test shows the server keeps answering normal users while 300 such
connections are held, but there is no upper bound beyond the operating system's. Run behind nginx,
Caddy or a cloud load balancer, which close such connections (`client_header_timeout 10s;`
`client_body_timeout 10s;` in nginx).
