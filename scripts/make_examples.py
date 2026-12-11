"""Pick one held-out test photo per example species that the model identifies confidently, so the
"try an example" buttons in the app demonstrate real (not cherry-picked-from-training) behaviour.
Writes web/public/examples/*.jpg and web/src/data/examples.json with creator and licence."""
from __future__ import annotations

import json

import pandas as pd
from PIL import Image

from miti.config import MODELS_DIR, ROOT
from miti.identify import Identifier
from scripts.make_reference_photos import licence

SPECIES = ["Adansonia digitata", "Kigelia africana", "Jacaranda mimosifolia", "Colophospermum mopane"]
OUT = ROOT / "web" / "public" / "examples"


def main() -> None:
    ident = Identifier.load(MODELS_DIR / "identify")
    test = pd.read_parquet(ROOT / "data" / "photos_test.parquet")
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for sp in SPECIES:
        best = None
        for _, r in test[test.species == sp].head(30).iterrows():
            lic = licence(r.license)
            if not lic:
                continue
            with Image.open(r.path) as im:
                pred = ident.predict(im.convert("RGB"))
            if not pred.abstain and pred.top[0][0] == sp and (best is None or pred.top[0][1] > best[0]):
                best = (pred.top[0][1], r, lic)
        if best is None:
            continue
        conf, r, lic = best
        slug = sp.replace(" ", "_")
        with Image.open(r.path) as im:
            im = im.convert("RGB")
            im.thumbnail((900, 900))
            im.save(OUT / f"{slug}.jpg", quality=82, optimize=True)
        out.append({"name": sp, "file": f"{slug}.jpg", "creator": r.creator or "an iNaturalist observer",
                    "license": lic, "licenseUrl": r.license, "source": r.url})
        print(sp, round(conf, 3))
    (ROOT / "web" / "src" / "data" / "examples.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
