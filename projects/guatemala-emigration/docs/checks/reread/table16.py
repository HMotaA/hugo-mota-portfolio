"""Read table 16 again, the input of the baseline of finding 1 (RULE.md, amendment 2).

Run from the project folder:
  python docs/checks/reread/table16.py sheets PDF OUT_DIR   the blind sheets and table16_sample.csv; no value is opened
  python docs/checks/reread/table16.py results              table16_summary.json: readings against values, and
                                                            how large an error would move the 3.45 points
Only cells of the 18 development departments are cut from the scan.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import random

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy.stats import beta

sys.path.insert(0, ".")
from src import predict_base as pb
from src.dataset import DEPT_CODES

HERE = Path("docs/checks/reread")
SEED, PLANTED = 20261229, 12
SET_ASIDE = set(json.loads(Path("config/test_departments.json").read_text(encoding="utf-8"))["test_departments"])
# Middle of each printed name on pages 29 and 203 of the scan, as a share of its height (macOS Vision).
NAMES = {
    "Guatemala": (0.4288, 0.2652),
    "Sacatepéquez": (0.4593, 0.3264),
    "Chimaltenango": (0.4746, 0.3569),
    "Escuintla": (0.4898, 0.3866),
    "Santa Rosa": (0.5044, 0.4172),
    "Sololá": (0.5203, 0.4484),
    "Totonicapán": (0.5356, 0.4774),
    "Quetzaltenango": (0.5502, 0.5080),
    "Retalhuleu": (0.5800, 0.5684),
    "Huehuetenango": (0.6112, 0.6294),
    "Quiché": (0.6243, 0.6606),
    "Alta Verapaz": (0.6562, 0.7216),
    "Petén": (0.6708, 0.7514),
    "Izabal": (0.6860, 0.7820),
    "Zacapa": (0.7014, 0.8132),
    "Chiquimula": (0.7158, 0.8445),
    "Jalapa": (0.7310, 0.8750),
    "Jutiapa": (0.7456, 0.9048),
}
# item: page, left and right edge, how far the row has risen there
ITEMS = {
    "pct_total": (29, 0.292, 0.345, 0.0010),
    "pct_urbana": (29, 0.372, 0.428, 0.0015),
    "pct_rural": (29, 0.455, 0.511, 0.0018),
    "total_hogares": (203, 0.208, 0.282, 0.0010),
}
NAME_X = {29: (0.165, 0.265), 203: (0.120, 0.205)}
HALF_ROW = 0.0068
SHARES = ["pct_total", "pct_urbana", "pct_rural"]
MOVES = {"0.05": 0.05, "0.5": 0.5}  # points of the baseline's error; 0.5 is the study's smallest gain that counts
SLOT_W, SLOT_H, COLS, ROWS = 780, 92, 2, 14


def sample() -> pd.DataFrame:
    """Return the 72 cells and the 12 shown again, in their shuffled reading order."""
    cells = [(d, item) for d in NAMES for item in ITEMS]
    rng = random.Random(SEED)  # noqa: S311 - a seeded draw, not a secret
    rows = [(*c, "all") for c in cells] + [(*c, "planted") for c in rng.sample(cells, PLANTED)]
    rng.shuffle(rows)
    out = pd.DataFrame(rows, columns=["departamento", "item", "stratum"])
    out.insert(0, "slot", range(1, len(out) + 1))
    return out


def piece(page: Image.Image, x: tuple[float, float], middle: float, width: int) -> Image.Image:
    """Return one printed row between two edges, scaled to its place on the sheet."""
    w, h = page.size
    box = (int(x[0] * w), int((middle - HALF_ROW) * h), int(x[1] * w), int((middle + HALF_ROW) * h))
    out = page.crop(box)
    k = min(width / out.width, (SLOT_H - 6) / out.height)
    return out.resize((int(out.width * k), int(out.height * k)), Image.Resampling.LANCZOS)


def sheets(pdf_path: str, folder: Path) -> None:
    """Write the sample and its sheets."""
    import pypdfium2 as pdfium  # Mac only: the tests on GitHub load this file without it

    pdf = pdfium.PdfDocument(pdf_path)
    pages = {p: pdf[p - 1].render(scale=8, grayscale=True).to_pil() for p in NAME_X}
    drawn, per, font = sample(), COLS * ROWS, ImageFont.load_default(22)
    drawn.to_csv(HERE / "table16_sample.csv", index=False, lineterminator="\n")
    folder.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(drawn), per):
        out = Image.new("L", (SLOT_W * COLS, SLOT_H * ROWS), 255)
        pen = ImageDraw.Draw(out)
        for i, c in enumerate(drawn.iloc[start : start + per].itertuples()):
            x, y = (i % COLS) * SLOT_W, (i // COLS) * SLOT_H
            page, left, right, rise = ITEMS[str(c.item)]
            middle = NAMES[str(c.departamento)][page != 29]
            pen.rectangle((x, y, x + SLOT_W - 1, y + SLOT_H - 1), outline=150)
            pen.text((x + 5, y + 32), str(c.slot), fill=0, font=font)
            out.paste(piece(pages[page], NAME_X[page], middle, 380), (x + 60, y + 3))
            out.paste(piece(pages[page], (left, right), middle - rise, 320), (x + 450, y + 3))
        out.save(folder / f"t16_{start // per + 1}.png")


def published() -> pd.DataFrame:
    """Return today's 72 values, one row per development department, with the rate the study uses."""
    folder = Path("data/ine2002")
    t16 = pd.read_csv(next(folder.glob("cuadro_16_*.csv"))).set_index("departamento").loc[list(NAMES)]
    c2 = pd.read_csv(folder / "cuadro_C2_departamentos.csv").set_index("departamento")["total_hogares"]
    return t16[[*SHARES, "tasa_hogares_con_emigrante_pct"]].assign(total_hogares=c2)


