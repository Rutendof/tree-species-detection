"""Openly licensed tree photos (iNaturalist research-grade via GBIF) and leakage-free splits."""
from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

from . import gbif

INATURALIST = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"  # GBIF dataset key
CELL_DEG = 0.1


def is_open_license(lic: str | None) -> bool:
    return bool(lic) and ("creativecommons.org" in lic)


def to_frame(records: list[dict]) -> pd.DataFrame:
    rows = []
    for r in records:
        media = next((m for m in r.get("media", []) if m.get("type") == "StillImage"
                      and m.get("identifier")), None)
        if media is None or not is_open_license(media.get("license")):
            continue
        rows.append({"photo_id": r["key"], "species": r.get("species"), "url": media["identifier"],
                     "license": media["license"], "creator": media.get("creator"),
                     "observer": r.get("recordedBy") or f"anon-{r['key']}",
                     "lon": r.get("decimalLongitude"), "lat": r.get("decimalLatitude")})
    return pd.DataFrame(rows, columns=["photo_id", "species", "url", "license", "creator",
                                       "observer", "lon", "lat"])


def fetch_photo_records(key: int, per_species: int = 400, get_json: Callable = gbif._get_json,
                        page_size: int = 300) -> pd.DataFrame:
    rows: list[dict] = []
    offset = 0
    while len(rows) < per_species * 2:  # over-fetch: many records lack an open licence
        page = get_json(f"{gbif.API}/occurrence/search",
                        {"taxonKey": key, "datasetKey": INATURALIST, "mediaType": "StillImage",
                         "hasCoordinate": "true", "limit": page_size, "offset": offset})
        rows.extend(page["results"])
        if page.get("endOfRecords") or not page["results"]:
            break
        offset += page_size
    return to_frame(rows).head(per_species).reset_index(drop=True)


def cell_ids(df: pd.DataFrame) -> np.ndarray:
    return (np.floor(df.lat.to_numpy() / CELL_DEG).astype(np.int64) * 1_000_000
            + np.floor(df.lon.to_numpy() / CELL_DEG).astype(np.int64))


def split(df: pd.DataFrame, fractions=(0.7, 0.15, 0.15), seed: int = 0):
    """Train/val/test with no observer and no 0.1-degree cell shared between parts.
    Observers are assigned whole; then train rows whose cell also appears in val or test (and val
    rows whose cell appears in test) are dropped, so evaluation never sees a place it trained on."""
    df = df.reset_index(drop=True)
    cells = cell_ids(df)
    counts = df.observer.value_counts()
    observers = list(counts.index)
    rng = np.random.default_rng(seed)
    rng.shuffle(observers)
    targets, got = np.array(fractions) * len(df), np.zeros(3)
    assign = {}
    for o in observers:  # greedy: give each observer to the part furthest below its target
        part = int(np.argmax(targets - got))
        assign[o] = part
        got[part] += counts[o]
    parts = df.observer.map(assign).to_numpy()
    val_cells, test_cells = set(cells[parts == 1]), set(cells[parts == 2])
    drop = ((parts == 0) & np.isin(cells, list(val_cells | test_cells))) | (
        (parts == 1) & np.isin(cells, list(test_cells)))
    return tuple(df[(parts == k) & ~drop].reset_index(drop=True) for k in range(3))
