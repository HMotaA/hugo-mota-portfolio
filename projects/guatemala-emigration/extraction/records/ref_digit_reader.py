"""Reference solution (hidden from the coder) for B-007a/b: a digit reader trained on verified cells."""
from __future__ import annotations

import numpy as np
from PIL import Image
from sklearn.svm import SVC

INK_THRESHOLD = 140
MIN_HEIGHT_SHARE = 0.6
MIN_INK_PIXELS = 4
MERGED_WIDTH_RATIO = 1.8
FEATURE_SIZE = (12, 16)  # width, height


def ink_mask(gray: np.ndarray) -> np.ndarray:
    """True where a pixel is ink (darker than INK_THRESHOLD)."""
    return np.asarray(gray) < INK_THRESHOLD


def isolate_line(mask: np.ndarray) -> np.ndarray:
    """Keep only the band of consecutive ink rows whose centre is closest to the image's vertical centre."""
    rows = mask.any(axis=1)
    bands, start = [], None
    for i, r in enumerate(rows):
        if r and start is None:
            start = i
        if not r and start is not None:
            bands.append((start, i))
            start = None
    if start is not None:
        bands.append((start, len(rows)))
    out = np.zeros_like(mask)
    if not bands:
        return out
    mid = mask.shape[0] / 2
    s, e = min(bands, key=lambda b: (abs((b[0] + b[1]) / 2 - mid), b[0]))
    out[s:e] = mask[s:e]
    return out


def segment(mask: np.ndarray) -> list[tuple[int, int]]:
    """Runs of consecutive ink columns (start, end-exclusive), left to right, without commas and specks."""
    cols = mask.any(axis=0)
    runs, start = [], None
    for j, c in enumerate(cols):
        if c and start is None:
            start = j
        if not c and start is not None:
            runs.append((start, j))
            start = None
    if start is not None:
        runs.append((start, len(cols)))
    info = []
    for s, e in runs:
        sub = mask[:, s:e]
        r = np.where(sub.any(axis=1))[0]
        info.append((s, e, int(r[-1] - r[0] + 1), int(sub.sum())))
    if not info:
        return []
    tallest = max(h for _, _, h, _ in info)
    return [(s, e) for s, e, h, n in info if h >= MIN_HEIGHT_SHARE * tallest and n >= MIN_INK_PIXELS]


def digit_features(mask: np.ndarray, run: tuple[int, int]) -> np.ndarray:
    """One digit as 192 floats in [0, 1]: its ink box resized to 12x16 (bilinear)."""
    sub = mask[:, run[0]:run[1]]
    r = np.where(sub.any(axis=1))[0]
    sub = sub[r[0]:r[-1] + 1]
    img = Image.fromarray((sub * 255).astype(np.uint8)).resize(FEATURE_SIZE, Image.BILINEAR)
    return (np.asarray(img, dtype=np.float32) / 255.0).ravel()


def build_training(images: np.ndarray, values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Digit samples from cells whose run count equals the value's digit count; other cells are skipped."""
    X, y = [], []
    for img, v in zip(images, values):
        mask = isolate_line(ink_mask(img))
        runs = segment(mask)
        digits = str(int(v))
        if len(runs) != len(digits):
            continue
        for run, d in zip(runs, digits):
            X.append(digit_features(mask, run))
            y.append(int(d))
    return np.array(X, dtype=np.float32).reshape(-1, FEATURE_SIZE[0] * FEATURE_SIZE[1]), np.array(y, dtype=np.int64)


def train(X: np.ndarray, y: np.ndarray) -> SVC:
    """RBF support-vector classifier, C=10, gamma='scale' (deterministic)."""
    return SVC(C=10, gamma="scale").fit(X, y)


def read_cell(model: SVC, gray: np.ndarray) -> int | None:
    """The cell's integer, or None when there is no ink or a run looks like merged digits."""
    mask = isolate_line(ink_mask(gray))
    runs = segment(mask)
    if not runs:
        return None
    widths = sorted(e - s for s, e in runs)
    median = widths[len(widths) // 2]
    if len(runs) > 1 and max(widths) > MERGED_WIDTH_RATIO * median:
        return None
    X = np.stack([digit_features(mask, r) for r in runs])
    return int("".join(str(int(d)) for d in model.predict(X)))
