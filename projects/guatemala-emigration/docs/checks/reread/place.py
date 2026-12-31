"""Find where a cell and its row's name are printed, from the whole table on the page (RULE-4.md, section 3).

The boxes of the index sit a digit to one side in some rows, and are twice as high as a row in others. So here a box
only says roughly where a block of rows stands. The column comes from the ink: in rows that show as many printed numbers as
the table has columns, the numbers are counted from the left. The row comes from a plane through the boxes of normal
height, and is then moved to the line of ink closest to it. No value is used.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

INK = 130  # darker than this is print
GAP, ROW = 0.007, 0.0112  # widest gap inside a number, and the height of a row, as shares of the page
NORMAL = 1.1 * ROW  # a box higher than this covers two rows
FULL = 0.0042  # a line of print at least this high is not a fragment
MARGIN = 0.02
TILE = 14  # points of the page at scale 8: more than twice the stroke of a digit
NEAR = 0.012  # a printed number this close to its column's middle belongs to the column
Box = list[float]


@dataclass
class Block:
    """One department's part of one table on one page."""

    columns: list[str]
    level: np.ndarray  # height of a row: a + b * row number + c * place across + d * row number * place across
    middles: np.ndarray  # middle of each column at the block's own mid height
    lean: float  # how far a column moves across per unit of height
    height: float  # the block's mid height
    counted: int  # rows that showed as many numbers as there are columns
    rows: int
    left: float  # left edge of the first number
    moved: dict[int, float] = field(default_factory=dict)  # how far the print of a row is from the plane

    def down(self, fila: int, across: float) -> float:
        """Return the expected middle of a row at this place."""
        return float(self.level @ [1, fila, across, fila * across]) + self.moved.get(fila, 0.0)

    def across(self, column: str, down: float) -> float:
        """Return the expected middle of a column at this height."""
        return float(self.middles[self.columns.index(column)] + self.lean * (down - self.height))


def runs(dark: np.ndarray, gap: int, least: int) -> list[tuple[int, int]]:
    """Return the stretches of True, joined over gaps of up to gap, that are at least least long."""
    at = np.flatnonzero(dark)
    if not len(at):
        return []
    parts = np.split(at, np.flatnonzero(np.diff(at) > gap) + 1)
    return [(int(p[0]), int(p[-1])) for p in parts if p[-1] - p[0] + 1 >= least]


def level_of(box: np.ndarray, fila: np.ndarray) -> np.ndarray:
    """Fit the heights of a block's rows by least squares, twice: the second time without boxes that are far off."""
    x, y = (box[:, 0] + box[:, 2]) / 2, (box[:, 1] + box[:, 3]) / 2
    good = box[:, 3] - box[:, 1] < NORMAL
    base = np.column_stack([np.ones(len(x)), fila, x, fila * x])
    fit = np.zeros(4)
    for _ in range(3):
        fit = np.linalg.lstsq(base[good], y[good], rcond=None)[0]
        good = (box[:, 3] - box[:, 1] < NORMAL) & (np.abs(y - base @ fit) < ROW / 3)
    return fit


def numbers(
    ink: np.ndarray, block_level: np.ndarray, fila: int, left: float, right: float, moved: float = 0.0
) -> list[tuple[float, float]]:
    """Return the left and right edges of the numbers printed in a row, following its tilt."""
    h, w = ink.shape
    xs = np.arange(int(left * w), int(right * w))
    middle = (block_level[0] + block_level[1] * fila + (block_level[2] + block_level[3] * fila) * xs / w + moved) * h
    half = int(0.0024 * h)
    rows = middle.astype(int)[None, :] + np.arange(-half, half + 1)[:, None]
    dark = ink[np.clip(rows, 0, h - 1), xs[None, :]].sum(axis=0) >= 2
    return [((xs[0] + a) / w, (xs[0] + b) / w) for a, b in runs(dark, int(GAP * w), int(0.0008 * w))]


