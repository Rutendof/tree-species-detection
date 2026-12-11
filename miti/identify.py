"""Tree identification with calibrated confidence and an explicit 'not sure' answer."""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import minimize_scalar

SIZE = 224
MEAN = np.array([0.485, 0.456, 0.406], dtype="float32")
STD = np.array([0.229, 0.224, 0.225], dtype="float32")
BLANK_STD = 6.0  # pixel std below this: a blank or flat image, not a photo of a tree


def softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)


def ece(probs: np.ndarray, labels: np.ndarray, bins: int = 10) -> float:
    """Expected calibration error."""
    conf, pred = probs.max(1), probs.argmax(1)
    edges = np.linspace(0, 1, bins + 1)
    err = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            err += m.mean() * abs((pred[m] == labels[m]).mean() - conf[m].mean())
    return float(err)


def fit_temperature(logits: np.ndarray, labels: np.ndarray) -> float:
    def nll(t):
        p = softmax(logits / t)
        return -np.log(p[np.arange(len(labels)), labels] + 1e-12).mean()
    return float(minimize_scalar(nll, bounds=(0.05, 10.0), method="bounded").x)


def choose_abstain_threshold(probs: np.ndarray, labels: np.ndarray,
                             target_precision: float = 0.9) -> float:
    """Lowest confidence at which the answers we do give are right >= target_precision of the time."""
    conf, correct = probs.max(1), probs.argmax(1) == labels
    for t in np.sort(np.unique(conf)):
        keep = conf >= t
        if keep.sum() >= 20 and correct[keep].mean() >= target_precision:
            return float(t)
    return 1.01  # never confident enough: always abstain


@dataclass(frozen=True)
class Prediction:
    top: list[tuple[str, float]]
    abstain: bool
    reason: str | None


class Identifier:
    def __init__(self, logits_fn: Callable[[Image.Image], np.ndarray], labels: list[str],
                 temperature: float, threshold: float):
        self._logits, self.labels = logits_fn, labels
        self.temperature, self.threshold = temperature, threshold

    @classmethod
    def load(cls, directory: Path) -> Identifier:
        import onnxruntime as ort

        directory = Path(directory)
        meta = json.loads((directory / "calibration.json").read_text())
        sess = ort.InferenceSession(str(directory / "model.onnx"), providers=["CPUExecutionProvider"])
        name = sess.get_inputs()[0].name

        def logits_fn(im: Image.Image) -> np.ndarray:
            return sess.run(None, {name: preprocess(im)})[0][0]

        return cls(logits_fn, meta["labels"], meta["temperature"], meta["threshold"])

    def predict(self, image: Image.Image) -> Prediction:
        probs = softmax(np.asarray(self._logits(image), dtype=float) / self.temperature)
        order = np.argsort(probs)[::-1][:3]
        top = [(self.labels[i], float(probs[i])) for i in order]
        if np.asarray(image.convert("L"), dtype=float).std() < BLANK_STD:
            return Prediction(top, True, "the image looks blank or flat, not a photo of a tree")
        if top[0][1] < self.threshold:
            return Prediction(top, True, "not sure: the photo does not clearly match one species")
        return Prediction(top, False, None)


def preprocess(im: Image.Image) -> np.ndarray:
    im = im.convert("RGB").resize((SIZE, SIZE))
    arr = (np.asarray(im, dtype="float32") / 255.0 - MEAN) / STD
    return arr.transpose(2, 0, 1)[None].astype("float32")
