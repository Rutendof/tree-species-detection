import numpy as np
from PIL import Image

from miti import identify

LABELS = ["Adansonia digitata", "Colophospermum mopane", "Jacaranda mimosifolia", "Kigelia africana"]


def img(seed=0, size=64):
    rng = np.random.default_rng(seed)
    return Image.fromarray(rng.integers(0, 255, (size, size, 3), dtype=np.uint8))


def make(logits, T=1.0, thr=0.6):
    return identify.Identifier(lambda im: np.asarray(logits, dtype=float), LABELS, T, thr)


def test_temperature_reduces_calibration_error():
    rng = np.random.default_rng(0)
    n, c = 2000, 4
    labels = rng.integers(0, c, n)
    logits = rng.normal(size=(n, c)) * 2
    logits[np.arange(n), labels] += 4  # over-confident: add noise that flips some predictions
    flip = rng.random(n) < 0.3
    labels[flip] = rng.integers(0, c, flip.sum())
    T = identify.fit_temperature(logits, labels)
    assert T > 1.0
    assert identify.ece(identify.softmax(logits / T), labels) < identify.ece(identify.softmax(logits), labels)


def test_abstains_below_threshold():
    p = make([1.0, 0.9, 0.8, 0.7]).predict(img())
    assert p.abstain and p.reason and len(p.top) == 3


def test_confident_prediction_does_not_abstain():
    p = make([9.0, 0.0, 0.0, 0.0]).predict(img())
    assert not p.abstain and p.top[0][0] == "Adansonia digitata" and p.top[0][1] > 0.9


def test_blank_image_abstains_even_if_model_is_confident():
    blank = Image.new("RGB", (64, 64), (128, 128, 128))
    p = make([9.0, 0.0, 0.0, 0.0]).predict(blank)
    assert p.abstain and "blank" in p.reason


def test_non_tree_noise_image_abstains_with_flat_logits():
    assert make([0.1, 0.0, 0.05, 0.02]).predict(img(5)).abstain


def test_threshold_meets_target_precision_on_validation():
    rng = np.random.default_rng(1)
    n, c = 1500, 4
    labels = rng.integers(0, c, n)
    probs = identify.softmax(rng.normal(size=(n, c)) * 1.5 + np.eye(c)[labels] * 2.5)
    thr = identify.choose_abstain_threshold(probs, labels, target_precision=0.9)
    conf, pred = probs.max(1), probs.argmax(1)
    keep = conf >= thr
    assert keep.sum() > 0 and (pred[keep] == labels[keep]).mean() >= 0.9
