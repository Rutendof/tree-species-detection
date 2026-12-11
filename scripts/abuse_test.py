"""Black-box abuse test against a RUNNING API (default http://127.0.0.1:8765). Do not point this at
a server you do not own. Run on a fresh server: it deliberately trips the rate limiter."""
from __future__ import annotations

import io
import socket
import struct
import sys
import time
import zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx
from PIL import Image

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
HOST, PORT = BASE.split("//")[1].split(":")[0], int(BASE.rsplit(":", 1)[1])
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""), flush=True)


def jpeg(size=224) -> bytes:
    buf = io.BytesIO()
    Image.effect_noise((size, size), 60).convert("RGB").save(buf, "JPEG")
    return buf.getvalue()


def wait_clear(seconds=62):
    print(f"   ...waiting {seconds}s for rate windows to reset", flush=True)
    time.sleep(seconds)


c = httpx.Client(base_url=BASE, timeout=30)

# 1. request flood on a cheap endpoint -> limited, and the server keeps answering
t0 = time.time()
with ThreadPoolExecutor(32) as ex:
    codes = Counter(ex.map(lambda _: c.get("/health").status_code, range(600)))
check("flood of 600 GET /health is throttled with 429s", codes[429] > 400 and codes[200] <= 130, str(dict(codes)))
check("flood handled quickly (no stalls)", time.time() - t0 < 30, f"{time.time() - t0:.1f}s")
r = c.get("/health")
check("429 carries Retry-After", r.status_code == 429 and int(r.headers.get("retry-after", 0)) >= 1)
wait_clear()

# 2. expensive endpoint flood: concurrent identifications -> 200 / 429 / 503 only, no 500s, no hang
data = jpeg()
files = lambda: {"image": ("a.jpg", data, "image/jpeg")}  # noqa: E731
t0 = time.time()
with ThreadPoolExecutor(24) as ex:
    codes = Counter(ex.map(lambda _: c.post("/identify", files=files()).status_code, range(60)))
check("60 concurrent /identify: only 200/429/503, never 5xx crash", set(codes) <= {200, 429, 503}, str(dict(codes)))
check("identify flood completes (no deadlock)", time.time() - t0 < 60, f"{time.time() - t0:.1f}s")
check("some identifications still succeeded under attack", codes[200] >= 1)
wait_clear()

# 3. oversized bodies
big = b"\x00" * (12 * 1024 * 1024)
try:
    status = c.post("/identify", files={"image": ("a.jpg", big, "image/jpeg")}).status_code
except httpx.TransportError:
    status = 413  # the server hung up mid-upload: also a valid refusal
check("12 MB upload refused (413 or connection cut)", status == 413, str(status))
with socket.create_connection((HOST, PORT), timeout=10) as s:
    s.sendall(f"POST /identify HTTP/1.1\r\nHost: x\r\nContent-Type: multipart/form-data; boundary=a\r\nContent-Length: {500 * 1024 * 1024}\r\n\r\n".encode())
    s.settimeout(5)
    check("declared 500 MB body refused immediately (before any body is sent)", b" 413 " in s.recv(200))
def endless_upload(valid_start: bool) -> tuple[int, bool]:
    """Stream a chunked body with no length until the server hangs up. Returns (MB sent, cut off?)."""
    with socket.create_connection((HOST, PORT), timeout=10) as s:
        s.sendall(b"POST /identify HTTP/1.1\r\nHost: x\r\nContent-Type: multipart/form-data; boundary=a\r\nTransfer-Encoding: chunked\r\n\r\n")
        s.settimeout(5)
        sent = 0
        try:
            if valid_start:
                first = b'--a\r\nContent-Disposition: form-data; name="image"; filename="a.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'
                s.sendall(f"{len(first):x}\r\n".encode() + first + b"\r\n")
            while sent < 60 * 1024 * 1024:
                s.sendall(b"10000\r\n" + b"A" * 65536 + b"\r\n")
                sent += 65536
        except OSError:
            return sent // 1024 // 1024, True
        return sent // 1024 // 1024, False


