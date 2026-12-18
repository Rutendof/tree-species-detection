"""Frozen DINOv2 features + linear head, calibrated, with abstain thresholds; exports ONNX.
Runs on a laptop CPU (a few minutes). For higher accuracy, fine-tune the backbone on a free
Kaggle GPU and re-export with the same calibration code. Usage: python notebooks/train_identify.py

If data/outsiders_manifest.parquet exists (scripts/fetch_outsiders.py), the head also learns an
"Other tree" class from those photos. Outsider species are split into train / validation / test by
species, so the test numbers measure trees the model has never seen."""
import json

import numpy as np
import pandas as pd
import timm
import torch
from PIL import Image
from sklearn.linear_model import LogisticRegression

from miti import identify
from miti.config import DATA_DIR, MODELS_DIR

BACKBONE = "vit_small_patch14_dinov2.lvd142m"
torch.set_num_threads(max(1, torch.get_num_threads()))


OTHER_WEIGHT = 0.25  # "Other tree" has many photos; weight it down so it does not swallow real species
OUTSIDER_SPLIT = (0.7, 0.15)  # fractions of outsider species used for train / validation, rest test


def load(split):
    return pd.read_parquet(DATA_DIR / f"photos_{split}.parquet")


def features(model, paths, batch=32, flip=False):
    out = []
    for i in range(0, len(paths), batch):
        ims = [Image.open(p) for p in paths[i:i + batch]]
        if flip:
            ims = [im.transpose(Image.FLIP_LEFT_RIGHT) for im in ims]
        x = np.concatenate([identify.preprocess(im) for im in ims])
        with torch.no_grad():
            f = model(torch.from_numpy(x))
        out.append(torch.nn.functional.normalize(f, dim=1).numpy())
        if (i // batch) % 10 == 0:
            print(f"  features {i}/{len(paths)}", flush=True)
    return np.concatenate(out)


class Head(torch.nn.Module):
    def __init__(self, backbone, w, b):
        super().__init__()
        self.backbone = backbone
        self.linear = torch.nn.Linear(w.shape[1], w.shape[0])
        self.linear.weight.data = torch.tensor(w, dtype=torch.float32)
        self.linear.bias.data = torch.tensor(b, dtype=torch.float32)

    def forward(self, x):
        return self.linear(torch.nn.functional.normalize(self.backbone(x), dim=1))


def outsider_features(backbone):
    """Features of the photos of other trees (and mirrored copies), or None when they were not fetched."""
    manifest = DATA_DIR / "outsiders_manifest.parquet"
    if not manifest.exists():
        return None
    cache = DATA_DIR / "outsider_features.npz"
    m = pd.read_parquet(manifest)
    if cache.exists():
        z = np.load(cache, allow_pickle=True)
        if len(z["X"]) == len(m):
            return z["X"], z["Xf"], z["species"]
    X, Xf = features(backbone, m.path.tolist()), features(backbone, m.path.tolist(), flip=True)
    np.savez(cache, X=X, Xf=Xf, species=m.species.to_numpy(), photo_id=m.photo_id.to_numpy())
    return X, Xf, m.species.to_numpy()


def main():
    tr, va, te = load("train"), load("val"), load("test")
    labels = sorted(tr.species.unique())
    idx = {s: i for i, s in enumerate(labels)}
    ytr, yva, yte = (np.array([idx[s] for s in d.species]) for d in (tr, va, te))
    backbone = timm.create_model(BACKBONE, pretrained=True, num_classes=0, img_size=identify.SIZE).eval()
    cache = DATA_DIR / "identify_features.npz"
    if cache.exists():
        z = np.load(cache)
        Xtr, Xva, Xte, Xtr_flip = z["tr"], z["va"], z["te"], z["tr_flip"]
    else:
        Xtr, Xva, Xte = (features(backbone, d.path.tolist()) for d in (tr, va, te))
        Xtr_flip = features(backbone, tr.path.tolist(), flip=True)
        np.savez(cache, tr=Xtr, va=Xva, te=Xte, tr_flip=Xtr_flip)
    # training on mirrored copies doubles the data; validation and test stay untouched
    K = len(labels)
    outs = outsider_features(backbone)
    Xfit, yfit, wfit = np.vstack([Xtr, Xtr_flip]), np.r_[ytr, ytr], np.ones(2 * len(ytr))
    if outs is not None:
        OX, OXf, osp = outs
        rng = np.random.default_rng(0)
        species = sorted(set(osp))
        rng.shuffle(species)
        a, b = int(OUTSIDER_SPLIT[0] * len(species)), int((OUTSIDER_SPLIT[0] + OUTSIDER_SPLIT[1]) * len(species))
        part = {s: 0 if i < a else 1 if i < b else 2 for i, s in enumerate(species)}
        which = np.array([part[s] for s in osp])
        Xfit = np.vstack([Xfit, OX[which == 0], OXf[which == 0]])
        yfit = np.r_[yfit, np.full(2 * (which == 0).sum(), K)]
        wfit = np.r_[wfit, np.full(2 * (which == 0).sum(), OTHER_WEIGHT)]
        labels = [*labels, identify.OTHER_LABEL]  # last, so the species indices do not move
    best = max(((LogisticRegression(C=c, max_iter=3000).fit(Xfit, yfit, sample_weight=wfit), c) for c in (1, 5, 20, 50)),
               key=lambda mc: mc[0].score(Xva, yva))
    clf, C = best
    lva, lte = clf.decision_function(Xva), clf.decision_function(Xte)
    if outs is not None:
        lva_o = clf.decision_function(OX[which == 1])
        T = identify.fit_temperature(np.vstack([lva, lva_o]), np.r_[yva, np.full(len(lva_o), K)])
    else:
        T = identify.fit_temperature(lva, yva)
    pva = identify.softmax(lva / T)
    thr = identify.choose_abstain_threshold(pva, yva, 0.9)
    strong = max(thr, identify.choose_abstain_threshold(pva, yva, 0.95))
    p = identify.softmax(lte / T)
    conf, pred = p.max(1), p.argmax(1)
    keep = (conf >= thr) & (pred < K)
    top3 = np.mean([yte[i] in np.argsort(p[i])[::-1][:3] for i in range(len(yte))])
    per_species = {s: float((pred[yte == i] == i).mean()) for s, i in idx.items() if (yte == i).any()}
    metrics = {"backbone": BACKBONE, "C": C, "temperature": T, "threshold": thr,
               "n_train": len(tr), "n_val": len(va), "n_test": len(te),
               "top1": float((pred == yte).mean()), "top3": float(top3),
               "ece_before": identify.ece(identify.softmax(lte), yte),
               "ece_after": identify.ece(p, yte),
               "abstain_rate": float(1 - keep.mean()),
               "precision_when_answering": float((pred[keep] == yte[keep]).mean()) if keep.any() else None,
               "strong_threshold": strong, "per_species_top1": per_species}
    if outs is not None:
        po = identify.softmax(clf.decision_function(OX[which == 2]) / T)
        def level(q):
            return np.where(q.argmax(1) == K, "other", np.where(q.max(1) >= strong, "high",
                            np.where(q.max(1) >= thr, "possible", "unsure")))

        def share(q):
            return {k: float((level(q) == k).mean()) for k in ("high", "possible", "unsure", "other")}

        hi = level(p) == "high"
        metrics["other_class"] = {
            "weight": OTHER_WEIGHT, "outsider_species": {"train": int(len(set(osp[which == 0]))),
                                                          "validation": int(len(set(osp[which == 1]))),
                                                          "test": int(len(set(osp[which == 2])))},
            "outsider_photos_test": int((which == 2).sum()),
            "test_species": sorted(set(osp[which == 2])),
            "unseen_outsiders_levels": share(po), "known_test_levels": share(p),
            "known_test_precision_when_high": float((pred[hi] == yte[hi]).mean()) if hi.any() else None}
    out = MODELS_DIR / "identify"
    out.mkdir(parents=True, exist_ok=True)
    model = Head(backbone, clf.coef_, clf.intercept_).eval()
    torch.onnx.export(model, torch.zeros(1, 3, identify.SIZE, identify.SIZE), str(out / "model.onnx"),
                      input_names=["input"], output_names=["logits"], opset_version=17,
                      dynamic_axes=None, dynamo=False)
    (out / "calibration.json").write_text(json.dumps({"labels": labels, "temperature": T, "threshold": thr,
                                                      "strong_threshold": strong}))
    (MODELS_DIR / "identify_metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps({k: v for k, v in metrics.items() if k != "per_species_top1"}, indent=2))


if __name__ == "__main__":
    main()
