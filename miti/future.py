"""Now vs 2050 outlook per species at a map point."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import numpy as np

from . import climate, suitability
from .config import in_bbox

SUITABLE = 0.5
CHANGE = 0.15

Verdict = Literal["safe", "declining", "emerging", "unsuitable"]


class OutsideCoverage(ValueError):
    """The point is outside the study area or has no climate data (ocean, large lake)."""


@dataclass(frozen=True)
class SpeciesOutlook:
    name: str
    now: float
    in_2050: float
    verdict: Verdict


def _verdict(now: float, later: float) -> Verdict:
    """'safe' means suitable in both periods; crossing the suitability line counts as a change."""
    if now >= SUITABLE and (later < SUITABLE or now - later >= CHANGE):
        return "declining"
    if later >= SUITABLE and (now < SUITABLE or later - now >= CHANGE):
        return "emerging"
    if now >= SUITABLE and later >= SUITABLE:
        return "safe"
    return "unsuitable"


def compare(lon: float, lat: float, models: dict,
            sampler: Callable = climate.sample) -> list[SpeciesOutlook]:
    if not in_bbox(lon, lat):
        raise OutsideCoverage("outside the Southern Africa study area")
    pt = np.array([[lon, lat]])
    env_now, env_2050 = sampler(pt, "current"), sampler(pt, "2050")
    if np.isnan(env_now).any() or np.isnan(env_2050).any():
        raise OutsideCoverage("no climate data at this point")
    now = dict(suitability.rank_species(env_now, models))
    later = dict(suitability.rank_species(env_2050, models))
    out = [SpeciesOutlook(n, round(now[n], 3), round(later[n], 3), _verdict(now[n], later[n]))
           for n in models]
    return sorted(out, key=lambda o: o.now, reverse=True)
