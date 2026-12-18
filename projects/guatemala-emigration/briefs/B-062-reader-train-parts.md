# Brief B-062: helpers for training the reader network (spec brief, algorithm given in full)

## Goal
Create `src/reader_train.py` with the constants and the 4 functions below (no `main` yet; a later brief adds the
training loop). The tests in `tests/test_reader_train_parts.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_reader_train_parts.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`, `extraction/`, `contracts/`.** You use
  two existing modules without opening them; their functions are listed under "What you call".
- **Never train a network or load real crops**; the tests use tiny synthetic inputs on the CPU.

## Context
M2 T-204. These helpers load the crops, measure the character error rate, build one batch of network inputs and CTC
targets (augmented during training, plain otherwise), and pick the temperature that best calibrates the network's
confidence on validation pages.

## What you import
`from __future__ import annotations` (first), `from pathlib import Path`, `from typing import Any`,
`import numpy as np`, `import torch`, `from PIL import Image`, `from src import reader_data as rd`,
`from src import reader_model as rm`. Nothing else.

## What you call (already written; do not open them)
- `rd.augment(gray: np.ndarray, rng: np.random.Generator) -> np.ndarray`: a randomly changed copy of a crop.
- `rd.prepare(gray: np.ndarray) -> np.ndarray`: a 32 x 160 float32 array in [0, 1].
- `rd.encode(text: str) -> list[int]`: CTC target ids of a label.
- `rm.sequence_prob(logits: torch.Tensor, texts: list[str], temperature: float = 1.0) -> list[float]`.

## Constants (copy exactly)
```python
TEMPERATURES = [round(0.5 + 0.05 * i, 2) for i in range(91)]
MIN_PROB = 1e-300
```

## Functions (exact signatures and docstrings)

```python
def load_crops(cells: list[dict[str, Any]], crops_dir: Path) -> list[np.ndarray]:
    """Return the grey crop of every cell, in the cells' order, as uint8 arrays."""
```
`return [np.asarray(Image.open(crops_dir / c["crop"]).convert("L"), dtype=np.uint8) for c in cells]`

```python
def char_error_rate(preds: list[str], labels: list[str]) -> float:
    """Return the summed edit distance between predictions and labels divided by the labels' total length."""
```
```
if len(preds) != len(labels): raise ValueError(f"got {len(preds)} predictions for {len(labels)} labels")
total = sum(len(t) for t in labels)
if total == 0: raise ValueError("labels are empty")
dist = 0
for p, t in zip(preds, labels, strict=True):          # Levenshtein distance, one row at a time
    row = list(range(len(t) + 1))
    for i, pc in enumerate(p, 1):
        prev, row[0] = row[0], i
        for j, tc in enumerate(t, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (pc != tc))
    dist += row[len(t)]
return dist / total
```

```python
def make_batch(
    crops: list[np.ndarray],
    texts: list[str],
    idx: list[int],
    rng: np.random.Generator | None,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Return inputs (B, 1, 32, 160), concatenated CTC targets and target lengths; augmented when rng is given."""
```
```
arrays = []
for i in idx:                                          # in idx's order, so augment's draws follow it
    gray = rd.augment(crops[i], rng) if rng is not None else crops[i]
    arrays.append(rd.prepare(gray))
x = torch.from_numpy(np.stack(arrays)).unsqueeze(1)
targets = torch.tensor([k for i in idx for k in rd.encode(texts[i])], dtype=torch.long)
lengths = torch.tensor([len(texts[i]) for i in idx], dtype=torch.long)
return x, targets, lengths
```

```python
def fit_temperature(logits_batches: list[torch.Tensor], texts_batches: list[list[str]]) -> float:
    """Return the temperature in TEMPERATURES with the lowest negative log probability of the true texts."""
```
```
best_t, best_nll = TEMPERATURES[0], float("inf")
for t in TEMPERATURES:
    nll = 0.0
    for logits, texts in zip(logits_batches, texts_batches, strict=True):
        nll -= sum(float(np.log(max(p, MIN_PROB))) for p in rm.sequence_prob(logits, texts, t))
    if nll < best_nll:                                  # strictly lower: the first of equal values wins
        best_t, best_nll = t, nll
return best_t
```

## Known pitfalls
- `unsqueeze(1)` adds the channel axis: the shape is (batch, 1, 32, 160).
- Lengths are the label texts' lengths (commas count).
- `max(p, MIN_PROB)` keeps `log` finite when a probability underflows to 0.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits with the
  edit tool.
- The write tool leaves the file without its final newline, so `ruff format --check` fails once. Fix that, and any
  other formatting, with exactly this command: `.venv/bin/python -m ruff format src/reader_train.py`. Do not probe
  how files end: never create a test or probe file anywhere, in the repo, in `/tmp` or elsewhere.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/reader_train.py`. No other file, inside or outside the repo. Every file ends with a newline. Type hints and a one-line
  docstring on every function (the docstrings above, word for word); the module docstring is
  `"""Train the reader network on train pages, stop early on validation pages and fit its temperature (M2 T-204)."""`.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/reader_train.py && .venv/bin/python -m ruff check src/reader_train.py tests/test_reader_train_parts.py && .venv/bin/python -m mypy src/reader_train.py && .venv/bin/python -m pytest -q tests/test_reader_train_parts.py tests/test_src_hygiene.py`
