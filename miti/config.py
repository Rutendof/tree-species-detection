"""Static configuration: species list, coverage area, paths. No credentials needed."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MODELS_DIR = ROOT / "models"

# (min_lon, min_lat, max_lon, max_lat) - Southern Africa
BBOX = (11.0, -36.0, 41.0, -5.0)


@dataclass(frozen=True)
class Species:
    name: str      # scientific name
    common: str
    key: int | None = None  # GBIF taxon key, resolved by scripts/fetch_occurrences.py


SPECIES: list[Species] = [
    Species("Colophospermum mopane", "Mopane"),
    Species("Adansonia digitata", "Baobab"),
    Species("Brachystegia spiciformis", "Msasa"),
    Species("Julbernardia globiflora", "Mnondo"),
    Species("Pterocarpus angolensis", "Mukwa (wild teak)"),
    Species("Sclerocarya birrea", "Marula"),
    Species("Senegalia nigrescens", "Knobthorn"),
    Species("Vachellia tortilis", "Umbrella thorn"),
    Species("Vachellia karroo", "Sweet thorn"),
    Species("Vachellia gerrardii", "Red thorn"),
    Species("Faidherbia albida", "Apple-ring acacia"),
    Species("Jacaranda mimosifolia", "Jacaranda"),
    Species("Kigelia africana", "Sausage tree"),
    Species("Terminalia sericea", "Silver cluster-leaf"),
    Species("Combretum apiculatum", "Red bushwillow"),
    Species("Combretum imberbe", "Leadwood"),
    Species("Combretum erythrophyllum", "River bushwillow"),
    Species("Burkea africana", "Wild seringa"),
    Species("Ficus sycomorus", "Sycamore fig"),
    Species("Diospyros mespiliformis", "Jackalberry"),
]


def in_bbox(lon: float, lat: float) -> bool:
    min_lon, min_lat, max_lon, max_lat = BBOX
    return min_lon <= lon <= max_lon and min_lat <= lat <= max_lat
