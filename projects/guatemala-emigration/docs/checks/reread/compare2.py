"""Compare the second round's readings with the published values and give the joint bound (RULE-2.md, sections 4 to 6).

Run from the project folder:
  python docs/checks/reread/compare2.py questions   again2.csv: the slots marked ?; no published value is opened
  python docs/checks/reread/compare2.py             summary2.json, and settle2.csv: the slots to look at again
Reads sample2.csv, readings2/batch_NN.tsv, readings2/again.tsv (batch, slot, name, reading: the second look at a ?) and
verdicts2.csv (cell_id, verdict: published_wrong, reader_wrong or unsettled), the last two when they exist. It stops
when a file of readings is not committed.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import random
import subprocess

import check_batch
import compare as one
import pandas as pd
from scipy.stats import hypergeom

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings2"
SEED = 20261230
FIRST = {"twice": 500, "column": 400}  # cells read in round one, none of them wrong
PLANTS_PER_MISS = 60  # one planted error may be missed for every 60
ALIKE = {"0": "68", "1": "74", "2": "7", "3": "85", "4": "91", "5": "63", "6": "58", "7": "12", "8": "36", "9": "47"}


def most_wrong(size: int, read: int, bad: int, tail: float) -> int:
    """Return the largest number wrong among size that still gives bad or fewer in read with a chance of tail or more."""
    low, high = bad, size - read + bad
    while low < high:
        middle = (low + high + 1) // 2
        if hypergeom.cdf(bad, size, middle, read) >= tail:
            low = middle
        else:
            high = middle - 1
    return low


def joint(read: dict[str, int], bad: dict[str, int], filled: int = 0) -> dict[str, float | int]:
    """Return the 95% upper bound over all inputs; a stratum read in full takes no part of the 5%."""
    open_ = [s for s in FIRST if read[s] < one.STRATA[s]]
    tail = 0.025 / max(len(open_), 1)
    most = filled + sum(most_wrong(one.STRATA[s], read[s], bad[s], tail) if s in open_ else bad[s] for s in FIRST)
    total = sum(one.STRATA.values())
    return {"cells": total, "at_most_wrong": most, "high": round(most / total, 7)}


def planted_value(value: int, rng: random.Random) -> int:
    """Return the value with one digit changed for one that looks like it; the first digit never becomes 0."""
    digits = str(value)
    at = rng.randrange(len(digits))
    new = rng.choice([d for d in ALIKE[digits[at]] if at or d != "0"])
    return int(digits[:at] + new + digits[at + 1 :])


def load_readings(folder: Path) -> pd.DataFrame:
    """Return the slots of every finished batch; a file with a fault of form stops the run."""
    parts = []
    for file in sorted(folder.glob("batch_*.tsv")):
        text = file.read_text(encoding="utf-8")
        found = check_batch.faults(text)
        if found:
            raise ValueError(f"{file.name}: {found[0]}")
        lines = text.rstrip("\n").split("\n")
        part = pd.DataFrame([line.split("\t") for line in lines[2:]], columns=["slot", "name", "reading"])
        part["slot"] = part["slot"].astype(int)
        part.insert(0, "batch", int(file.stem.removeprefix("batch_")))
        parts.append(part.assign(reader=lines[0].removeprefix("# reader ")))
    if not parts:
        raise ValueError("no batch has been read")
    return pd.concat(parts, ignore_index=True)


def joined(sample: pd.DataFrame, readings: pd.DataFrame, again: pd.DataFrame | None) -> pd.DataFrame:
    """Return the sample's slots of the finished batches with their readings; a second look replaces a ?.

    Raises ValueError when the file of second looks lacks a slot marked ?: it would count as unsettled, unread.
    """
    out = sample.merge(readings, on=["batch", "slot"], validate="one_to_one")
    out["asked"] = (out["reading"] == "?") | (out["name"] == "?")
    if again is not None:
        second = again.set_index(["batch", "slot"])
        for i in out.index[out["asked"]]:
            key = (out.at[i, "batch"], out.at[i, "slot"])
            if key not in second.index:
                raise ValueError(f"no second look at batch {key[0]}, slot {key[1]}")
            out.loc[i, ["name", "reading"]] = second.loc[key, ["name", "reading"]].astype(str).to_list()
    return out


def compared(slots: pd.DataFrame, long: pd.DataFrame) -> pd.DataFrame:
    """Return the slots with the value each is held against, and whether name and number agree with it."""
    names = long.drop_duplicates(["cuadro", "departamento", "fila"])
    truth = pd.Series(long["valor"].to_numpy(), index=one.with_ids(long))
    out = slots.copy()
    out["published"] = out["cell_id"].map(truth).astype("int64")
    out["held_against"] = [
        planted_value(int(v), random.Random(f"{SEED}-{b}-{s}")) if role == "planted" else int(v)  # noqa: S311 - a draw
        for v, role, b, s in zip(out["published"], out["role"], out["batch"], out["slot"], strict=True)
    ]
    out["name_agrees"] = [one.closest_row(n, c, names) for n, c in zip(out["name"], out["cell_id"], strict=True)]
    out["agrees"] = out["reading"] == out["held_against"].astype(str)
    return out


def odd_cells(cells: pd.DataFrame) -> list[str]:
    """Return the new cells with a number or a name, in either of their readings, that is not ours."""
    new = set(cells.loc[cells["role"] == "new", "cell_id"])
    real = cells[(cells["role"] != "planted") & cells["cell_id"].isin(new)]
    return sorted(set(real.loc[~(real["agrees"] & real["name_agrees"]), "cell_id"]))


def summary(cells: pd.DataFrame, verdicts: dict[str, str]) -> dict[str, object]:
    """Return the counts of round two, the reader's tests, and the bounds of round two alone and of both rounds."""
    odd = odd_cells(cells)
    new = cells[cells["role"] == "new"].set_index("cell_id")
    out: dict[str, object] = {"batches": int(cells["batch"].nunique()), "readers": int(cells["reader"].nunique())}
    read, bad = {}, {}
    for name in FIRST:
        found = [verdicts.get(c, "unsettled") for c in odd if new.at[c, "stratum"] == name]
        read[name] = int((new["stratum"] == name).sum())
        bad[name] = len(found) - found.count("reader_wrong")
        out[name] = {"cells": one.STRATA[name], "read_first": FIRST[name], "read_now": read[name], "differ": len(found)}
        out[name] |= {v: found.count(v) for v in ("published_wrong", "reader_wrong", "unsettled")}
        out[name] |= {"at_most_wrong": most_wrong(one.STRATA[name], FIRST[name] + read[name], bad[name], 0.025)}
    plants = cells[cells["role"] == "planted"]
    caught = int((~plants["agrees"] & (plants["reading"] != "?")).sum())
    right = int((plants["reading"] == plants["published"].astype(str)).sum())
    passed = len(plants) - caught <= len(plants) // PLANTS_PER_MISS
    out["planted"] = {"read": len(plants), "caught": caught, "read_right": right, "passed": passed}
    pairs = cells[cells["role"] == "repeat"].merge(cells[cells["role"] == "new"], on="cell_id", validate="one_to_one")
    if (pairs["reader_x"] == pairs["reader_y"]).any():
        raise ValueError("one reader read both halves of a pair of batches")
    unlike = int((pairs["reading_x"] != pairs["reading_y"]).sum())
    out["read_twice"] = {"cells": len(pairs), "unlike": unlike}
    if len(pairs):
        out["read_twice"] |= {"high": round(one.clopper_pearson(unlike, len(pairs))[1], 7)}
    out["asked"] = int(cells["asked"].sum())
    if passed:
        out["both_rounds"] = joint({s: FIRST[s] + read[s] for s in FIRST}, bad)
        alone = [s for s in FIRST if read[s] < one.STRATA[s] - FIRST[s]]
        out["this_round_alone"] = {
            "cells": sum(one.STRATA[s] - FIRST[s] for s in FIRST),
            "at_most_wrong": sum(
                most_wrong(one.STRATA[s] - FIRST[s], read[s], bad[s], 0.025 / max(len(alone), 1)) for s in FIRST
            ),
        }
    return out


