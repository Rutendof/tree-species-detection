import pytest
import numpy as np

from miti import suitability


def synth(n=600, seed=0):
    """Presence only where bio12 (col 4) is high; location is independent of climate."""
    rng = np.random.default_rng(seed)
    lon = rng.uniform(15, 35, n)
    lat = rng.uniform(-30, -10, n)
    env = rng.normal(size=(n, 7))
    return lon, lat, env


def make_sets(seed=0):
    lon, lat, env = synth(seed=seed)
    pres = env[:, 4] > 0.5
    return (np.c_[lon, lat][pres], env[pres]), (np.c_[lon, lat][~pres], env[~pres])


def test_model_scores_wet_cells_higher():
    (_pxy, penv), (_bxy, benv) = make_sets()
    model = suitability.train_species(penv, benv)
    wet, dry = np.zeros((1, 7)), np.zeros((1, 7))
    wet[0, 4], dry[0, 4] = 2.0, -2.0
    assert suitability.predict(model, wet)[0] > suitability.predict(model, dry)[0]


def test_predictions_between_0_and_1():
    (_pxy, penv), (_bxy, benv) = make_sets()
    model = suitability.train_species(penv, benv)
    p = suitability.predict(model, np.random.default_rng(1).normal(size=(50, 7)) * 5)
    assert ((p >= 0) & (p <= 1)).all()


def test_spatial_cv_blocks_are_disjoint_in_space():
    lon, lat, _ = synth()
    ids = suitability.spatial_blocks(np.c_[lon, lat], blocks=5)
    assert set(ids) == set(range(5))
    for b in range(5):  # every block occupies a contiguous longitude band
        in_b, out_b = lon[ids == b], lon[ids != b]
        assert not ((out_b > in_b.min()) & (out_b < in_b.max())).any()


def test_spatial_cv_reports_auc_and_tss():
    (pxy, penv), (bxy, benv) = make_sets()
    res = suitability.spatial_block_cv(pxy, penv, bxy, benv, blocks=5)
    assert 0.5 < res["auc"] <= 1.0 and -1.0 <= res["tss"] <= 1.0


def test_species_with_few_records_is_skipped():
    assert suitability.enough_records(np.arange(10)) is False
    assert suitability.enough_records(np.arange(60)) is True


def test_spatial_cv_with_no_usable_fold_raises_clear_error():
    xy = np.c_[np.linspace(15, 35, 40), np.full(40, -20.0)]
    env = np.zeros((40, 7))
    with pytest.raises(ValueError, match="fold"):
        suitability.spatial_block_cv(xy, env, xy[:0], env[:0], blocks=5)  # no background at all
