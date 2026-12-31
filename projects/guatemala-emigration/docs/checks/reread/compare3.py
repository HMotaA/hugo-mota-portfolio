"""Compare round three's readings with the published values and count over all three rounds (RULE-3.md).

Run from the project folder:
  python docs/checks/reread/compare3.py questions   again3.csv: the slots marked ?; no published value is opened
  python docs/checks/reread/compare3.py             cells3.csv, summary3.json, and settle3.csv: slots to look at again
Reads sample3.csv, readings3/batch_NNN.tsv, readings3/again.tsv and verdicts3.csv, in the form compare2.py uses, and
round two's own files. It stops when a file of readings is not committed.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

import compare2 as two
import pandas as pd

HERE = Path(__file__).resolve().parent
BATCHES = {2: 40, 3: 104}


def slots_of(number: int) -> pd.DataFrame:
    """Return the slots of a round with their readings; a second look replaces a ?."""
    file = HERE / f"readings{number}/again.tsv"
    again = pd.read_csv(file, sep="\t", dtype={"name": str, "reading": str}) if file.exists() else None
    readings = two.load_readings(HERE / f"readings{number}")
    slots = two.joined(pd.read_csv(HERE / f"sample{number}.csv"), readings, again)
    if again is None and slots["asked"].any():
        raise ValueError(f"round {number}: the slots marked ? come first")
    return slots


def verdicts_of(number: int) -> dict[str, str]:
    """Return the verdicts of a round, by cell."""
    file = HERE / f"verdicts{number}.csv"
    return dict(pd.read_csv(file)[["cell_id", "verdict"]].to_numpy()) if file.exists() else {}


def every_round(second: dict, third: dict) -> dict[str, object]:
    """Return the count over the 15,428 cells; while batches are missing, or if a round fails its bar, a bound."""
    passed = [r for r in (second, third) if r["planted"]["passed"]]
    read = {s: two.FIRST[s] + sum(r[s]["read_now"] for r in passed) for s in two.FIRST}
    wrong = {s: sum(r[s]["published_wrong"] for r in passed) for s in two.FIRST}
    unsure = {s: sum(r[s]["unsettled"] for r in passed) for s in two.FIRST}
    total = sum(two.one.STRATA.values())
    seen = sum(read.values()) + two.one.STRATA["filled"]
    whole = len(passed) == 2 and [second["batches"], third["batches"]] == list(BATCHES.values())
    planted = sum(r["planted"]["read"] for r in (second, third)) + 16  # round one's 16, all caught
    caught = sum(r["planted"]["caught"] for r in (second, third)) + 16
    out: dict[str, object] = {
        "cells": total,
        "read": seen,
        "not_read": total - seen,
        "published_wrong": sum(wrong.values()),
        "unsettled": sum(unsure.values()),
        "read_in_full": whole,
        "planted": {"read": planted, "caught": caught, "low": round(two.one.clopper_pearson(caught, planted)[0], 7)},
    }
    if not whole:
        out["bound"] = two.joint(read, {s: wrong[s] + unsure[s] for s in two.FIRST})
    return out


def main(argv: list[str]) -> int:
    """CLI: nothing, or the word questions."""
    folder = HERE / "readings3"
    if argv == ["questions"]:
        slots = two.joined(pd.read_csv(HERE / "sample3.csv"), two.load_readings(folder), None)
        slots.loc[slots["asked"], ["batch", "slot"]].to_csv(HERE / "again3.csv", index=False, lineterminator="\n")
        print(int(slots["asked"].sum()), "slots to look at again")
        return 0
    if not two.committed([*sorted(folder.glob("*.tsv")), *sorted(two.READINGS.glob("*.tsv"))]):
        print("commit the readings first (RULE-2.md, section 3)")
        return 1
    long = pd.read_csv(two.one.LONG, usecols=[*two.one.KEY, "municipio_ocr", "valor"])
    second = two.summary(two.compared(slots_of(2), long), verdicts_of(2))
    cells = two.compared(slots_of(3), long)
    third = two.summary(cells, verdicts_of(3))
    third = {k: v for k, v in third.items() if k not in ("both_rounds", "this_round_alone")}
    for name in two.FIRST:
        third[name].pop("at_most_wrong")  # a bound means nothing for a round that reads all that is left
    cells.to_csv(HERE / "cells3.csv", index=False, lineterminator="\n")
    two.to_settle(cells).to_csv(HERE / "settle3.csv", index=False, lineterminator="\n")
    result = {"round_three": third, "all_rounds": every_round(second, third)}
    (HERE / "summary3.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
