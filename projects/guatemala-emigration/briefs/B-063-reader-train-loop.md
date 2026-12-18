# Brief B-063: the training loop and run card of the reader network (exact-code brief, edit of an existing file)

## Goal
Add the imports, two constants, three functions and `main` below to `src/reader_train.py`, which exists already
(B-062). The tests in `tests/test_reader_train_loop.py` and `tests/test_reader_train_parts.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/reader_train.py` (the file you edit)
- `tests/test_reader_train_loop.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`, `extraction/`, `contracts/`** or any
  other file in `src/`.
- **Never run `main` or `python -m src.reader_train`**, and never train on real data; the judge does, at night.

## Context
M2 T-204. One training run: seed numpy and torch from the run's seed, train the CRNN on train-page cells with
augmentation, check the character error rate on validation pages after every epoch, stop after `early_stop_patience`
epochs without a strictly lower rate, restore the best weights, fit the temperature on validation pages, and write
`weights.pt` and `card.json` (the run record with data and weight hashes). The training loop is a decision about
seeds and draw order, so this brief gives the code itself.

## Edits (small, targeted, with the edit tool; never rewrite the file)
1. Imports: the import block must become exactly this (keep `from __future__ import annotations` first):
```python
from __future__ import annotations

import copy
import hashlib
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
import yaml
from PIL import Image
from torch import nn

from src import reader_data as rd
from src import reader_model as rm
```
2. After the line `MIN_PROB = 1e-300` add:
```python
DEFAULT_ARGS = ["config/reader.yaml", "1", "models/reader/seed1", "mps"]
RUN_ARGS = 4
```
3. At the end of the file (after `fit_temperature`, with two blank lines before), add exactly this code:
```python
def run_epoch(  # noqa: PLR0913 - the training state, passed explicitly
    model: nn.Module,
    opt: torch.optim.Optimizer,
    crops: list[np.ndarray],
    cells: list[dict[str, Any]],
    rng: np.random.Generator,
    device: str,
    batch_size: int,
) -> float:
    """Train one pass over the cells in a seeded random order with augmentation; return the mean weighted loss."""
    model.train()
    texts = [c["text"] for c in cells]
    weights = torch.tensor([float(c["weight"]) for c in cells])
    order = rng.permutation(len(cells)).tolist()
    total, count = 0.0, 0
    for start in range(0, len(order), batch_size):
        idx = order[start : start + batch_size]
        x, targets, lengths = make_batch(crops, texts, idx, rng)
        logits = model(x.to(device))
        log_probs = torch.log_softmax(logits, dim=2).cpu()
        steps = torch.full((len(idx),), log_probs.shape[0], dtype=torch.long)
        loss_each = nn.functional.ctc_loss(log_probs, targets, steps, lengths, blank=rm.BLANK, reduction="none")
        w = weights[idx]
        loss = (loss_each / lengths.clamp(min=1) * w).sum() / w.sum()
        opt.zero_grad()
        loss.backward()  # type: ignore[no-untyped-call]
        opt.step()
        total += float(loss.detach()) * len(idx)
        count += len(idx)
    return total / count


def evaluate(
    model: nn.Module,
    crops: list[np.ndarray],
    texts: list[str],
    device: str,
    batch_size: int,
) -> tuple[float, list[torch.Tensor], list[str]]:
    """Return the character error rate, the CPU logits per batch and the decoded texts, without augmentation."""
    model.eval()
    logits_batches, preds = [], []
    with torch.no_grad():
        for start in range(0, len(texts), batch_size):
            idx = list(range(start, min(start + batch_size, len(texts))))
            x, _, _ = make_batch(crops, texts, idx, None)
            logits = model(x.to(device)).cpu()
            logits_batches.append(logits)
            preds += rm.greedy_decode(logits)
    return char_error_rate(preds, texts), logits_batches, preds


def train(  # noqa: PLR0913 - one run's inputs, passed explicitly
    cfg: dict[str, Any],
    seed: int,
    train_cells: list[dict[str, Any]],
    val_cells: list[dict[str, Any]],
    crops_dir: Path,
    device: str,
) -> tuple[nn.Module, dict[str, Any]]:
    """Train with early stopping on validation character error rate; return the best model and its run record."""
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    m, t = cfg["model"], cfg["train"]
    model = rm.CRNN(tuple(m["cnn_channels"]), m["lstm_hidden"], m["lstm_layers"]).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=t["lr"])
    train_crops, val_crops = (
        load_crops(train_cells, crops_dir),
        load_crops(val_cells, crops_dir),
    )
    val_texts = [c["text"] for c in val_cells]
    best_cer, best_epoch, best_state, history = (
        float("inf"),
        0,
        copy.deepcopy(model.state_dict()),
        [],
    )
    for epoch in range(1, t["max_epochs"] + 1):
        loss = run_epoch(model, opt, train_crops, train_cells, rng, device, t["batch_size"])
        cer, _, _ = evaluate(model, val_crops, val_texts, device, t["batch_size"])
        history.append({"epoch": epoch, "train_loss": round(loss, 6), "val_cer": round(cer, 6)})
        if cer < best_cer:
            best_cer, best_epoch, best_state = (
                cer,
                epoch,
                copy.deepcopy(model.state_dict()),
            )
        elif epoch - best_epoch >= t["early_stop_patience"]:
            break
    model.load_state_dict(best_state)
    _, logits_batches, _ = evaluate(model, val_crops, val_texts, device, t["batch_size"])
    texts_batches = [val_texts[i : i + t["batch_size"]] for i in range(0, len(val_texts), t["batch_size"])]
    temperature = fit_temperature(logits_batches, texts_batches)
    record = {
        "seed": seed,
        "device": device,
        "epochs_run": len(history),
        "best_epoch": best_epoch,
        "best_val_cer": round(best_cer, 6),
        "temperature": temperature,
        "params": sum(p.numel() for p in model.parameters()),
        "history": history,
    }
    return model, record


def main(argv: list[str]) -> int:
    """CLI: [config_yaml seed out_dir device [drop_a1]]; trains one run and writes weights.pt and card.json."""
    args = argv or DEFAULT_ARGS
    cfg_path, seed_s, out_s, device = args[:RUN_ARGS]
    drop_a1 = len(args) > RUN_ARGS and args[RUN_ARGS] == "drop_a1"
    cfg = yaml.safe_load(Path(cfg_path).read_text(encoding="utf-8"))
    index_path, split_path = (
        Path("data/cells/index.jsonl"),
        Path("data/eval/page_split.json"),
    )
    index = [json.loads(line) for line in index_path.read_text(encoding="utf-8").splitlines()]
    pages = json.loads(split_path.read_text(encoding="utf-8"))["pages"]
    set_cells: dict[str, set[str]] = {}
    for name in rd.SET_FILES:
        ids: set[str] = set()
        for line in Path(f"data/eval/{name}.jsonl").read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            ids.update(rec["cell_ids"] if "cell_ids" in rec else [rec["cell_id"]])
        set_cells[name] = ids
    train_cells = rd.load_cells(index, pages, set_cells, "train", drop_a1=drop_a1)
    val_cells = rd.load_cells(index, pages, set_cells, "validation")
    started = time.time()
    model, record = train(cfg, int(seed_s), train_cells, val_cells, Path("data/cells/crops"), device)
    out = Path(out_s)
    out.mkdir(parents=True, exist_ok=True)
    weights = out / "weights.pt"
    torch.save(model.state_dict(), weights)
    record.update(
        {
            "drop_a1": drop_a1,
            "train_cells": len(train_cells),
            "val_cells": len(val_cells),
            "train_ids_sha256": hashlib.sha256("\n".join(c["cell_id"] for c in train_cells).encode()).hexdigest(),
            "val_ids_sha256": hashlib.sha256("\n".join(c["cell_id"] for c in val_cells).encode()).hexdigest(),
            "index_sha256": hashlib.sha256(index_path.read_bytes()).hexdigest(),
            "split_sha256": hashlib.sha256(split_path.read_bytes()).hexdigest(),
            "crops_sha256": hashlib.sha256(Path("data/cells/crops.sha256").read_bytes()).hexdigest(),
            "config_sha256": hashlib.sha256(Path(cfg_path).read_bytes()).hexdigest(),
            "weights_sha256": hashlib.sha256(weights.read_bytes()).hexdigest(),
            "weights_bytes": weights.stat().st_size,
            "torch": torch.__version__,
            "python": platform.python_version(),
            "wall_seconds": round(time.time() - started, 1),
        }
    )
    (out / "card.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    summary = {k: record[k] for k in ("seed", "best_epoch", "best_val_cer", "temperature")}
    print(json.dumps(summary))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## Known pitfalls
- The CTC loss is computed on the CPU (`.cpu()` on the log-probabilities) so the run works on the Apple GPU too.
- `copy.deepcopy` of the state dict both before the loop and at each new best: without it the "best" weights change
  as training goes on.
- `cer < best_cer` is strict: an equal rate is not an improvement.
- `loss.backward()` keeps its `# type: ignore[no-untyped-call]` comment, and the two `# noqa: PLR0913` comments and
  the print's `# noqa: T201 - one result line` comment stay as written.

## How to work
- Small targeted edits with the edit tool; never rewrite the whole file. Run commands from the current folder;
  don't `cd`. Keep your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/reader_train.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only edit `src/reader_train.py`; no other file, inside or outside the repo. Change nothing already in it except the import block.
  Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/reader_train.py && .venv/bin/python -m ruff check src/reader_train.py tests/test_reader_train_loop.py && .venv/bin/python -m mypy src/reader_train.py && .venv/bin/python -m pytest -q tests/test_reader_train_loop.py tests/test_reader_train_parts.py tests/test_src_hygiene.py`
