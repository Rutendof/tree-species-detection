"""WorldClim bioclimatic layers: clipped 7-band rasters, point sampling, grid cell ids."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

import numpy as np

try:
    import rasterio
except ImportError:  # the Vercel build leaves it out (about 60 MB); see scripts/export_climate_npz.py
    rasterio = None

from .config import BBOX, DATA_DIR

# temperature mean/seasonality/max-warm/min-cold, rainfall total/driest-month/seasonality
BIOCLIM = ["bio1", "bio4", "bio5", "bio6", "bio12", "bio14", "bio15"]
BAND_NUMBERS = [1, 4, 5, 6, 12, 14, 15]
CELL_DEG = 5 / 60  # 5 arc-minutes, about 9 km

Period = Literal["current", "2050"]


def default_path(period: Period) -> Path:
    return DATA_DIR / "climate" / ("current.tif" if period == "current" else "future2050.tif")


@lru_cache(maxsize=4)
def _load(path: str):
    if rasterio is None:
        from affine import Affine

        with np.load(Path(path).with_suffix(".npz")) as z:
            arr, coeffs, nodata = z["arr"].astype("float64"), z["transform"], float(z["nodata"])
        transform = Affine(*[float(c) for c in coeffs])
    else:
        with rasterio.open(path) as src:
            arr = src.read().astype("float64")
            nodata, transform = src.nodata, src.transform
    if nodata is not None and not np.isnan(nodata):
        arr[arr == nodata] = np.nan
    arr[arr < -1e30] = np.nan
    return arr, transform


def sample(points: np.ndarray, period: Period = "current", raster_path: Path | None = None) -> np.ndarray:
    """points is n x 2 (lon, lat). Returns n x len(BIOCLIM); NaN outside the raster or on nodata."""
    arr, transform = _load(str(raster_path or default_path(period)))
    points = np.asarray(points, dtype="float64")
    out = np.full((len(points), arr.shape[0]), np.nan)
    inv = ~transform
    cols, rows = inv * (points[:, 0], points[:, 1])
    cols, rows = np.floor(cols).astype(int), np.floor(rows).astype(int)
    ok = (rows >= 0) & (rows < arr.shape[1]) & (cols >= 0) & (cols < arr.shape[2])
    out[ok] = arr[:, rows[ok], cols[ok]].T
    return out


def grid_cells(points: np.ndarray) -> np.ndarray:
    """Stable integer id of the 5-arc-minute cell containing each (lon, lat)."""
    points = np.asarray(points, dtype="float64")
    min_lon, _, _, max_lat = BBOX
    cols = np.floor((points[:, 0] - min_lon) / CELL_DEG).astype(np.int64)
    rows = np.floor((max_lat - points[:, 1]) / CELL_DEG).astype(np.int64)
    return rows * 100000 + cols
