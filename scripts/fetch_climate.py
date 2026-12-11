"""Download WorldClim 2.1 bioclim (5 arc-min) for now and 2041-2060 (CMIP6 ACCESS-CM2 SSP2-4.5),
clip to Southern Africa and keep the 7 variables in miti.climate.BIOCLIM.
Usage: python scripts/fetch_climate.py"""
import zipfile

import numpy as np
import rasterio
import requests
from rasterio.windows import from_bounds

from miti.climate import BAND_NUMBERS, default_path
from miti.config import BBOX, DATA_DIR

CURRENT = "https://geodata.ucdavis.edu/climate/worldclim/2_1/base/wc2.1_5m_bio.zip"
FUTURE = ("https://geodata.ucdavis.edu/cmip6/5m/ACCESS-CM2/ssp245/"
          "wc2.1_5m_bioc_ACCESS-CM2_ssp245_2041-2060.tif")


def download(url, dest):
    if dest.exists():
        return
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            f.writelines(r.iter_content(1 << 20))


def clip_bands(sources, out_path):
    """sources: list of (path, band_index) in BIOCLIM order -> one clipped multiband tif."""
    arrays, profile = [], None
    for path, band in sources:
        with rasterio.open(path) as src:
            win = from_bounds(*BBOX, transform=src.transform)
            arr = src.read(band, window=win).astype("float32")
            if src.nodata is not None:
                arr[arr == src.nodata] = np.nan
            arrays.append(arr)
            if profile is None:
                profile = src.profile.copy()
                profile.update(transform=src.window_transform(win), height=arr.shape[0],
                               width=arr.shape[1])
    profile.update(count=len(arrays), dtype="float32", nodata=np.nan, compress="deflate")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(np.stack(arrays))


def main():
    raw = DATA_DIR / "climate" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    zip_path, fut_path = raw / "current.zip", raw / "future.tif"
    download(CURRENT, zip_path)
    download(FUTURE, fut_path)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(raw / "current")
    clip_bands([(raw / "current" / f"wc2.1_5m_bio_{n}.tif", 1) for n in BAND_NUMBERS],
               default_path("current"))
    clip_bands([(fut_path, n) for n in BAND_NUMBERS], default_path("2050"))
    print("climate layers ready")


if __name__ == "__main__":
    main()
