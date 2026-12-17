"""Write a rasterio-free copy (.npz) of each climate GeoTIFF, for hosts that cannot install rasterio.

    python scripts/export_climate_npz.py [raster.tif ...]     (default: data/climate/current.tif, future2050.tif)

The copy sits next to the tif with the same name. miti.climate reads it when rasterio is not installed.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import rasterio

ROOT = Path(__file__).resolve().parent.parent


def convert(tif: Path) -> Path:
    tif = Path(tif)
    with rasterio.open(tif) as src:
        arr = src.read().astype("float32")
        t = src.transform
        nodata = np.nan if src.nodata is None else src.nodata
        out = tif.with_suffix(".npz")
        np.savez_compressed(out, arr=arr, transform=np.array(t[:6], dtype="float64"), nodata=np.float64(nodata))
    return out


def main(argv: list[str]) -> int:
    paths = [Path(a) for a in argv] or [ROOT / "data/climate/current.tif", ROOT / "data/climate/future2050.tif"]
    for p in paths:
        print(convert(p))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
