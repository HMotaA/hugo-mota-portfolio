"""M2 T-206: read cells with one trained reader network and write its readings (judge-written runner).

Reads every cell of M1's read list (representative, hard, column sets and decoys; s44 and page-89 crops) and every
verified boxed cell on test pages (for calibration), with the weights and temperature in a run folder's card.
Writes `<run>/preds.jsonl` (cell id, text, value, probability at the card's temperature and at 1.0) and
`<run>/speed.json` (seconds per 1,000 cells on the device used). Labels are never read here.

Usage: python scripts/m2_predict.py <run_dir> [device]
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import reader_data as rd  # noqa: E402 - after the path insert
from src import reader_model as rm  # noqa: E402

BATCH = 512


def cells_to_read() -> list[dict[str, str]]:
    """Return [{cell_id, crop}] for the read list plus every verified boxed test-page cell, each cell once."""
    out: dict[str, str] = {}
    for line in (ROOT / "data/eval/read_list.jsonl").read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        out[rec["cell_id"]] = rec["crop"]
    pages = json.loads((ROOT / "data/eval/page_split.json").read_text(encoding="utf-8"))["pages"]
    for line in (ROOT / "data/cells/index.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if pages.get(str(row["page"])) != "test" or row["box"] is None:
            continue
        if not str(row["estado"]).startswith("verificado") or row["cell_id"] in out:
            continue
        name = hashlib.sha256(row["cell_id"].encode("utf-8")).hexdigest()[:20]
        out[row["cell_id"]] = f"s44/p{row['page']:03d}/{name}.png"
    return [{"cell_id": c, "crop": p} for c, p in sorted(out.items())]


def load_model(run: Path, device: str) -> tuple[rm.CRNN, dict[str, Any]]:
    """Return the network with the run's weights (eval mode, on the device) and the run's card."""
    card = json.loads((run / "card.json").read_text(encoding="utf-8"))
    weights = run / "weights.pt"
    if hashlib.sha256(weights.read_bytes()).hexdigest() != card["weights_sha256"]:
        raise ValueError(f"{weights} does not match its card's hash")
    cfg = yaml.safe_load((ROOT / "config/reader.yaml").read_text(encoding="utf-8"))["model"]
    model = rm.CRNN(tuple(cfg["cnn_channels"]), cfg["lstm_hidden"], cfg["lstm_layers"])
    model.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
    return model.to(device).eval(), card


def read_all(
    model: rm.CRNN, cells: list[dict[str, str]], temperature: float, device: str
) -> tuple[list[dict[str, Any]], float]:
    """Return one reading per cell and the network's seconds per 1,000 cells (crop loading excluded)."""
    crops_dir = ROOT / "data/cells/crops"
    rows: list[dict[str, Any]] = []
    net_seconds = 0.0
    for start in range(0, len(cells), BATCH):
        part = cells[start : start + BATCH]
        x = torch.from_numpy(
            np.stack([rd.prepare(np.asarray(Image.open(crops_dir / c["crop"]).convert("L"))) for c in part])
        ).unsqueeze(1)
        t0 = time.perf_counter()
        with torch.no_grad():
            logits = model(x.to(device)).cpu()
        texts = rm.greedy_decode(logits)
        net_seconds += time.perf_counter() - t0
        probs = rm.sequence_prob(logits, texts, temperature)
        probs1 = rm.sequence_prob(logits, texts, 1.0)
        for c, t, p, p1 in zip(part, texts, probs, probs1, strict=True):
            rows.append({"cell_id": c["cell_id"], "text": t, "value": rm.text_value(t), "prob": p, "prob_t1": p1})
    return rows, net_seconds / len(cells) * 1000


def main(argv: list[str]) -> int:
    """CLI: <run_dir> [device]; writes preds.jsonl and speed.json in the run folder."""
    run = Path(argv[0])
    device = argv[1] if len(argv) > 1 else "mps"
    model, card = load_model(run, device)
    cells = cells_to_read()
    rows, per_1000 = read_all(model, cells, float(card["temperature"]), device)
    (run / "preds.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    speed = {"device": device, "cells": len(cells), "seconds_per_1000": round(per_1000, 4)}
    if device != "cpu":
        cpu_model, _ = load_model(run, "cpu")
        _, cpu_per_1000 = read_all(cpu_model, cells[:2500], float(card["temperature"]), "cpu")
        speed["cpu_seconds_per_1000"] = round(cpu_per_1000, 4)
    (run / "speed.json").write_text(json.dumps(speed, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"run": str(run), **speed}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