def one_digit(value: str) -> list[str]:
    """Return every number that differs from this one in exactly one digit."""
    return [
        value[:i] + new + value[i + 1 :]
        for i, old in enumerate(value)
        if old.isdigit()
        for new in "0123456789"
        if new != old
    ]


def printed(value: float, item: str) -> str:
    """Return a value as the report prints it, without the thousands comma."""
    return f"{value:.1f}" if item in SHARES else str(int(value))


def reading() -> dict[str, float | int | bool]:
    """Return what the blind readings say about today's values."""
    ours = published()
    cells = pd.read_csv(HERE / "table16_sample.csv").merge(
        pd.read_csv(HERE / "table16_readings.tsv", sep="\t", dtype={"reading": str}), on="slot", validate="one_to_one"
    )
    now = [printed(float(ours.at[d, i]), i) for d, i in zip(cells["departamento"], cells["item"], strict=True)]
    agrees = (cells["reading"] == now) & (cells["name"] == cells["departamento"])
    rng = random.Random(SEED + 1)  # noqa: S311 - a seeded draw, not a secret
    changed = pd.Series([rng.choice(one_digit(v)) for v in now])
    first, again = cells["stratum"] == "all", cells["stratum"] == "planted"
    key = ["departamento", "item"]
    pairs = cells[again].merge(cells[first], on=key, validate="one_to_one")
    c2 = pd.read_csv("data/ine2002/cuadro_C2_municipios.csv").groupby("departamento")["total_hogares"].sum()
    wrong = int((~agrees[first]).sum())
    total = int(first.sum())
    return {
        "cells": total,
        "differ": wrong,
        "high": round(1.0 if wrong == total else float(beta.ppf(0.975, wrong + 1, total - wrong)), 7),
        "read_twice": len(pairs),
        "read_twice_the_same": int((pairs["reading_x"] == pairs["reading_y"]).sum()),
        "planted_caught": int((cells["reading"] != changed)[again].sum()),
        "rows_with_total_between_parts": int(sum(between(ours.loc[d], ours.at[d, "pct_total"]) for d in ours.index)),
        "households_equal_municipal_sum": int((c2[list(NAMES)] == ours["total_hogares"]).sum()),
    }


