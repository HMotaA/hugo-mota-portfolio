"""M2 T-205: retrain the POC's segment-and-classify SVM digit reader on train pages and read every scored cell.

Judge-written baseline for docs/prereg-reader.md. The reader itself is the POC's own code, imported unchanged from
`extraction/records/ref_digit_reader.py` (byte-identical to Portafolio-Ideas, see extraction/SOURCE.md); it is fitted
with its own settings (RBF, C=10, gamma='scale'; no grid) on the s44 crops of the train pages, the same crops the
network trains on, and reads the cells `scripts/m2_predict.py` reads.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from src import reader_data as rd

ROOT = Path(__file__).resolve().parents[1]
READER_FILE = ROOT / "extraction" / "records" / "ref_digit_reader.py"


def load_module(name: str, path: Path) -> Any:  # noqa: ANN401 - a module object
    """Return the module in a file that is not part of the src package."""
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_reader() -> Any:  # noqa: ANN401 - a module object
    """Return the POC's digit-reader module, loaded from its file."""
    return load_module("ref_digit_reader", READER_FILE)


def gray(path: Path) -> np.ndarray:
    """Return the crop as a grey uint8 array."""
    return np.asarray(Image.open(path).convert("L"), dtype=np.uint8)


def fit(reader: Any, cells: list[dict[str, Any]], crops_dir: Path) -> tuple[Any, dict[str, Any]]:  # noqa: ANN401
    """Fit the SVM on the train cells; return the model and a record (cells, digit samples, seconds)."""
    images = [gray(crops_dir / c["crop"]) for c in cells]
    values = np.array([int(c["text"].replace(",", "")) for c in cells], dtype=np.int64)
    started = time.time()
    x, y = reader.build_training(images, values)
    model = reader.train(x, y)
    record = {"train_cells": len(cells), "digit_samples": len(y), "fit_seconds": round(time.time() - started, 1)}
    return model, record


def read(reader: Any, model: Any, cells: list[dict[str, str]], crops_dir: Path) -> list[dict[str, Any]]:  # noqa: ANN401
    """Return one reading per cell: the integer read, or None, and its printed text."""
    rows = []
    for c in cells:
        value = reader.read_cell(model, gray(crops_dir / c["crop"]))
        rows.append(
            {"cell_id": c["cell_id"], "text": rd.label_text(value) if value is not None else "", "value": value}
        )
    return rows


def main(argv: list[str]) -> int:
    """CLI: [out_dir]; fits on train pages and writes preds.jsonl and card.json (default models/reader/svm)."""
    cells_to_read = load_module("m2_predict", ROOT / "scripts" / "m2_predict.py").cells_to_read
    out = Path(argv[0]) if argv else ROOT / "models" / "reader" / "svm"
    index = [json.loads(x) for x in (ROOT / "data/cells/index.jsonl").read_text(encoding="utf-8").splitlines()]
    pages = json.loads((ROOT / "data/eval/page_split.json").read_text(encoding="utf-8"))["pages"]
    set_cells: dict[str, set[str]] = {}
    for name in rd.SET_FILES:
        ids: set[str] = set()
        for line in (ROOT / f"data/eval/{name}.jsonl").read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            ids.update(rec["cell_ids"] if "cell_ids" in rec else [rec["cell_id"]])
        set_cells[name] = ids
    crops_dir = ROOT / "data" / "cells" / "crops"
    reader = load_reader()
    model, record = fit(reader, rd.load_cells(index, pages, set_cells, "train"), crops_dir)
    rows = read(reader, model, cells_to_read(), crops_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "preds.jsonl").write_text("".join(json.dumps(r, allow_nan=False) + "\n" for r in rows), encoding="utf-8")
    report_text = json.dumps({**record, "read_cells": len(rows)}, indent=2, allow_nan=False)
    (out / "card.json").write_text(report_text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
