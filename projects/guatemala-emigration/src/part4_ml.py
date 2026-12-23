"""Part 4 gradient boosting and MLP ensemble on weighted cell rows (prereg-part4 §2)."""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.neural_network import MLPClassifier

from src.predict_base import INPUTS


def levels(frame: pd.DataFrame, keys: list[str]) -> dict[str, list[Any]]:
    """Sorted distinct values of each key in the training frame."""
    return {k: sorted(frame[k].unique().tolist()) for k in keys}


def codes(frame: pd.DataFrame, keys: list[str], lv: dict[str, list[Any]]) -> np.ndarray:
    """Columns: each key as its position in `lv` (unseen value -> NaN), then INPUTS; float."""
    cols = [frame[k].map({v: i for i, v in enumerate(lv[k])}).to_numpy(float) for k in keys]
    return np.column_stack([*cols, frame[INPUTS].to_numpy(float)])


def onehot(frame: pd.DataFrame, keys: list[str], lv: dict[str, list[Any]]) -> np.ndarray:
    """Columns: one indicator per level of each key in `lv` order (unseen value -> all 0), then INPUTS; float."""
    cols = [(frame[k].to_numpy()[:, None] == np.array(lv[k], dtype=object)[None, :]).astype(float) for k in keys]
    return np.column_stack([*cols, frame[INPUTS].to_numpy(float)])


def rows(x: np.ndarray, py: np.ndarray, ev: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build weighted binary rows, weights divided by their mean.

    Every cell gives a row with label 0 and weight py - ev; then each cell with ev > 0 gives a row with label 1 and
    weight ev.
    """
    pos = ev > 0
    xx = np.vstack([x, x[pos]])
    yy = np.r_[np.zeros(len(x)), np.ones(int(pos.sum()))]
    ww = np.r_[py - ev, ev[pos]].astype(float)
    return xx, yy, ww / ww.mean()


def fit_hgb(x: np.ndarray, y: np.ndarray, w: np.ndarray, n_keys: int) -> HistGradientBoostingClassifier:
    """Fit gradient boosting with the prereg settings; the first n_keys columns are categorical."""
    m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.1, max_leaf_nodes=31, early_stopping=False,
                                       categorical_features=list(range(n_keys)), random_state=0)
    return m.fit(x, y, sample_weight=w)


def fit_mlp(x: np.ndarray, y: np.ndarray, w: np.ndarray, seeds: list[int]) -> list[MLPClassifier]:
    """Fit one MLP per seed with the prereg settings (seed as random_state)."""
    out = []
    for s in seeds:
        m = MLPClassifier(hidden_layer_sizes=(64, 32), activation="relu", solver="adam", learning_rate_init=0.001,
                          alpha=0.0001, batch_size=8192, max_iter=20, early_stopping=False, random_state=s)
        out.append(m.fit(x, y, sample_weight=w))
    return out