def between(row: pd.Series, share: float) -> bool:
    """Return whether a total share lies between its urban and its rural share."""
    return bool(min(row["pct_urbana"], row["pct_rural"]) <= share <= max(row["pct_urbana"], row["pct_rural"]))


def baseline(data: pd.DataFrame, rates: dict[int, float]) -> float:
    """Return the baseline's mean absolute error in points, each department predicted without itself."""
    x = pd.DataFrame({"y": data["hogares_emig_2008_2018"], "n": data["hogares"]})
    x[pb.EARLIER] = data["departamento"].map(rates)
    missed = []
    for dept in rates:
        held = data["departamento"] == dept
        te = x[held]
        missed.append(100 * np.abs(pb.model_b(x[~held], te)["pred"].to_numpy() - (te["y"] / te["n"]).to_numpy()))
    return float(np.concatenate(missed).mean())


def matters() -> dict[str, object]:
    """Return how far the baseline's error moves when one department's share is misread, over the 18 departments."""
    data, ours = pd.read_csv("data/derived/dataset_dev.csv"), published()
    code = {d: int(DEPT_CODES[d]) for d in ours.index}
    rates = {code[d]: float(ours.at[d, "tasa_hogares_con_emigrante_pct"]) for d in ours.index}
    if data.groupby("departamento")[pb.EARLIER].first().to_dict() != rates:
        raise ValueError("the study's earlier rates are not those of table 16")
    base = baseline(data, rates)

    def moved(dept: str, share: float) -> float:
        """Change of the error when this share is read in place of ours; the rate is proportional to the share."""
        old = float(ours.at[dept, "pct_total"])
        return baseline(data, rates | {code[dept]: rates[code[dept]] * share / old}) - base

    last, digit, unseen, point = [], [], [], []
    smallest: dict[str, list[float]] = {name: [] for name in MOVES}
    for dept, row in ours.iterrows():
        d, share = str(dept), float(row["pct_total"])
        last += [moved(d, share + step) for step in (-0.1, 0.1)]
        misread = [float(v) for v in one_digit(printed(share, "pct_total")) if float(v) > 0]
        changes = [moved(d, v) for v in misread]
        digit += changes
        unseen += [c for c, v in zip(changes, misread, strict=True) if between(row, v)]
        point.append(moved(d, 10 * share))
        left = dict(MOVES)
        for tenths in range(1, 1000):
            both = [v for v in (share - tenths / 10, share + tenths / 10) if 0.05 < v < 100]
            size = max((abs(moved(d, v)) for v in both), default=0.0)
            for name in [k for k, limit in left.items() if size >= limit]:
                smallest[name].append(tenths / 10)
                del left[name]
            if not left:
                break

    def widest(changes: list[float]) -> dict[str, float | int]:
        return {"tried": len(changes), "lowest": round(min(changes), 4), "highest": round(max(changes), 4)}

    return {
        "baseline_error": round(base, 6),
        "last_digit": widest(last),
        "one_digit": widest(digit) | {"at_least_0.5": sum(abs(c) >= MOVES["0.5"] for c in digit)},
        "one_digit_total_still_between_parts": widest(unseen)
        | {"at_least_0.5": sum(abs(c) >= MOVES["0.5"] for c in unseen)},
        "lost_decimal_point": widest(point),
        "smallest_error_in_a_share": {
            name: {"departments_that_can": len(found), "points": min(found, default=None)}
            for name, found in smallest.items()
        },
    }


if __name__ == "__main__":
    if sys.argv[1] == "sheets":
        sheets(sys.argv[2], Path(sys.argv[3]))
    else:
        found = {"reading": reading(), "matters": matters()}
        (HERE / "table16_summary.json").write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(found, indent=2))
