"""GBIF occurrence client: resolve taxa, page through records, clean them."""
from __future__ import annotations

import time
from collections.abc import Callable

import pandas as pd
import requests

from .config import BBOX

API = "https://api.gbif.org/v1"
MAX_UNCERTAINTY_M = 5000.0
MIN_YEAR = 1970


def _get_json(url: str, params: dict) -> dict:
    """GET with exponential backoff on network errors, 429 and 5xx."""
    last: Exception | None = None
    for attempt in range(4):
        try:
            resp = requests.get(url, params=params, timeout=60)
            if resp.status_code == 429 or resp.status_code >= 500:
                raise requests.HTTPError(f"HTTP {resp.status_code}")
            resp.raise_for_status()
            return resp.json()
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as exc:
            last = exc
            if attempt < 3:
                time.sleep(2**attempt)
    raise RuntimeError(f"giving up on {url}: {last}")


def match_taxon_key(name: str, get_json: Callable = _get_json) -> int:
    data = get_json(f"{API}/species/match", {"name": name, "rank": "SPECIES", "strict": "true"})
    if "usageKey" not in data:
        raise LookupError(f"no GBIF match for {name!r}")
    return int(data["usageKey"])


def to_frame(records: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "species": [r.get("species") for r in records],
            "lon": [r.get("decimalLongitude") for r in records],
            "lat": [r.get("decimalLatitude") for r in records],
            "year": [r.get("year") for r in records],
            "observer": [r.get("recordedBy") for r in records],
            "uncertainty_m": [r.get("coordinateUncertaintyInMeters") for r in records],
            "gbif_id": [r.get("key") for r in records],
        }
    )


def fetch_occurrences(key: int, limit: int = 3000, get_json: Callable = _get_json,
                      page_size: int = 300) -> pd.DataFrame:
    """Georeferenced human observations and preserved specimens inside BBOX."""
    min_lon, min_lat, max_lon, max_lat = BBOX
    rows: list[dict] = []
    offset = 0
    while len(rows) < limit:
        page = get_json(
            f"{API}/occurrence/search",
            {"taxonKey": key, "hasCoordinate": "true", "hasGeospatialIssue": "false",
             "decimalLongitude": f"{min_lon},{max_lon}", "decimalLatitude": f"{min_lat},{max_lat}",
             "limit": page_size, "offset": offset},
        )
        rows.extend(page["results"])
        if page.get("endOfRecords") or not page["results"]:
            break
        offset += page_size
    return to_frame(rows[:limit])


def clean_occurrences(df: pd.DataFrame) -> pd.DataFrame:
    min_lon, min_lat, max_lon, max_lat = BBOX
    out = df.dropna(subset=["lon", "lat"])
    out = out[out.lon.between(min_lon, max_lon) & out.lat.between(min_lat, max_lat)]
    out = out[out.uncertainty_m.isna() | (out.uncertainty_m <= MAX_UNCERTAINTY_M)]
    out = out[out.year.isna() | (out.year >= MIN_YEAR)]
    out = out.drop_duplicates(subset=["species", "lon", "lat"])
    return out.reset_index(drop=True)
