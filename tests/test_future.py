import numpy as np
import pytest

from miti import future


class Fake:
    """predict_proba returns p = env[:, 0] as the presence probability."""
    def predict_proba(self, env):
        p = np.clip(env[:, 0], 0, 1)
        return np.c_[1 - p, p]


def sampler_for(now, later):
    def sampler(points, period="current"):
        return np.full((len(points), 7), now if period == "current" else later, dtype=float)
    return sampler


def verdict(now, later):
    out = future.compare(31.0, -17.0, {"X": Fake()}, sampler=sampler_for(now, later))
    return out[0]


def test_verdict_declining():
    assert verdict(0.8, 0.4).verdict == "declining"


def test_verdict_safe_when_stable_and_suitable():
    assert verdict(0.8, 0.75).verdict == "safe"


def test_verdict_emerging():
    assert verdict(0.3, 0.6).verdict == "emerging"


def test_verdict_unsuitable():
    assert verdict(0.1, 0.2).verdict == "unsuitable"


def test_outside_bbox_raises_outside_coverage():
    with pytest.raises(future.OutsideCoverage):
        future.compare(0.0, -20.0, {"X": Fake()}, sampler=sampler_for(0.5, 0.5))


def test_no_climate_data_raises_outside_coverage():
    def nan_sampler(points, period="current"):
        return np.full((len(points), 7), np.nan)
    with pytest.raises(future.OutsideCoverage):
        future.compare(31.0, -17.0, {"X": Fake()}, sampler=nan_sampler)


def test_results_sorted_by_current_suitability():
    models = {"A": Fake(), "B": Fake()}

    def sampler(points, period="current"):
        return np.full((1, 7), 0.9)
    out = future.compare(31.0, -17.0, models, sampler=sampler)
    assert [o.now for o in out] == sorted([o.now for o in out], reverse=True)


def test_verdict_declining_when_it_falls_below_suitable_even_by_a_small_drop():
    assert verdict(0.55, 0.42).verdict == "declining"


def test_verdict_emerging_when_it_rises_above_suitable_even_by_a_small_rise():
    assert verdict(0.45, 0.58).verdict == "emerging"


def test_safe_requires_both_periods_suitable():
    assert verdict(0.6, 0.55).verdict == "safe"
