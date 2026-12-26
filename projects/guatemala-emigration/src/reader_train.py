"""Train the reader network on train pages, stop early on validation pages and fit its temperature (M2 T-204)."""

from __future__ import annotations

import copy
import hashlib
import json
import math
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
from src.cli import arguments

TEMPERATURES = [round(0.5 + 0.05 * i, 2) for i in range(91)]
MIN_PROB = 1e-300
DEFAULT_ARGS = ["config/reader.yaml", "1", "models/reader/seed1", "mps"]
RUN_ARGS = 4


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


def finite(value: Any) -> Any:  # noqa: ANN401 - any JSON value
    """Return the value with each NaN or infinity as None, so a run that diverged still leaves its card."""
    if isinstance(value, dict):
        return {k: finite(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [finite(v) for v in value]
    return None if isinstance(value, float) and not math.isfinite(value) else value


def main(argv: list[str]) -> int:
    """CLI: [config_yaml seed out_dir device [drop_a1]]; trains one run and writes weights.pt and card.json."""
    args = argv or DEFAULT_ARGS
    drop_a1 = len(args) == RUN_ARGS + 1 and args[RUN_ARGS] == "drop_a1"
    cfg_path, seed_s, out_s, device = arguments(args[:-1] if drop_a1 else args, "config_yaml seed out_dir device")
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
    (out / "card.json").write_text(json.dumps(finite(record), indent=2, allow_nan=False) + "\n", encoding="utf-8")
    summary = {k: record[k] for k in ("seed", "best_epoch", "best_val_cer", "temperature")}
    print(json.dumps(summary))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
