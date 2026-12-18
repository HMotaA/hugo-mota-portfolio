"""Train the reader network on train pages, stop early on validation pages and fit its temperature (M2 T-204)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import torch
from PIL import Image

from src import reader_data as rd
from src import reader_model as rm

TEMPERATURES = [round(0.5 + 0.05 * i, 2) for i in range(91)]
MIN_PROB = 1e-300


def load_crops(cells: list[dict[str, Any]], crops_dir: Path) -> list[np.ndarray]:
    """Return the grey crop of every cell, in the cells' order, as uint8 arrays."""
    return [np.asarray(Image.open(crops_dir / c["crop"]).convert("L"), dtype=np.uint8) for c in cells]


def char_error_rate(preds: list[str], labels: list[str]) -> float:
    """Return the summed edit distance between predictions and labels divided by the labels' total length."""
    if len(preds) != len(labels):
        raise ValueError(f"got {len(preds)} predictions for {len(labels)} labels")
    total = sum(len(t) for t in labels)
    if total == 0:
        raise ValueError("labels are empty")
    dist = 0
    for p, t in zip(preds, labels, strict=True):  # Levenshtein distance, one row at a time
        row = list(range(len(t) + 1))
        for i, pc in enumerate(p, 1):
            prev, row[0] = row[0], i
            for j, tc in enumerate(t, 1):
                prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (pc != tc))
        dist += row[len(t)]
    return dist / total


def make_batch(
    crops: list[np.ndarray],
    texts: list[str],
    idx: list[int],
    rng: np.random.Generator | None,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Return inputs (B, 1, 32, 160), concatenated CTC targets and target lengths; augmented when rng is given."""
    arrays = []
    for i in idx:  # in idx's order, so augment's draws follow it
        gray = rd.augment(crops[i], rng) if rng is not None else crops[i]
        arrays.append(rd.prepare(gray))
    x = torch.from_numpy(np.stack(arrays)).unsqueeze(1)
    targets = torch.tensor([k for i in idx for k in rd.encode(texts[i])], dtype=torch.long)
    lengths = torch.tensor([len(texts[i]) for i in idx], dtype=torch.long)
    return x, targets, lengths


def fit_temperature(logits_batches: list[torch.Tensor], texts_batches: list[list[str]]) -> float:
    """Return the temperature in TEMPERATURES with the lowest negative log probability of the true texts."""
    best_t, best_nll = TEMPERATURES[0], float("inf")
    for t in TEMPERATURES:
        nll = 0.0
        for logits, texts in zip(logits_batches, texts_batches, strict=True):
            nll -= sum(float(np.log(max(p, MIN_PROB))) for p in rm.sequence_prob(logits, texts, t))
        if nll < best_nll:  # strictly lower: the first of equal values wins
            best_t, best_nll = t, nll
    return best_t
