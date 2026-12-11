"""Abuse resistance: rate limits, body limits, concurrency, headers, CORS, hostile uploads."""
import io
import struct
import zlib

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from miti import api, identify
from miti.security import RateLimit


class Fake:
    def predict_proba(self, env):
        p = np.clip(env[:, 0], 0, 1)
        return np.c_[1 - p, p]


def sampler(points, period="current"):
    return np.full((len(points), 7), 0.8)


def make_client(**kw):
    labels = ["Adansonia digitata", "Colophospermum mopane"]
    ident = identify.Identifier(lambda im: np.array([0.2, 0.1]), labels, 1.0, 0.6)
    app = api.create_app(identifier=ident, models={"Adansonia digitata": Fake()}, sampler=sampler, reliability={}, **kw)
    return TestClient(app)


def img_bytes(fmt="PNG", size=64, **save):
    arr = np.random.default_rng(1).integers(0, 255, (size, size, 3), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format=fmt, **save)
    return buf.getvalue()


# ---- the limiter itself -------------------------------------------------
def test_ratelimit_allows_up_to_limit_then_blocks_with_retry_after():
    t = [0.0]
    rl = RateLimit(3, 10, clock=lambda: t[0])
    assert [rl.hit("a") for _ in range(3)] == [None, None, None]
    wait = rl.hit("a")
    assert wait is not None and 0 < wait <= 10


def test_ratelimit_recovers_after_the_window():
    t = [0.0]
    rl = RateLimit(1, 10, clock=lambda: t[0])
    rl.hit("a")
    assert rl.hit("a") is not None
    t[0] = 10.5
    assert rl.hit("a") is None


def test_ratelimit_keys_are_independent():
    rl = RateLimit(1, 10)
    rl.hit("a")
    assert rl.hit("b") is None


def test_ratelimit_memory_is_bounded_against_many_spoofed_clients():
    rl = RateLimit(5, 60, max_keys=100)
    for i in range(5000):
        rl.hit(f"ip{i}")
    assert len(rl) <= 100


# ---- API-level protections ---------------------------------------------
def test_identify_is_rate_limited_per_client():
    c = make_client(limits={"identify": (3, 60), "global": (1000, 60)})
    codes = [c.post("/identify", files={"image": ("a.png", img_bytes(), "image/png")}).status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200] and codes[3:] == [429, 429]


def test_429_has_retry_after_and_json_body():
    c = make_client(limits={"identify": (1, 60), "global": (1000, 60)})
    c.post("/identify", files={"image": ("a.png", img_bytes(), "image/png")})
    r = c.post("/identify", files={"image": ("a.png", img_bytes(), "image/png")})
    assert r.status_code == 429 and int(r.headers["retry-after"]) >= 1 and r.json()["error"] == "rate_limited"


def test_global_limit_covers_cheap_endpoints_too():
    c = make_client(limits={"global": (5, 60)})
    codes = [c.get("/health").status_code for _ in range(8)]
    assert codes.count(429) == 3


def test_spoofed_forwarded_for_is_ignored_unless_proxy_trusted():
    c = make_client(limits={"global": (2, 60)})
    codes = [c.get("/health", headers={"X-Forwarded-For": f"9.9.9.{i}"}).status_code for i in range(4)]
    assert codes == [200, 200, 429, 429]  # rotating the header does not buy a fresh allowance


def test_trusted_proxy_uses_forwarded_client_ip():
    c = make_client(limits={"global": (1, 60)}, trust_proxy=True)
    a = c.get("/health", headers={"X-Forwarded-For": "1.1.1.1"}).status_code
    b = c.get("/health", headers={"X-Forwarded-For": "2.2.2.2"}).status_code
    again = c.get("/health", headers={"X-Forwarded-For": "1.1.1.1"}).status_code
    assert (a, b, again) == (200, 200, 429)


def test_oversized_body_is_rejected_before_it_is_buffered():
    c = make_client()
    big = b"x" * (11 * 1024 * 1024)
    r = c.post("/identify", files={"image": ("a.png", big, "image/png")})
    assert r.status_code == 413


def test_declared_content_length_over_limit_rejected_fast():
    c = make_client()
    r = c.post("/identify", content=b"", headers={"Content-Length": str(500 * 1024 * 1024), "Content-Type": "multipart/form-data; boundary=x"})
    assert r.status_code == 413


def test_busy_identifier_sheds_load_with_503():
    c = make_client(identify_concurrency=0)
    r = c.post("/identify", files={"image": ("a.png", img_bytes(), "image/png")})
    assert r.status_code == 503 and "retry-after" in r.headers


def test_get_endpoints_reject_request_bodies():
    c = make_client()
    r = c.request("GET", "/outlook?lon=30&lat=-18", content=b"x" * 200_000)
    assert r.status_code == 413


def test_security_headers_on_every_response():
    c = make_client()
    for path in ("/health", "/species", "/nope"):
        h = c.get(path).headers
        assert h["x-content-type-options"] == "nosniff"
        assert h["referrer-policy"] == "no-referrer"
        assert "frame-ancestors 'none'" in h["content-security-policy"]
        assert h["cache-control"] == "no-store"


def test_hsts_only_when_request_is_https_via_trusted_proxy():
    c = make_client(trust_proxy=True)
    assert "strict-transport-security" in c.get("/health", headers={"X-Forwarded-Proto": "https"}).headers
    assert "strict-transport-security" not in c.get("/health").headers


def test_docs_and_openapi_are_off_by_default():
    c = make_client()
    assert c.get("/docs").status_code == 404 and c.get("/openapi.json").status_code == 404


