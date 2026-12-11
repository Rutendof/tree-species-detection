"""Frozen DINOv2 features + linear head, calibrated, with an abstain threshold; exports ONNX.
Runs on a laptop CPU (a few minutes). For higher accuracy, fine-tune the backbone on a free
Kaggle GPU and re-export with the same calibration code. Usage: python notebooks/train_identify.py"""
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
    Xfit, yfit = np.vstack([Xtr, Xtr_flip]), np.r_[ytr, ytr]
    best = max(((LogisticRegression(C=c, max_iter=3000).fit(Xfit, yfit), c) for c in (1, 5, 20, 50)),
               key=lambda mc: mc[0].score(Xva, yva))
    clf, C = best
    lva, lte = clf.decision_function(Xva), clf.decision_function(Xte)
    T = identify.fit_temperature(lva, yva)
    thr = identify.choose_abstain_threshold(identify.softmax(lva / T), yva, 0.9)
    p = identify.softmax(lte / T)
    conf, pred = p.max(1), p.argmax(1)
    keep = conf >= thr
    top3 = np.mean([yte[i] in np.argsort(p[i])[::-1][:3] for i in range(len(yte))])
    per_species = {s: float((pred[yte == i] == i).mean()) for s, i in idx.items() if (yte == i).any()}
    metrics = {"backbone": BACKBONE, "C": C, "temperature": T, "threshold": thr,
               "n_train": len(tr), "n_val": len(va), "n_test": len(te),
               "top1": float((pred == yte).mean()), "top3": float(top3),
               "ece_before": identify.ece(identify.softmax(lte), yte),
               "ece_after": identify.ece(p, yte),
               "abstain_rate": float(1 - keep.mean()),
               "precision_when_answering": float((pred[keep] == yte[keep]).mean()) if keep.any() else None,
               "per_species_top1": per_species}
    out = MODELS_DIR / "identify"
    out.mkdir(parents=True, exist_ok=True)
    model = Head(backbone, clf.coef_, clf.intercept_).eval()
    torch.onnx.export(model, torch.zeros(1, 3, identify.SIZE, identify.SIZE), str(out / "model.onnx"),
                      input_names=["input"], output_names=["logits"], opset_version=17,
                      dynamic_axes=None, dynamo=False)
    (out / "calibration.json").write_text(json.dumps({"labels": labels, "temperature": T, "threshold": thr}))
    (MODELS_DIR / "identify_metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps({k: v for k, v in metrics.items() if k != "per_species_top1"}, indent=2))


if __name__ == "__main__":
    main()
