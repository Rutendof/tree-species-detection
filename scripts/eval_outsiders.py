"""How well does 'not sure' reject trees outside the 20 species, and what does it cost on the 20?
Usage: python scripts/eval_outsiders.py   (needs data/outsiders from fetch_outsiders.py)"""
import json

import numpy as np
import pandas as pd
from PIL import Image

from miti import identify
from miti.config import DATA_DIR

MODEL_DIR = DATA_DIR.parent / "models" / "identify"


def probs_for(ident, paths):
    out = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        out.append(identify.softmax(np.asarray(ident._logits(im), dtype=float) / ident.temperature))
    return np.array(out)


def main():
    ident = identify.Identifier.load(MODEL_DIR)
    out = pd.read_parquet(DATA_DIR / "outsiders_manifest.parquet")
    test = pd.read_parquet(DATA_DIR / "photos_test.parquet")
    val = pd.read_parquet(DATA_DIR / "photos_val.parquet")
    labels = ident.labels
    pout = probs_for(ident, out.path)
    ptest = probs_for(ident, test.path)
    pval = probs_for(ident, val.path)
    ytest = np.array([labels.index(s) for s in test.species])
    yval = np.array([labels.index(s) for s in val.species])
    species = sorted(out.species.unique())
    tune_sp = set(species[::2])
    is_tune = out.species.isin(tune_sp).to_numpy()
    np.savez(DATA_DIR / "outsider_probs.npz", pout=pout, ptest=ptest, pval=pval, ytest=ytest, yval=yval, is_tune=is_tune)
    print("current threshold", round(ident.threshold, 3))
    for name, thr in [("current", ident.threshold)] + [(f"{t:.2f}", t) for t in (0.8, 0.85, 0.9, 0.95, 0.97, 0.99)]:
        acc = ptest.max(1) >= thr
        rej_t = (pout[is_tune].max(1) < thr).mean()
        rej_h = (pout[~is_tune].max(1) < thr).mean()
        prec = (ptest.argmax(1)[acc] == ytest[acc]).mean() if acc.any() else float("nan")
        print(f"thr {name:8s} answers-on-known {acc.mean():.2f} precision {prec:.3f} | outsiders rejected: tune {rej_t:.2f} holdout {rej_h:.2f}")


if __name__ == "__main__":
    main()