def block_of(ink: np.ndarray, cells: pd.DataFrame) -> Block:
    """Work out a block from the boxes of its cells and the ink of the page."""
    box, fila = np.array(cells["box"].to_list()), cells["fila"].to_numpy()
    level = level_of(box, fila)
    order = cells.assign(x=(box[:, 0] + box[:, 2]) / 2).groupby("variable")["x"].median().sort_values()
    columns, rough = list(order.index), order.to_numpy()
    step = np.diff(rough).min() if len(rough) > 1 else 0.05
    left, right = float(box[:, 0].min()) - 0.012, min(float(box[:, 2].max()) + 0.02, 0.999)
    seen = []
    filas = sorted(set(fila))
    for f in filas:
        found = numbers(ink, level, f, left, right)
        if len(found) == len(columns):
            seen.append([f, *[(a + b) / 2 for a, b in found]])
    height = float(np.mean([level @ [1, f, 0.5, f * 0.5] for f in filas]))
    if len(seen) >= max(3, len(filas) // 4):
        table = np.array(seen)
        middles = np.median(table[:, 1:], axis=0)
        off = (table[:, 1:] - middles).mean(axis=1)
        tall = np.array([level @ [1, f, 0.5, f * 0.5] for f in table[:, 0]]) - height
        lean = float((off @ tall) / (tall @ tall)) if len(seen) > 3 and tall @ tall > 0 else 0.0
        middles = np.median(table[:, 1:] - lean * tall[:, None], axis=0)
    else:
        middles, lean = rough, 0.0
        seen = []
    if len(middles) > 1 and np.abs(middles - rough).max() > 0.6 * max(step, 0.03):
        seen = []
    return Block(columns, level, middles, lean, height, len(seen), len(filas), left)


def blocks_of(ink: np.ndarray, cells: pd.DataFrame) -> dict[tuple[str, str], Block]:
    """Return the blocks of a page; one whose columns could not be counted takes those of the nearest counted block."""
    blocks = {key: block_of(ink, part) for key, part in cells.groupby(["cuadro", "departamento"])}
    for (table, _), block in blocks.items():
        like = [b for (t, _), b in blocks.items() if t == table and b.counted and b.columns == block.columns]
        if not block.counted and like:
            near = min(like, key=lambda b: abs(b.height - block.height))
            block.middles, block.lean = near.middles + near.lean * (block.height - near.height), near.lean
    wide = [b for b in blocks.values() if len(b.columns) > 1]
    for key, part in cells.groupby(["cuadro", "departamento"]):
        block = blocks[key]
        if len(block.columns) == 1 and wide:  # one column does not show the tilt of its rows: take the neighbour's
            near = min(wide, key=lambda b: abs(b.height - block.height))
            tilt = near.level[2] + near.level[3] * (near.rows - 1) / 2
            x, y = float(block.middles[0]), np.array([(b[1] + b[3]) / 2 for b in part["box"]])
            slope, start = np.polyfit(part["fila"].to_numpy(), y - tilt * x, 1)
            block.level = np.array([start, slope, tilt, 0.0])
    for (table, dept), block in blocks.items():
        here = cells[(cells["cuadro"] == table) & (cells["departamento"] == dept)]
        for fila in sorted(set(here["fila"])):
            off = []
            for column in block.columns:
                down = block.down(fila, 0.5)
                x = block.across(column, down)
                line = on_the_line(ink, x - 0.012, x + 0.012, block.down(fila, x))
                if line and line[1] - line[0] > FULL:
                    off.append((line[0] + line[1]) / 2 - block.down(fila, x))
            if len(off) >= 3:
                block.moved[fila] = float(np.median(off))
    return blocks


def on_the_line(ink: np.ndarray, x0: float, x1: float, down: float) -> tuple[float, float] | None:
    """Return the top and bottom of the line of print closest to this height between two edges."""
    h, w = ink.shape
    top = int((down - 0.9 * ROW) * h)
    band = ink[top : int((down + 0.9 * ROW) * h), int(x0 * w) : int(x1 * w) + 1]
    dark = band.sum(axis=1) >= 2
    lines = runs(dark, 3, int(0.003 * h)) or runs(dark, 3, 4)  # a printed dash is a thin line
    if not lines:
        return None
    best = min(lines, key=lambda r: abs((r[0] + r[1]) / 2 + top - down * h))
    return (top + best[0]) / h, (top + best[1]) / h


def cell_place(ink: np.ndarray, block: Block, fila: int, column: str) -> tuple[Box, Box, bool]:
    """Return left, middle height and right of a number and of its row's name, and whether the number's ink was found."""
    x = block.across(column, block.down(fila, 0.5))
    x = block.across(column, block.down(fila, x))
    moved = block.moved.get(fila, 0.0)
    found = numbers(ink, block.level, fila, x - 0.04, min(x + 0.04, 0.999), moved)
    near = [r for r in found if abs((r[0] + r[1]) / 2 - x) < NEAR and r[1] - r[0] < 0.06]
    a, b = min(near, key=lambda r: abs((r[0] + r[1]) / 2 - x)) if near else (x - 0.014, x + 0.014)
    start = MARGIN  # the names stand first on the page; some tables have columns before the index's first one
    words = [r for r in numbers(ink, block.level, fila, start, block.left, moved) if r[1] - r[0] > 0.004]
    first, last = words[0] if words else (start, block.left)
    for r in words[1:]:
        if r[0] - last > 0.02:
            break
        last = r[1]
    out = []
    for left, right in ((a, b), (first, last)):
        down = block.down(fila, (left + right) / 2)
        line = on_the_line(ink, left, right, down)
        whole = line is not None and line[1] - line[0] > FULL
        out.append([left, (line[0] + line[1]) / 2 if whole and line else down, right])
    return out[0], out[1], bool(near)


def ink_of(page: Image.Image) -> np.ndarray:
    """Return where a grey page is dark, without its solid areas: no print fills nine tiles, the publisher's logo does."""
    grey = np.asarray(page)
    ink = grey < INK
    rows, columns = ink.shape[0] // TILE, ink.shape[1] // TILE
    tiles = (grey < 205)[: rows * TILE, : columns * TILE].reshape(rows, TILE, columns, TILE).mean(axis=(1, 3)) > 0.95
    steps = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
    solid = np.pad(tiles, 3)
    solid = np.all([np.roll(solid, step, (0, 1)) for step in steps], axis=0)  # the middle of nine dark tiles
    for _ in range(2):
        solid = np.any([np.roll(solid, step, (0, 1)) for step in steps], axis=0)
    around = solid[3:-3, 3:-3]
    out = ink.copy()
    out[: rows * TILE, : columns * TILE] &= ~around.repeat(TILE, 0).repeat(TILE, 1)
    return out


def all_cells() -> pd.DataFrame:
    """Return the cells of the index, without their values, with whether a value is published."""
    lines = Path("data/cells/index.jsonl").read_text(encoding="utf-8").splitlines()
    cells = pd.DataFrame([json.loads(line) for line in lines])
    return cells.assign(published=cells["value"].notna()).drop(columns="value")
