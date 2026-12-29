"""Pick the cells the reader network may train on, and turn them into targets and inputs (M2 T-202, brief B-059)."""

from __future__ import annotations

import hashlib
import io
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageFilter

from src.cli import arguments

ALPHABET = "0123456789,"
HEIGHT, WIDTH = 32, 160
IMAGE_NDIM = 2
WEIGHTS = {"verificado": 1.0, "verificado A1": 1.0, "verificado A4": 1.0}
SET_FILES = ("representative", "hard_set", "columns_test", "columns_validation")
BLUR_SIGMA = (0.0, 1.2)
INK_BLEED = 0.3
TILT_DEGREES = 2.0
JPEG_QUALITY = (40, 95)
EDGE_CUT_PX = 4
MIN_KEEP_PX = 8
DEFAULT_ARGS = ["data/cells/index.jsonl", "data/eval/page_split.json", "data/eval"]


def label_text(value: int) -> str:
    """Return the printed form of a cell value: digits with a comma every three digits."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"value must be a non-negative int, got {value!r}")
    return f"{value:,}"


def encode(text: str) -> list[int]:
    """Return the CTC targets of a label: ALPHABET position plus one (0 is the blank)."""
    targets: list[int] = []
    for ch in text:
        if ch not in ALPHABET:
            raise ValueError(f"character {ch!r} is not in the alphabet")
        targets.append(ALPHABET.index(ch) + 1)
    return targets


def prepare(gray: np.ndarray) -> np.ndarray:
    """Return a HEIGHT x WIDTH float32 array in [0, 1]: the crop resized to HEIGHT rows, right-aligned on white."""
    if gray.ndim != IMAGE_NDIM or gray.shape[0] == 0 or gray.shape[1] == 0:
        raise ValueError(f"crop must be a non-empty 2-D array, got shape {gray.shape}")
    h, w = gray.shape
    new_w = max(1, min(WIDTH, round(w * HEIGHT / h)))
    img = Image.fromarray(gray.astype(np.uint8), mode="L").resize((new_w, HEIGHT), Image.Resampling.BILINEAR)
    out = np.ones((HEIGHT, WIDTH), dtype=np.float32)
    out[:, WIDTH - new_w :] = np.asarray(img, dtype=np.float32) / 255.0
    return out


def augment(gray: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Return a uint8 copy of the crop with seeded blur, ink bleed, tilt, JPEG loss and edge cuts (training only)."""
    if gray.ndim != IMAGE_NDIM or gray.shape[0] == 0 or gray.shape[1] == 0:
        raise ValueError(f"crop must be a non-empty 2-D array, got shape {gray.shape}")
    sigma = float(rng.uniform(BLUR_SIGMA[0], BLUR_SIGMA[1]))
    bleed = bool(rng.random() < INK_BLEED)
    angle = float(rng.uniform(-TILT_DEGREES, TILT_DEGREES))
    quality = int(rng.integers(JPEG_QUALITY[0], JPEG_QUALITY[1] + 1))
    left = int(rng.integers(0, EDGE_CUT_PX + 1))
    right = int(rng.integers(0, EDGE_CUT_PX + 1))
    img = Image.fromarray(gray.astype(np.uint8), mode="L")
    if sigma > 0:
        img = img.filter(ImageFilter.GaussianBlur(radius=sigma))
    if bleed:
        img = img.filter(ImageFilter.MinFilter(3))
    img = img.rotate(angle, resample=Image.Resampling.BILINEAR, expand=False, fillcolor=255)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    out = np.asarray(Image.open(buf).convert("L"), dtype=np.uint8)
    if out.shape[1] - left - right >= MIN_KEEP_PX:
        out = out[:, left : out.shape[1] - right]
    return out.copy()


def load_set_cells(eval_dir: Path) -> dict[str, set[str]]:
    """Return the cell ids of every evaluation set (SET_FILES), one JSON Lines file each, of cells or of columns."""
    out: dict[str, set[str]] = {}
    for name in SET_FILES:
        records = map(json.loads, (eval_dir / f"{name}.jsonl").read_text(encoding="utf-8").splitlines())
        out[name] = {i for rec in records for i in (rec["cell_ids"] if "cell_ids" in rec else [rec["cell_id"]])}
    return out


def refuse_evaluation_pages(
    page_of: dict[str, Any], pages: dict[str, str], set_cells: dict[str, set[str]], split: str
) -> None:
    """Raise if a page of this split holds a cell of an evaluation set that the split must not see."""
    guarded = SET_FILES if split == "train" else ("representative", "hard_set", "columns_test")
    for name in guarded:
        for cell_id in sorted(set_cells.get(name, set())):
            # str(None) == "None" is not a page key, so missing ids fail the check and are ignored.
            if pages.get(str(page_of.get(cell_id))) == split:
                raise ValueError(f"page {page_of[cell_id]} holds {name} cell {cell_id} and is a {split} page")


def trainable(row: dict[str, Any]) -> str | None:
    """Return the WEIGHTS key of a verified cell with a box and a value, else None; raise on an unknown status."""
    if row["box"] is None or row["value"] is None or not str(row["estado"]).startswith("verificado"):
        return None
    key = str(row["estado"]).split(":")[0]
    if key not in WEIGHTS:
        raise ValueError(f"unknown estado {row['estado']!r} for {row['cell_id']}")
    return key


def load_cells(
    index: list[dict[str, Any]],
    pages: dict[str, str],
    set_cells: dict[str, set[str]],
    split: str,
    drop_a1: bool = False,
) -> list[dict[str, Any]]:
    """Return the trainable cells of one split, sorted by cell id; raise if any evaluation page sits in it."""
    if split not in ("train", "validation"):
        raise ValueError(f"split must be 'train' or 'validation', got {split!r}")
    refuse_evaluation_pages({row["cell_id"]: row["page"] for row in index}, pages, set_cells, split)
    out: list[dict[str, Any]] = []
    for row in index:
        key = trainable(row)
        if pages.get(str(row["page"])) != split or key is None or (drop_a1 and key == "verificado A1"):
            continue
        name = hashlib.sha256(row["cell_id"].encode("utf-8")).hexdigest()[:20]
        out.append(
            {
                "cell_id": row["cell_id"],
                "page": row["page"],
                "crop": f"s44/p{row['page']:03d}/{name}.png",
                "text": label_text(row["value"]),
                "weight": WEIGHTS[key],
            }
        )
    return sorted(out, key=lambda c: c["cell_id"])


def main(argv: list[str]) -> int:
    """CLI: [index_jsonl page_split_json eval_dir]; prints cell counts and id hashes per split."""
    given = arguments(argv or DEFAULT_ARGS, "index_path split_path eval_dir")
    index_path, split_path, eval_dir = (Path(a) for a in given)
    index = [json.loads(line) for line in index_path.read_text(encoding="utf-8").splitlines()]
    pages = json.loads(split_path.read_text(encoding="utf-8"))["pages"]
    set_cells = load_set_cells(eval_dir)
    result: dict[str, Any] = {}
    for split in ("train", "validation"):
        cells = load_cells(index, pages, set_cells, split)
        joined = "\n".join(c["cell_id"] for c in cells).encode("utf-8")
        result[split] = len(cells)
        result[f"{split}_sha256"] = hashlib.sha256(joined).hexdigest()
    print(json.dumps(result))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
