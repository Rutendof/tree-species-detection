
from miti import gbif


def _rec(i, lon, lat, **kw):
    r = {"key": i, "decimalLongitude": lon, "decimalLatitude": lat, "year": 2020,
         "recordedBy": "obs", "coordinateUncertaintyInMeters": 100.0, "species": "Adansonia digitata"}
    r.update(kw)
    return r


def test_clean_drops_outside_bbox():
    df = gbif.to_frame([_rec(1, 31.0, -17.0), _rec(2, 0.0, -17.0)])
    out = gbif.clean_occurrences(df)
    assert list(out.gbif_id) == [1]


def test_clean_drops_duplicate_coordinates():
    df = gbif.to_frame([_rec(1, 31.0, -17.0), _rec(2, 31.0, -17.0), _rec(3, 32.0, -18.0)])
    assert len(gbif.clean_occurrences(df)) == 2


def test_clean_drops_uncertain_and_old():
    df = gbif.to_frame([_rec(1, 31.0, -17.0, coordinateUncertaintyInMeters=20000.0),
                        _rec(2, 32.0, -17.0, year=1950), _rec(3, 33.0, -17.0)])
    assert list(gbif.clean_occurrences(df).gbif_id) == [3]


def test_fetch_pages_until_end_of_records():
    pages = [{"results": [_rec(1, 31, -17), _rec(2, 32, -17)], "endOfRecords": False},
             {"results": [_rec(3, 33, -17)], "endOfRecords": True}]
    calls = []

    def get(url, params):
        calls.append(params["offset"])
        return pages[len(calls) - 1]

    df = gbif.fetch_occurrences(1, limit=100, get_json=get, page_size=2)
    assert len(df) == 3 and calls == [0, 2]


def test_retry_on_503_then_success(monkeypatch):
    monkeypatch.setattr(gbif.time, "sleep", lambda s: None)
    seq = iter([503, 200])

    class R:
        def __init__(self, c): self.status_code = c
        def raise_for_status(self): pass
        def json(self): return {"ok": 1}

    monkeypatch.setattr(gbif.requests, "get", lambda *a, **k: R(next(seq)))
    assert gbif._get_json("http://x", {}) == {"ok": 1}