def test_cors_does_not_allow_arbitrary_origins_by_default():
    c = make_client()
    r = c.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers
    ok = c.get("/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"


# ---- hostile uploads ---------------------------------------------------
def test_png_decompression_bomb_is_rejected():
    # a valid PNG header claiming 60000 x 60000 pixels, tiny on the wire
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 60000, 60000, 8, 2, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(b"\x00" * 100)) + chunk(b"IEND", b"")
    r = make_client().post("/identify", files={"image": ("a.png", data, "image/png")})
    assert r.status_code in (413, 415)


@pytest.mark.parametrize("payload,name,ctype", [
    (b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>", "a.svg", "image/svg+xml"),
    (b"<?php system($_GET['c']); ?>", "a.php", "image/png"),
    (b"MZ\x90\x00" + b"\x00" * 200, "a.exe", "image/png"),
    (b"GIF89a" + b"\x00" * 50, "a.gif", "image/gif"),
    (b"%PDF-1.4 fake", "a.pdf", "image/png"),
])
def test_non_image_payloads_are_rejected_regardless_of_name_or_declared_type(payload, name, ctype):
    r = make_client().post("/identify", files={"image": (name, payload, ctype)})
    assert r.status_code == 415


def test_polyglot_jpeg_with_appended_script_is_handled_as_pixels_only():
    data = img_bytes("JPEG") + b"<?php system($_GET['c']); ?>" + b"<script>alert(1)</script>"
    r = make_client().post("/identify", files={"image": ("a.jpg", data, "image/jpeg")})
    assert r.status_code == 200 and "script" not in r.text and "php" not in r.text


def test_filename_with_path_traversal_is_never_used():
    r = make_client().post("/identify", files={"image": ("../../etc/passwd.png", img_bytes(), "image/png")})
    assert r.status_code == 200


def test_animated_webp_is_rejected_to_cap_decode_cost():
    frames = [Image.fromarray(np.random.default_rng(i).integers(0, 255, (32, 32, 3), dtype=np.uint8)) for i in range(4)]
    buf = io.BytesIO()
    frames[0].save(buf, format="WEBP", save_all=True, append_images=frames[1:], duration=50)
    r = make_client().post("/identify", files={"image": ("a.webp", buf.getvalue(), "image/webp")})
    assert r.status_code == 415


def test_truncated_image_is_a_clean_415_not_a_500():
    r = make_client().post("/identify", files={"image": ("a.png", img_bytes()[:40], "image/png")})
    assert r.status_code == 415


def test_missing_file_field_is_422_not_500():
    assert make_client().post("/identify", files={"other": ("a.png", img_bytes(), "image/png")}).status_code == 422


# ---- query-parameter fuzzing ------------------------------------------
@pytest.mark.parametrize("qs", [
    "lon=abc&lat=1", "lon=nan&lat=nan", "lon=inf&lat=0", "lon=1e999&lat=0", "lon=&lat=", "lon=30",
    "lon=30&lat=-18&lat=5", "lon=%00&lat=0", "lon=30;DROP TABLE x&lat=-18", "lon=181&lat=0",
])
def test_outlook_never_500s_on_hostile_input(qs):
    r = make_client().get(f"/outlook?{qs}")
    assert r.status_code in (200, 400, 422)


@pytest.mark.parametrize("species", ["../../etc/passwd", "A" * 5000, "%00", "<script>alert(1)</script>", "x' OR '1'='1", ""])
def test_range_rejects_hostile_species_names(species):
    r = make_client().get("/range", params={"species": species})
    assert r.status_code in (404, 422) and "script" not in r.text.replace("&lt;", "")


def test_range_results_are_cached_so_repeats_cost_nothing():
    calls = {"n": 0}

    def counting(points, period="current"):
        calls["n"] += 1
        return sampler(points, period)
    c = TestClient(api.create_app(models={"Adansonia digitata": Fake()}, sampler=counting, reliability={}))
    c.get("/range", params={"species": "Adansonia digitata", "step": 1})
    first = calls["n"]
    c.get("/range", params={"species": "Adansonia digitata", "step": 1})
    assert calls["n"] == first


def test_chunked_stream_without_length_is_cut_off_with_413_not_a_vague_400():
    def chunks():
        for _ in range(200):  # 200 x 64 KB = 12.5 MB, no Content-Length
            yield b"A" * 65536
    r = make_client().post("/identify", content=chunks(), headers={"Content-Type": "multipart/form-data; boundary=a"})
    assert r.status_code == 413


def test_small_rejected_upload_gets_a_normal_readable_error_without_hanging_up():
    r = make_client().post("/identify", files={"image": ("a.txt", b"not an image", "text/plain")})
    assert r.status_code == 415 and "connection" not in r.headers


def test_unbounded_garbage_stream_gets_a_hang_up():
    def chunks():
        for _ in range(8):
            yield b"A" * 65536
    r = make_client().post("/identify", content=chunks(), headers={"Content-Type": "multipart/form-data; boundary=a"})
    assert r.status_code == 400 and r.headers["connection"] == "close"


def test_honest_oversize_upload_gets_413_it_can_read_but_an_absurd_one_gets_a_hang_up():
    c = make_client()
    honest = c.post("/identify", content=b"", headers={"Content-Length": str(12 * 1024 * 1024), "Content-Type": "multipart/form-data; boundary=x"})
    absurd = c.post("/identify", content=b"", headers={"Content-Length": str(500 * 1024 * 1024), "Content-Type": "multipart/form-data; boundary=x"})
    assert honest.status_code == 413 and "connection" not in honest.headers
    assert absurd.status_code == 413 and absurd.headers["connection"] == "close"


def test_successful_and_bodyless_responses_keep_the_connection_alive():
    c = make_client()
    assert "connection" not in c.get("/health").headers
    assert "connection" not in c.post("/identify", files={"image": ("a.png", img_bytes(), "image/png")}).headers
