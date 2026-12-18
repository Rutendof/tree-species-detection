"""How does the model treat trees outside the 20 species, and what does it cost on the 20?
Usage: python scripts/eval_outsiders.py   (needs data/outsiders from fetch_outsiders.py and a model trained by
notebooks/train_identify.py, which records which outsider species it never saw in training)

Only outsider species held out of training are counted, so the numbers are for trees the model has not seen."""
import collections
import json

import pandas as pd
from PIL import Image

from miti import identify
from miti.config import DATA_DIR, MODELS_DIR

LEVELS = ("high", "possible", "unsure", "other")


def levels(ident, paths):
    c = collections.Counter(ident.predict(Image.open(p)).level for p in paths)
    n = sum(c.values())
    return {k: c[k] / n for k in LEVELS}, n


def main():
    ident = identify.Identifier.load(MODELS_DIR / "identify")
    held_out = set(json.loads((MODELS_DIR / "identify_metrics.json").read_text())["other_class"]["test_species"])
    out = pd.read_parquet(DATA_DIR / "outsiders_manifest.parquet")
    out = out[out.species.isin(held_out)]
    known = pd.read_parquet(DATA_DIR / "photos_test.parquet")
    for name, df in (("unseen other-tree photos", out), ("known-species test photos", known)):
        share, n = levels(ident, df.path)
        print(f"{name} (n={n}): " + ", ".join(f"{k} {share[k]:.1%}" for k in LEVELS))


if __name__ == "__main__":
    main()
