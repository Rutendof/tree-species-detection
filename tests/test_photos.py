import pandas as pd

from miti import photos


def rec(i, lic, observer="o1", lon=31.0, lat=-17.0, url=None):
    return {"key": i, "species": "Adansonia digitata", "decimalLongitude": lon,
            "decimalLatitude": lat, "recordedBy": observer,
            "media": [{"type": "StillImage", "identifier": url or f"http://img/{i}.jpg",
                       "license": lic, "creator": "A. Person"}]}


CC = "http://creativecommons.org/licenses/by/4.0/"


def test_only_cc_licenses_kept():
    df = photos.to_frame([rec(1, CC), rec(2, "All rights reserved"), rec(3, None),
                          rec(4, "http://creativecommons.org/publicdomain/zero/1.0/")])
    assert sorted(df.photo_id) == [1, 4]


def test_records_without_image_are_dropped():
    r = rec(1, CC)
    r["media"] = []
    assert photos.to_frame([r]).empty


def _frame(n=300):
    rows = []
    for i in range(n):
        rows.append({"photo_id": i, "species": "S", "url": f"u{i}", "license": CC, "creator": "c",
                     "observer": f"obs{i % 40}", "lon": 20 + (i % 25) * 0.4, "lat": -20 + (i % 7) * 0.4})
    return pd.DataFrame(rows)


def test_split_has_no_observer_overlap():
    tr, va, te = photos.split(_frame())
    assert not (set(tr.observer) & set(va.observer) | set(tr.observer) & set(te.observer)
                | set(va.observer) & set(te.observer))


def test_split_has_no_cell_overlap():
    tr, va, te = photos.split(_frame())
    cells = [set(photos.cell_ids(x)) for x in (tr, va, te)]
    assert not (cells[0] & cells[1] or cells[0] & cells[2] or cells[1] & cells[2])


def test_split_keeps_most_rows_and_all_three_parts_nonempty():
    df = _frame()
    tr, va, te = photos.split(df)
    assert len(tr) + len(va) + len(te) >= 0.5 * len(df) and min(len(tr), len(va), len(te)) > 0


def test_split_gives_reasonable_proportions_when_observers_share_cells():
    rows = [{"photo_id": i, "species": "S", "url": "u", "license": CC, "creator": "c",
             "observer": f"obs{i % 60}", "lon": 20 + (i * 7 % 300) * 0.1, "lat": -20 + (i * 3 % 100) * 0.1}
            for i in range(1500)]
    tr, va, te = photos.split(pd.DataFrame(rows))
    assert len(va) > 100 and len(te) > 100


def test_split_is_deterministic():
    a = photos.split(_frame())[0].photo_id.tolist()
    b = photos.split(_frame())[0].photo_id.tolist()
    assert a == b
