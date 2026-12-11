import io
import os

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from miti import api, identify


class Fake:
    def predict_proba(self, env):
        p = np.clip(env[:, 0], 0, 1)
        return np.c_[1 - p, p]


def sampler(points, period="current"):
    return np.full((len(points), 7), 0.8 if period == "current" else 0.3)


def png(size=64, noise=True, fmt="PNG"):
    rng = np.random.default_rng(0)
    arr = rng.integers(0, 255, (size, size, 3), dtype=np.uint8) if noise else np.full((size, size, 3), 128, np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture
def client():
    labels = ["Adansonia digitata", "Colophospermum mopane"]
    ident = identify.Identifier(lambda im: np.array([0.2, 0.1]), labels, 1.0, 0.6)
    return TestClient(api.create_app(identifier=ident, models={"Adansonia digitata": Fake()}, sampler=sampler, reliability={}))


def test_health_ok(client):
    assert client.get("/health").json()["status"] == "ok"


def test_identify_noise_returns_abstain(client):
    r = client.post("/identify", files={"image": ("a.png", png(), "image/png")})
    body = r.json()
    assert r.status_code == 200 and body["abstain"] is True and len(body["top"]) == 2


def test_identify_rejects_oversize(client):
    big = b"\x89PNG" + b"0" * (10 * 1024 * 1024 + 1)
    assert client.post("/identify", files={"image": ("a.png", big, "image/png")}).status_code == 413


def test_identify_rejects_non_image(client):
    r = client.post("/identify", files={"image": ("a.txt", b"hello world", "text/plain")})
    assert r.status_code == 415


def test_identify_rejects_gif(client):
    assert client.post("/identify", files={"image": ("a.gif", png(fmt="GIF"), "image/gif")}).status_code == 415


def test_outlook_returns_verdicts(client):
    r = client.get("/outlook", params={"lon": 31.0, "lat": -17.8})
    row = r.json()["species"][0]
    assert r.status_code == 200 and row["verdict"] == "declining" and row["name"] == "Adansonia digitata"
    assert "projection" in r.json()["note"]


def test_outlook_outside_coverage_is_400(client):
    r = client.get("/outlook", params={"lon": 0.0, "lat": -20.0})
    assert r.status_code == 400 and r.json()["error"] == "outside_coverage"


def test_invalid_coordinates_are_422(client):
    assert client.get("/outlook", params={"lon": 999, "lat": 0}).status_code == 422


def test_suitability_now_and_2050(client):
    now = client.get("/suitability", params={"lon": 31.0, "lat": -17.8, "period": "now"}).json()
    later = client.get("/suitability", params={"lon": 31.0, "lat": -17.8, "period": "2050"}).json()
    assert now["species"][0]["score"] > later["species"][0]["score"]


def test_no_uploaded_file_written_to_disk(client, tmp_path):
    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        client.post("/identify", files={"image": ("a.png", png(), "image/png")})
        assert list(tmp_path.iterdir()) == []
    finally:
        os.chdir(cwd)


def test_outlook_includes_reliability_from_cv_auc():
    app = api.create_app(models={"Adansonia digitata": Fake(), "Vachellia karroo": Fake(), "Faidherbia albida": Fake()},
                         sampler=sampler, reliability={"Adansonia digitata": 0.75, "Vachellia karroo": 0.95,
                                                       "Faidherbia albida": 0.62})
    rows = {r["name"]: r["reliability"] for r in TestClient(app).get(
        "/outlook", params={"lon": 31.0, "lat": -17.8}).json()["species"]}
    assert rows == {"Adansonia digitata": "moderate", "Vachellia karroo": "good", "Faidherbia albida": "low"}


def test_reliability_unknown_without_metrics(client):
    row = client.get("/outlook", params={"lon": 31.0, "lat": -17.8}).json()["species"][0]
    assert row["reliability"] == "unknown"


def test_identify_rejects_huge_dimensions_even_when_small_on_disk(client):
    big = png(size=8000, noise=False)  # 64 megapixels of flat grey compresses to a tiny file
    assert len(big) < 10 * 1024 * 1024
    r = client.post("/identify", files={"image": ("big.png", big, "image/png")})
    assert r.status_code == 413


def test_range_returns_land_cells_with_both_periods(client):
    r = client.get("/range", params={"species": "Adansonia digitata", "step": 5})
    body = r.json()
    assert r.status_code == 200 and body["species"] == "Adansonia digitata"
    lon, lat, now, later = body["cells"][0]
    assert 11 <= lon <= 41 and -36 <= lat <= -5
    assert now > later  # fake sampler: 0.8 now, 0.3 in 2050


def test_range_skips_cells_without_climate_data():
    def holey(points, period="current"):
        env = np.full((len(points), 7), 0.8)
        env[points[:, 0] < 20] = np.nan  # pretend the west is ocean
        return env
    c = TestClient(api.create_app(models={"Adansonia digitata": Fake()}, sampler=holey, reliability={}))
    cells = c.get("/range", params={"species": "Adansonia digitata", "step": 5}).json()["cells"]
    assert cells and all(cell[0] >= 20 for cell in cells)


def test_range_unknown_species_is_404(client):
    assert client.get("/range", params={"species": "Nope nope"}).status_code == 404


def test_range_rejects_tiny_step(client):
    assert client.get("/range", params={"species": "Adansonia digitata", "step": 0.01}).status_code == 422
