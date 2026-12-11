"""Train one suitability model per species, with spatial-block CV: python scripts/train_suitability.py"""
import json

import numpy as np
import pandas as pd

from miti import climate, suitability
from miti.config import DATA_DIR, MODELS_DIR

MAX_BACKGROUND = 5000


def main():
    occ = pd.read_parquet(DATA_DIR / "occurrences.parquet")
    occ["cell"] = climate.grid_cells(occ[["lon", "lat"]].to_numpy())
    occ = occ.drop_duplicates(subset=["species", "cell"])  # one record per ~9 km cell
    rng = np.random.default_rng(0)
    models, metrics, skipped = {}, {}, {}
    for sp, grp in occ.groupby("species"):
        if not suitability.enough_records(grp.cell.to_numpy()):
            skipped[sp] = int(grp.cell.nunique())
            continue
        # target-group background: where other species were recorded (same observer bias)
        bg = occ[(occ.species != sp) & (~occ.cell.isin(grp.cell))].drop_duplicates("cell")
        bg = bg.sample(min(len(bg), MAX_BACKGROUND), random_state=int(rng.integers(1e6)))
        p_xy, b_xy = grp[["lon", "lat"]].to_numpy(), bg[["lon", "lat"]].to_numpy()
        p_env, b_env = climate.sample(p_xy), climate.sample(b_xy)
        ok_p, ok_b = ~np.isnan(p_env).any(1), ~np.isnan(b_env).any(1)
        p_xy, p_env, b_xy, b_env = p_xy[ok_p], p_env[ok_p], b_xy[ok_b], b_env[ok_b]
        # count only cells that actually have climate data (coastal points can fall in the sea)
        if not suitability.enough_records(climate.grid_cells(p_xy)):
            skipped[sp] = int(len(np.unique(climate.grid_cells(p_xy))))
            continue
        cv = suitability.spatial_block_cv(p_xy, p_env, b_xy, b_env)
        cv.update(presences=len(p_xy), background=len(b_xy))
        metrics[sp] = cv
        models[sp] = suitability.train_species(p_env, b_env)
        print(f"{sp:28s} AUC {cv['auc']:.2f}  TSS {cv['tss']:.2f}  n={len(p_xy)}", flush=True)
    suitability.save_models(models, MODELS_DIR / "suitability")
    (MODELS_DIR / "suitability_metrics.json").write_text(json.dumps(metrics, indent=2))
    (MODELS_DIR / "skipped.json").write_text(json.dumps(skipped, indent=2))
    print(f"trained {len(models)} species; skipped {len(skipped)}")


if __name__ == "__main__":
    main()
