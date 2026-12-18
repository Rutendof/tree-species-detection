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


def test_middle_confidence_is_a_possible_match_not_a_confident_one():
    ident = identify.Identifier(lambda im: np.array([2.0, 0.0, 0.0, 0.0]), LABELS, 1.0, 0.5, strong_threshold=0.9)
    p = ident.predict(img(1))
    assert not p.abstain and p.level == "possible" and p.reason and p.top[0][1] < 0.9


def test_high_confidence_is_a_confident_match():
    ident = identify.Identifier(lambda im: np.array([9.0, 0.0, 0.0, 0.0]), LABELS, 1.0, 0.5, strong_threshold=0.9)
    p = ident.predict(img(1))
    assert not p.abstain and p.level == "high" and p.reason is None


def test_low_confidence_level_is_unsure():
    assert make([0.1, 0.0, 0.05, 0.02]).predict(img(5)).level == "unsure"


def test_strong_threshold_defaults_to_the_old_threshold():
    ident = identify.Identifier(lambda im: np.array([9.0, 0.0, 0.0, 0.0]), LABELS, 1.0, 0.5)
    assert ident.strong_threshold == 0.5


def test_choose_strong_threshold_limits_outsiders_accepted():
    outsiders = np.array([0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.99, 0.55, 0.65])
    t = identify.choose_strong_threshold(outsiders, max_accepted=0.2)
    assert (outsiders >= t).mean() <= 0.2
    assert (outsiders >= t - 1e-9).sum() >= 1


OTHER = identify.OTHER_LABEL
LABELS_WITH_OTHER = [*LABELS, OTHER]


def make_other(logits, thr=0.5, strong=0.9):
    return identify.Identifier(lambda im: np.asarray(logits, dtype=float), LABELS_WITH_OTHER, 1.0, thr, strong)


def test_other_tree_label_is_last_so_species_indices_do_not_shift():
    assert OTHER == "Other tree"


def test_other_tree_answer_is_not_a_species_and_shows_the_closest_species():
    p = make_other([1.0, 3.0, 2.0, 0.0, 5.0]).predict(img(1))
    assert p.level == "other" and p.abstain and p.reason
    assert [n for n, _ in p.top] == ["Colophospermum mopane", "Jacaranda mimosifolia", "Adansonia digitata"]
    assert OTHER not in [n for n, _ in p.top]


def test_species_answer_still_works_when_the_model_has_an_other_class():
    p = make_other([9.0, 0.0, 0.0, 0.0, 0.0]).predict(img(1))
    assert p.level == "high" and not p.abstain and p.top[0][0] == "Adansonia digitata"


def test_other_tree_wins_even_when_blank_image_check_would_pass():
    assert make_other([0.0, 0.0, 0.0, 0.0, 9.0]).predict(img(1)).level == "other"
