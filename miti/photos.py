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
    Rows linked by a shared observer or cell are kept together (connected components)."""
    df = df.reset_index(drop=True)
    parent: dict = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    cells = cell_ids(df)
    for i in range(len(df)):
        a, b = find(("o", df.observer[i])), find(("c", int(cells[i])))
        parent[a] = b
    root_ids: dict = {}
    comp = np.array([root_ids.setdefault(find(("o", o)), len(root_ids)) for o in df.observer])
    uniq = np.unique(comp)
    rng = np.random.default_rng(seed)
    rng.shuffle(uniq)
    sizes = {c: int((comp == c).sum()) for c in uniq}
    targets = np.array(fractions) * len(df)
    got = np.zeros(3)
    assign = {}
    for c in uniq:  # greedy: give each group to the part furthest below its target
        part = int(np.argmax(targets - got))
        assign[c] = part
        got[part] += sizes[c]
    parts = np.array([assign[c] for c in comp])
    return tuple(df[parts == k].reset_index(drop=True) for k in range(3))