def to_settle(cells: pd.DataFrame) -> pd.DataFrame:
    """Return the slots of the cells that differ, mixed with as many that agree, so that a second look stays blind."""
    odd = cells[cells["cell_id"].isin(odd_cells(cells)) & (cells["role"] == "new")]
    calm = cells[(cells["role"] == "new") & ~cells["cell_id"].isin(odd["cell_id"])]
    mixed = pd.concat([odd, calm.sample(min(len(odd), len(calm)), random_state=SEED)])
    return mixed.sample(frac=1, random_state=SEED)[["batch", "slot"]]


def committed(paths: list[Path]) -> bool:
    """Return whether git holds every one of these files as it is on disk."""
    names = [str(p) for p in paths]
    known = subprocess.run(["git", "ls-files", "--error-unmatch", *names], cwd=HERE, capture_output=True)  # noqa: S603, S607
    same = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *names], cwd=HERE, capture_output=True)  # noqa: S603, S607
    return known.returncode == 0 and same.returncode == 0


def main(argv: list[str]) -> int:
    """CLI: nothing, or the word questions."""
    sample, readings = pd.read_csv(HERE / "sample2.csv"), load_readings(READINGS)
    file = READINGS / "again.tsv"
    again = pd.read_csv(file, sep="\t", dtype={"name": str, "reading": str}) if file.exists() else None
    if argv == ["questions"]:
        slots = joined(sample, readings, None)
        slots.loc[slots["asked"], ["batch", "slot"]].to_csv(HERE / "again2.csv", index=False, lineterminator="\n")
        print(int(slots["asked"].sum()), "slots to look at again")
        return 0
    if not committed(sorted(READINGS.glob("*.tsv"))):
        print("commit the readings first (RULE-2.md, section 3)")
        return 1
    slots = joined(sample, readings, again)
    if again is None and slots["asked"].any():
        print("the slots marked ? come first: compare2.py questions")
        return 1
    cells = compared(slots, pd.read_csv(one.LONG, usecols=[*one.KEY, "municipio_ocr", "valor"]))
    file = HERE / "verdicts2.csv"
    verdicts = dict(pd.read_csv(file)[["cell_id", "verdict"]].to_numpy()) if file.exists() else {}
    to_settle(cells).to_csv(HERE / "settle2.csv", index=False, lineterminator="\n")
    result = summary(cells, verdicts)
    (HERE / "summary2.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
