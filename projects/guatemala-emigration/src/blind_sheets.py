"""Blind-read sheets for the Claude reader (M1 T-110, judge-written; project skill `blind-read`).

A sheet is one PNG of up to 24 numbered crops (4 columns x 6 rows), with no page, row, column, value or cell id on it.
Its key (number -> cell id, decoy flag) is written outside the repo, by default to ~/gtm-private/sheet-keys/.
Sheets per set: hard, representative, columns_test, columns_validation (a column cell that is also representative is
read on its representative sheet only). Each set's decoy pool (data/eval/decoys.jsonl) is dealt round-robin over its
sheets, so every sheet carries about 10% decoys; the crops on a sheet are then shuffled. Seed:
numpy SeedSequence(20261218), one child per set in the order above (a run setting fixed in the T-110 run plan, not a
prereg rule).
"""

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from src.cli import arguments

SHEET_SEED = 20261218
BATCH = 24
GRID_COLS, GRID_ROWS = 4, 6
TILE_W, TILE_H, LABEL_W, GAP = 420, 120, 56, 8
MAX_UPSCALE = 3.0
SETS = ("hard", "representative", "columns_test", "columns_validation")
DEFAULT_KEYS = Path.home() / "gtm-private" / "sheet-keys"


def plan_sheets(cells: list[str], decoys: list[str], rng: np.random.Generator, batch: int = BATCH) -> list[list[str]]:
    """Return sheets of cell ids: decoys dealt round-robin, cells filling the rest in order, each sheet shuffled."""
    total = len(cells) + len(decoys)
    if total == 0:
        return []
    n = math.ceil(total / batch)
    sheets: list[list[str]] = [[] for _ in range(n)]
    for i, d in enumerate(decoys):
        sheets[i % n].append(d)
    it = iter(cells)
    for s in sheets:
        s.extend(x for _, x in zip(range(batch - len(s)), it, strict=False))
    # n = ceil(total / batch) sheets always hold every cell: no leftover is possible
    return [[str(x) for x in rng.permutation(s)] for s in sheets]


def tile(crop: Image.Image, number: int, font: ImageFont.ImageFont | ImageFont.FreeTypeFont) -> Image.Image:
    """Return one sheet tile: the number on the left, the crop scaled to fit (at most x3) on white at the right."""
    out = Image.new("L", (TILE_W, TILE_H), 255)
    draw = ImageDraw.Draw(out)
    draw.rectangle((0, 0, TILE_W - 1, TILE_H - 1), outline=160)
    draw.text((10, TILE_H // 2), f"{number}", fill=0, font=font, anchor="lm")
    room_w, room_h = TILE_W - LABEL_W - 10, TILE_H - 10
    scale = min(MAX_UPSCALE, room_w / crop.width, room_h / crop.height)
    im = crop.convert("L").resize(
        (max(1, round(crop.width * scale)), max(1, round(crop.height * scale))), Image.Resampling.BICUBIC
    )
    out.paste(im, (TILE_W - 5 - im.width, (TILE_H - im.height) // 2))
    return out


def render(crops: list[Path], out: Path) -> str:
    """Write a sheet PNG of the crops numbered 1..n in reading order (row by row); return its SHA-256."""
    font = ImageFont.load_default(size=34)
    sheet = Image.new("L", (GRID_COLS * (TILE_W + GAP) + GAP, GRID_ROWS * (TILE_H + GAP) + GAP), 255)
    for i, path in enumerate(crops):
        r, c = divmod(i, GRID_COLS)
        sheet.paste(tile(Image.open(path), i + 1, font), (GAP + c * (TILE_W + GAP), GAP + r * (TILE_H + GAP)))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, format="PNG")
    return hashlib.sha256(out.read_bytes()).hexdigest()


def set_members(eval_dir: Path) -> dict[str, tuple[list[str], list[str]]]:
    """Return set name -> (sorted cell ids, sorted decoy ids); column cells already representative are left out."""

    def ids(name: str, field: str = "cell_id") -> list[str]:
        return [json.loads(x)[field] for x in (eval_dir / name).read_text(encoding="utf-8").splitlines()]

    rep = set(ids("representative.jsonl"))
    decoys: dict[str, list[str]] = {s: [] for s in SETS}
    for line in (eval_dir / "decoys.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        decoys[row["set"]].append(row["cell_id"])
    cols = {p: {i for c in ids(f"columns_{p}.jsonl", "cell_ids") for i in c} for p in ("test", "validation")}
    cells = {
        "hard": set(ids("hard_set.jsonl")),
        "representative": rep,
        "columns_test": cols["test"] - rep,
        "columns_validation": cols["validation"] - rep,
    }
    return {s: (sorted(cells[s]), sorted(decoys[s])) for s in SETS}


def make(eval_dir: Path, crops_dir: Path, sheets_dir: Path, keys_dir: Path) -> list[dict[str, Any]]:
    """Write every sheet and its key; return one manifest row per sheet (name, set, n, decoys, sheet SHA-256)."""
    crop_of = {}
    for line in (eval_dir / "read_list.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        crop_of[row["cell_id"]] = crops_dir / row["crop"]
    streams = np.random.SeedSequence(SHEET_SEED).spawn(len(SETS))
    manifest = []
    keys_dir.mkdir(parents=True, exist_ok=True)
    for (name, (cells, decoys)), seq in zip(set_members(eval_dir).items(), streams, strict=True):
        decoy_set = set(decoys)
        for k, sheet in enumerate(plan_sheets(cells, decoys, np.random.default_rng(seq)), start=1):
            stem = f"{name}-{k:03d}"
            digest = render([crop_of[c] for c in sheet], sheets_dir / f"{stem}.png")
            key = {str(i + 1): {"cell_id": c, "decoy": c in decoy_set} for i, c in enumerate(sheet)}
            (keys_dir / f"{stem}.key.json").write_text(
                json.dumps(key, ensure_ascii=False, indent=1, allow_nan=False), encoding="utf-8"
            )
            n_decoys = sum(c in decoy_set for c in sheet)
            manifest.append({"sheet": stem, "set": name, "n": len(sheet), "decoys": n_decoys, "sha256": digest})
    return manifest


def main(argv: list[str]) -> int:
    """CLI `make [eval_dir crops_dir sheets_dir keys_dir]`: writes sheets, keys and data/eval/sheets.jsonl."""
    if argv[:1] != ["make"]:
        raise SystemExit("usage: python -m src.blind_sheets make [eval_dir crops_dir sheets_dir keys_dir]")
    defaults = ["data/eval", "data/cells/crops", "data/eval/sheets", str(DEFAULT_KEYS)]
    given = arguments(argv[1:] or defaults, "eval_dir crops_dir sheets_dir keys_dir")
    eval_dir, crops_dir, sheets_dir, keys_dir = (Path(a) for a in given)
    manifest = make(eval_dir, crops_dir, sheets_dir, keys_dir)
    (eval_dir / "sheets.jsonl").write_text(
        "".join(json.dumps(m, allow_nan=False) + "\n" for m in manifest), encoding="utf-8"
    )
    counts = {s: sum(m["set"] == s for m in manifest) for s in SETS}
    print(json.dumps({"sheets": len(manifest), "by_set": counts, "decoys": sum(m["decoys"] for m in manifest)}))  # noqa: T201
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