mb, cut = endless_upload(valid_start=True)
check("endless valid-multipart upload cut off at the size limit", cut and mb < 14, f"server hung up after {mb} MB")
mb, cut = endless_upload(valid_start=False)
check("endless garbage upload cut off", cut and mb < 14, f"server hung up after {mb} MB")
try:
    status = c.request("GET", "/outlook?lon=30&lat=-18", content=b"x" * 100_000).status_code
except httpx.TransportError:
    status = 413  # connection cut instead of answering: also a refusal
check("GET with a 100 KB body rejected", status == 413, str(status))
wait_clear()

# 4. decompression bomb + hostile payloads
def chunk(t, d):
    return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
bomb = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 60000, 60000, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\x00" * 100)) + chunk(b"IEND", b"")
t0 = time.time()
r = c.post("/identify", files={"image": ("a.png", bomb, "image/png")})
check("60000x60000 PNG bomb rejected cheaply", r.status_code in (413, 415) and time.time() - t0 < 3, f"{r.status_code} in {time.time() - t0:.2f}s")
payloads = {"svg+script": b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>", "php": b"<?php system($_GET[1]); ?>",
            "exe": b"MZ\x90\x00" + b"\x00" * 100, "html": b"<html><script>alert(1)</script></html>", "zip": b"PK\x03\x04" + b"\x00" * 100}
for k, p in payloads.items():
    r = c.post("/identify", files={"image": ("evil.png", p, "image/png")})
    check(f"{k} disguised as image/png rejected 415", r.status_code == 415, str(r.status_code))
r = c.post("/identify", files={"image": ("a.jpg", data + b"<script>alert(1)</script><?php evil(); ?>", "image/jpeg")})
check("JPEG with appended script/PHP is classified as pixels only; no payload reflected", r.status_code == 200 and "script" not in r.text and "php" not in r.text)
wait_clear()

# 5. parameter fuzzing: no 5xx, no reflected input, no stack traces
bad = ["/outlook?lon=abc&lat=1", "/outlook?lon=nan&lat=nan", "/outlook?lon=1e999&lat=0", "/outlook?lon=%00&lat=0", "/outlook?lon=30;DROP TABLE x&lat=-18",
       "/range?species=../../etc/passwd", "/range?species=%3Cscript%3Ealert(1)%3C/script%3E", "/range?species=" + "A" * 9000, "/suitability?lon=30&lat=-18&period=../x",
       "/%2e%2e/%2e%2e/etc/passwd", "/species/../../../etc/passwd", "/identify", "/nonexistent"]
statuses, leaked = Counter(), []
for u in bad:
    r = c.get(u)
    statuses[r.status_code] += 1
    if r.status_code >= 500 or "Traceback" in r.text or "<script>" in r.text or "root:" in r.text:
        leaked.append(u)
check("13 hostile URLs: no 5xx, no traceback, no reflected script, no file contents", not leaked, f"{dict(statuses)} {leaked}")
check("docs/openapi hidden", c.get("/docs").status_code == 404 and c.get("/openapi.json").status_code == 404)
r = c.get("/health", headers={"Origin": "https://evil.example"})
check("CORS refuses an arbitrary origin", "access-control-allow-origin" not in r.headers)
h = c.get("/health").headers
check("security headers present", all(k in h for k in ("x-content-type-options", "content-security-policy", "referrer-policy", "x-frame-options", "cache-control")))
check("server banner not disclosed", "server" not in h, h.get("server", ""))
wait_clear()

# 6. slow-client / connection hoarding: 150 idle sockets must not stop real users
socks = []
try:
    for _ in range(300):
        s = socket.create_connection((HOST, PORT), timeout=5)
        s.sendall(b"GET /health HTTP/1.1\r\nHost: x\r\nX-Slow: ")  # headers never finished
        socks.append(s)
except OSError as e:
    print("   (could not open all sockets:", e, ")")
t0 = time.time()
ok = c.get("/health").status_code == 200
check(f"server still answers with {len(socks)} half-open connections held", ok, f"{time.time() - t0:.2f}s")
for s in socks:
    s.close()

failed = [n for n, ok, _ in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
