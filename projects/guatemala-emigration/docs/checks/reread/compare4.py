"""Compare round four's readings with the published values, wave by wave (RULE-4.md).

Run from the project folder:
  python docs/checks/reread/compare4.py questions WAVE   again4_WAVE.csv: the slots marked ?; no published value is opened
  python docs/checks/reread/compare4.py results WAVE     settle4_WAVE.csv: slots to look at again; summary4.json over
                                                         waves 1 to WAVE
Reads sample4.csv.gz, readings4/batch_NNN.tsv, readings4/again_WAVE.tsv and verdicts4.csv, in the form compare2.py uses.
It stops when a batch of a wave is missing or a file of readings is not committed.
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
READINGS = HERE / "readings4"
CELLS = 44431  # the cells of round four
NO_ROW_SUM = r"C1\||C2\|.*\|actividad_economica_|B4\|.*\|cuarto_exclusivo_cocinar"  # nine columns in no row sum


def slots_of(sample: pd.DataFrame, readings: pd.DataFrame, again: pd.DataFrame | None) -> pd.DataFrame:
    """Return the slots of whole waves with their readings; a missing batch stops the run."""
    missing = sorted(set(sample["batch"]) - set(readings["batch"]))
    if missing:
        raise ValueError(f"batches not read: {missing[:5]}")
    return two.joined(sample, readings[readings["batch"].isin(sample["batch"])], again)


def once(name: str) -> str:
    """Return a name that our file holds twice in a row, as in "Mixco Mixco", once."""
    words = str(name).split()
    half = len(words) // 2
    return " ".join(words[:half]) if half and words[:half] == words[half:] else str(name)


def summary(cells: pd.DataFrame, verdicts: dict[str, str]) -> dict[str, object]:
    """Return the counts of the waves read, the readers' tests, and a bound, or the count when every cell is read."""
    found = [verdicts.get(c, "unsettled") for c in two.odd_cells(cells)]
    new, plants = cells[cells["role"] == "new"], cells[cells["role"] == "planted"]
    pairs = cells[cells["role"] == "repeat"].merge(new, on="cell_id", validate="many_to_one")
    if (pairs["reader_x"] == pairs["reader_y"]).any():
        raise ValueError("one reader read both halves of a pair of batches")
    caught = int((~plants["agrees"] & (plants["reading"] != "?")).sum())
    unlike = int((pairs["reading_x"] != pairs["reading_y"]).sum())
    passed = len(plants) - caught <= len(plants) // two.PLANTS_PER_MISS
    out: dict[str, object] = {
        "waves": int(cells["wave"].max()),
        "readers": int(cells["reader"].nunique()),
        "cells": CELLS,
        "read": len(new),
        "differ": len(found),
        **{v: found.count(v) for v in ("published_wrong", "reader_wrong", "unsettled")},
        "in_no_row_sum": {
            "read": int(new["cell_id"].str.match(NO_ROW_SUM).sum()),
            "differ": int(pd.Series(two.odd_cells(cells), dtype=str).str.match(NO_ROW_SUM).sum()),
        },
        "asked": int(cells["asked"].sum()),
        "planted": {
            "read": len(plants),
            "caught": caught,
            "low": round(two.one.clopper_pearson(caught, len(plants))[0], 7),
            "passed": passed,
        },
        "read_twice": {
            "cells": len(pairs),
            "unlike": unlike,
            "high": round(two.one.clopper_pearson(unlike, len(pairs))[1], 7),
        },
    }
    if passed and len(new) < CELLS:
        most = two.most_wrong(CELLS, len(new), len(found) - found.count("reader_wrong"), 0.025)
        out["bound"] = {"at_most_wrong": most, "high": round(most / CELLS, 7)}
    return out


def main(argv: list[str]) -> int:
    """CLI: questions WAVE, or results WAVE."""
    wave = int(argv[1])
    sample, readings = pd.read_csv(HERE / "sample4.csv.gz"), two.load_readings(READINGS)
    if argv[0] == "questions":
        slots = slots_of(sample[sample["wave"] == wave], readings, None)
        file = HERE / f"again4_{wave}.csv"
        slots.loc[slots["asked"], ["batch", "slot"]].to_csv(file, index=False, lineterminator="\n")
        print(int(slots["asked"].sum()), "slots to look at again")
        return 0
    if not two.committed(sorted(READINGS.glob("*.tsv"))):
        print("commit the readings first (RULE-4.md, section 4)")
        return 1
    looks = [READINGS / f"again_{w}.tsv" for w in range(1, wave + 1)]
    again = [pd.read_csv(f, sep="\t", dtype={"name": str, "reading": str}) for f in looks if f.exists()]
    slots = slots_of(sample[sample["wave"] <= wave], readings, pd.concat(again) if again else None)
    if slots.loc[slots["asked"], "wave"].nunique() > len(again):
        print("the slots marked ? come first: compare4.py questions")
        return 1
    long = pd.read_csv(two.one.LONG, usecols=[*two.one.KEY, "municipio_ocr", "valor"])
    long = long[long["valor"].notna()]
    long["municipio_ocr"] = long["municipio_ocr"].map(once)
    file = HERE / "verdicts4.csv"
    verdicts = dict(pd.read_csv(file)[["cell_id", "verdict"]].to_numpy()) if file.exists() else {}
    cells = two.compared(slots, long)
    listed = two.to_settle(cells[cells["wave"] == wave])
    listed.to_csv(HERE / f"settle4_{wave}.csv", index=False, lineterminator="\n")
    result = summary(cells, verdicts)
    (HERE / "summary4.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
