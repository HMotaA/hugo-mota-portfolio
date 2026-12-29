"""Cell crops of the 2002 report (M1 T-104, brief B-057)."""

import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from src.cli import arguments

H_ROWS, W_COLS = 64, 150
RIGHT_MARGIN = 0.004
DEFAULT_ARGS = ["data/cells/index.jsonl", "data/work/mh/png", "data/work/mh/png44", "data/cells/crops"]


def crop_box(box: list[float]) -> tuple[float, float, float, float]:
    """Return the box widened to the right by RIGHT_MARGIN page widths (at most 1.0)."""
    return box[0], box[1], min(1.0, box[2] + RIGHT_MARGIN), box[3]


def crop_22(im: Image.Image, b: tuple[float, float, float, float]) -> np.ndarray:
    """Return the 64x150 uint8 crop, right-aligned and centred vertically on white (export_cells.crop)."""
    w_px, h_px = im.size
    c = np.asarray(im.crop((int(b[0] * w_px), int(b[1] * h_px), int(b[2] * w_px), int(b[3] * h_px))).convert("L"))
    out = np.full((H_ROWS, W_COLS), 255, np.uint8)
    h, w = min(c.shape[0], H_ROWS), min(c.shape[1], W_COLS)
    top = (H_ROWS - h) // 2
    out[top : top + h, W_COLS - w :] = c[:h, c.shape[1] - w :]
    return out


def crop_44(im: Image.Image, b: tuple[float, float, float, float]) -> np.ndarray:
    """Return the plain grey crop of the box from the 4.4-scale page, unscaled."""
    w_px, h_px = im.size
    return np.asarray(im.crop((int(b[0] * w_px), int(b[1] * h_px), int(b[2] * w_px), int(b[3] * h_px))).convert("L"))


def crop_name(cell_id: str) -> str:
    """Return the crop's file stem: the first 20 hex digits of the SHA-256 of the UTF-8 cell id."""
    return hashlib.sha256(cell_id.encode("utf-8")).hexdigest()[:20]


def main(argv: list[str]) -> int:
    """CLI: [index_jsonl png22_dir png44_dir out_dir]; writes s22/ and s44/ PNG crops and crops.sha256."""
    given = arguments(argv or DEFAULT_ARGS, "index png22 png44 out")
    index, png22, png44, out = (Path(a) for a in given)
    by_page: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for line in index.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["box"] is not None:
            by_page[row["page"]].append(row)
    hashes = []
    for page in sorted(by_page):
        im22 = Image.open(png22 / f"p{page:03d}.png")
        im44 = Image.open(png44 / f"p{page:03d}.png")
        for row in by_page[page]:
            b = crop_box(row["box"])
            for scale, arr in (("s22", crop_22(im22, b)), ("s44", crop_44(im44, b))):
                rel = f"{scale}/p{page:03d}/{crop_name(row['cell_id'])}.png"
                path = out / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(arr).save(path, format="PNG")
                hashes.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {rel}")
    hashes.sort(key=lambda h: h.split("  ", 1)[1])
    (out.parent / "crops.sha256").write_text("\n".join(hashes) + "\n", encoding="utf-8")
    print(json.dumps({"cells": sum(len(v) for v in by_page.values()), "files": len(hashes)}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
