"""Per-species climate suitability: presence vs background, gradient boosting, spatial CV."""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

MIN_CELLS = 40  # de-duplicated grid cells needed to train a species


def enough_records(cells: np.ndarray) -> bool:
    return len(np.unique(cells)) >= MIN_CELLS


def train_species(presence_env: np.ndarray, background_env: np.ndarray) -> HistGradientBoostingClassifier:
    """Class-balanced, so a score of 0.5 means 'as suitable as a typical presence site'."""
    X = np.vstack([presence_env, background_env])
    y = np.r_[np.ones(len(presence_env)), np.zeros(len(background_env))]
    model = HistGradientBoostingClassifier(max_depth=4, max_iter=150, learning_rate=0.06,
                                           class_weight="balanced", random_state=0)
    return model.fit(X, y)


def predict(model, env: np.ndarray) -> np.ndarray:
    return model.predict_proba(env)[:, 1]


def spatial_blocks(xy: np.ndarray, blocks: int = 5) -> np.ndarray:
    """Assign each point to one of `blocks` equal-count longitude bands (0..blocks-1)."""
    edges = np.quantile(xy[:, 0], np.linspace(0, 1, blocks + 1)[1:-1])
    return np.digitize(xy[:, 0], edges)


def _tss(y_true: np.ndarray, p: np.ndarray, thr: float = 0.5) -> float:
    pred = p >= thr
    sens = (pred & (y_true == 1)).sum() / max((y_true == 1).sum(), 1)
    spec = (~pred & (y_true == 0)).sum() / max((y_true == 0).sum(), 1)
    return float(sens + spec - 1)


def spatial_block_cv(pres_xy, pres_env, bg_xy, bg_env, blocks: int = 5) -> dict:
    """Leave one longitude block out at a time; pooled AUC and TSS on the held-out blocks."""
    xy = np.vstack([pres_xy, bg_xy])
    env = np.vstack([pres_env, bg_env])
    y = np.r_[np.ones(len(pres_xy)), np.zeros(len(bg_xy))]
    ids = spatial_blocks(xy, blocks)
    preds, truth = [], []
    for b in range(blocks):
        tr, te = ids != b, ids == b
        if y[te].min() == y[te].max():
            continue
        model = train_species(env[tr & (y == 1)], env[tr & (y == 0)])
        preds.append(predict(model, env[te]))
        truth.append(y[te])
    if not preds:
        raise ValueError("no usable fold: every held-out block contained a single class")
    p, t = np.concatenate(preds), np.concatenate(truth)
    return {"auc": float(roc_auc_score(t, p)), "tss": _tss(t, p)}


def rank_species(env: np.ndarray, models: dict) -> list[tuple[str, float]]:
    """env is 1 x n_features. Returns species sorted by suitability, best first."""
    scores = {name: float(predict(m, env)[0]) for name, m in models.items()}
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)


def save_models(models: dict, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name, m in models.items():
        joblib.dump(m, directory / f"{name.replace(' ', '_')}.joblib", compress=3)


def load_models(directory: Path) -> dict:
    return {p.stem.replace("_", " "): joblib.load(p) for p in sorted(directory.glob("*.joblib"))}
