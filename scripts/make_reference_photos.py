"""Pick a few clear reference photos per species for the web app and write web/src/data/trees.json.

Uses training photos only, skips licences that forbid derivatives (we resize), prefers sharp
images from different observers, and keeps the creator and licence for on-screen credit.
"""
from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd
from PIL import Image, ImageFilter

from miti.config import ROOT, SPECIES

OUT = ROOT / "web" / "public" / "trees"
DATA = ROOT / "web" / "src" / "data" / "trees.json"
PER_SPECIES, EDGE = 4, 720

TIPS = {
    "Colophospermum mopane": "Look for paired leaflets joined at the base like a butterfly, on a tree of hot, low-lying country.",
    "Adansonia digitata": "An enormous swollen trunk, bare branches for much of the year, and large hand-shaped leaves.",
    "Brachystegia spiciformis": "A flat-topped miombo tree whose new leaves flush coppery red in spring.",
    "Julbernardia globiflora": "A miombo woodland tree with feathery compound leaves, often growing alongside msasa.",
    "Pterocarpus angolensis": "Round, flat, winged pods with a bristly centre, and compound leaves on a spreading tree.",
    "Sclerocarya birrea": "Mottled grey bark that flakes in patches, and plum-sized yellow fruit.",
    "Senegalia nigrescens": "Corky knobs studded with thorns on the trunk and branches.",
    "Vachellia tortilis": "A flat-topped umbrella crown, paired thorns, and pods coiled into tight spirals.",
    "Vachellia karroo": "Yellow powder-puff flowers and long, straight, white paired thorns.",
    "Vachellia gerrardii": "Grey-green feathery foliage, paired thorns, and a rounded, spreading crown.",
    "Faidherbia albida": "A tree that is leafless in the wet season and leafy in the dry, with orange, curled pods.",
    "Jacaranda mimosifolia": "Fern-like leaves and masses of blue-purple trumpet flowers in spring.",
    "Kigelia africana": "Long, heavy, sausage-shaped fruit hanging from cords, and large dark red flowers.",
    "Terminalia sericea": "Silvery, silky leaves clustered at the branch tips, and pink-tinged winged fruit.",
    "Combretum apiculatum": "Leaves with a small drawn-out tip, and four-winged fruit that turns reddish.",
    "Combretum imberbe": "Very hard, pale grey bark in a blocky pattern, on a large, slow-growing tree.",
    "Combretum erythrophyllum": "Grows beside rivers, with peeling, patchy bark and four-winged fruit.",
    "Burkea africana": "Large feathery compound leaves, and a flat-topped crown on sandy soils.",
    "Ficus sycomorus": "Clusters of fruit growing straight from the trunk and branches, on a river-loving fig.",
    "Diospyros mespiliformis": "Dark, glossy leaves, rough dark bark, and small yellowish fruit eaten by wildlife.",
}
LICENCES = {"by": "CC BY", "by-nc": "CC BY-NC", "by-sa": "CC BY-SA", "by-nc-sa": "CC BY-NC-SA", "zero": "CC0"}


def licence(url: str) -> str | None:
    m = re.search(r"licenses/([a-z-]+)/", url) or re.search(r"(zero)/", url)
    code = m.group(1) if m else ""
    return LICENCES.get(code)  # None for the no-derivatives licences


def sharpness(img: Image.Image) -> float:
    g = np.asarray(img.convert("L").resize((256, 256)).filter(ImageFilter.FIND_EDGES), dtype=float)
    return float(g.var())


def main() -> None:
    train = pd.read_parquet(ROOT / "data" / "photos_train.parquet")
    catalogue = []
    for sp in SPECIES:
        slug = sp.name.replace(" ", "_")
        rows = train[train.species == sp.name].copy()
        rows["lic"] = rows.license.map(licence)
        rows = rows[rows.lic.notna()].drop_duplicates("observer")
        scored = []
        for _, r in rows.sample(min(len(rows), 40), random_state=1).iterrows():
            try:
                with Image.open(r.path) as im:
                    scored.append((sharpness(im), r))
            except OSError:
                continue
        scored.sort(key=lambda t: -t[0])
        folder = OUT / slug
        folder.mkdir(parents=True, exist_ok=True)
        photos = []
        for i, (_, r) in enumerate(scored[:PER_SPECIES], 1):
            with Image.open(r.path) as im:
                im = im.convert("RGB")
                im.thumbnail((EDGE, EDGE))
                im.save(folder / f"{i}.jpg", quality=78, optimize=True)
            photos.append({"file": f"{slug}/{i}.jpg", "creator": r.creator or "an iNaturalist observer",
                           "license": r.lic, "licenseUrl": r.license, "source": r.url})
        catalogue.append({"name": sp.name, "common": sp.common, "slug": slug,
                          "tip": TIPS[sp.name], "photos": photos})
        print(sp.name, len(photos))
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(catalogue, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
