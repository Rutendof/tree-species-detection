import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from miti import climate


@pytest.fixture
def raster(tmp_path):
    """3x3 grid, origin (30E, 16S), 1-degree cells; band b value = row*10 + col + b."""
    path = tmp_path / "r.tif"
    data = np.zeros((len(climate.BIOCLIM), 3, 3), dtype="float32")
    for b in range(len(climate.BIOCLIM)):
        for r in range(3):
            for c in range(3):
                data[b, r, c] = r * 10 + c + b
    data[:, 2, 2] = -9999
    with rasterio.open(path, "w", driver="GTiff", height=3, width=3, count=len(climate.BIOCLIM),
                       dtype="float32", crs="EPSG:4326", transform=from_origin(30, -16, 1, 1),
                       nodata=-9999) as dst:
        dst.write(data)
    return path


def test_sample_returns_expected_value_at_point(raster):
    out = climate.sample(np.array([[31.5, -17.5]]), raster_path=raster)  # row 1, col 1
    assert out.shape == (1, len(climate.BIOCLIM))
    assert out[0, 0] == 11 and out[0, 2] == 13


def test_sample_nan_outside_raster(raster):
    out = climate.sample(np.array([[50.0, -17.5], [31.5, -40.0]]), raster_path=raster)
    assert np.isnan(out).all()


def test_sample_nan_on_nodata(raster):
    out = climate.sample(np.array([[32.5, -18.5]]), raster_path=raster)
    assert np.isnan(out).all()


def test_grid_cells_equal_for_points_in_same_cell():
    ids = climate.grid_cells(np.array([[31.001, -17.001], [31.05, -17.05], [35.0, -20.0]]))
    assert ids[0] == ids[1] and ids[0] != ids[2]
