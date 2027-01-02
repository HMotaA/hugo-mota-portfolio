"""Compare round five's readings with the published values (RULE-5.md).

Run from the project folder:
  python docs/checks/reread/compare5.py questions   again5.csv: the cells to look at again; no published value is opened
  python docs/checks/reread/compare5.py results     summary5.json, and the cells that differ from ours on the screen
Reads sample5.csv, readings5/batch_NNN.tsv, readings5/third_X.tsv (slot, name, reading of reader X) and verdicts5.csv.
It stops when a batch is missing or a file of readings is not committed.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

import compare2 as two
import compare4 as four
import pandas as pd

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings5"
SEED = 20270105
KINDS = ("published_wrong", "reader_wrong", "unsettled")
# Sums whose parts are all read in this round: the total's column, and the columns that make it up.
SUMS = {
    "A3": ("poblacion_locales_particulares", None),  # None: every other column of the table
    "B3": ("disponen_servicio", ["exclusivo_total", "compartido_total"]),
}


def slots_read() -> pd.DataFrame:
    """Return the slots with their readings; a missing batch stops the run."""
    return four.slots_of(pd.read_csv(HERE / "sample5.csv"), two.load_readings(READINGS).drop(columns="reader"), None)


def questions(slots: pd.DataFrame) -> pd.DataFrame:
    """Return the cells with a ? or two different numbers, mixed with as many others, for the reader who saw neither.

    A cell with two ? goes to one of its first two readers as well (RULE-5.md, Amendment 2).
    """
    new = slots[slots["role"] == "new"]
    by = new.groupby("cell_id").agg(
        numbers=("reading", "nunique"),
        asked=("asked", "sum"),
        seen=("reader", lambda r: "".join(sorted(r))),
    )
    by["reader"] = by["seen"].map({"AB": "C", "BC": "A", "AC": "B"})
    by["once_more"] = by["seen"].map({"AB": "A", "BC": "B", "AC": "C"}).where(by["asked"] == 2)
    odd = (by["numbers"] > 1) | (by["asked"] > 0)
    out = []
    for reader in "ABC":
        calm = by.index[~odd & (by["reader"] == reader)].to_series()
        wanted = by.index[(odd & (by["reader"] == reader)) | (by["once_more"] == reader)].to_series()
        mixed = pd.concat([wanted, calm.sample(len(wanted), random_state=SEED)]).sample(frac=1, random_state=SEED)
        out.append(pd.DataFrame({"reader": reader, "slot": range(1, len(mixed) + 1), "cell_id": list(mixed)}))
    return pd.concat(out, ignore_index=True)


def third_looks(asked: pd.DataFrame) -> pd.DataFrame:
    """Return the third readings with their cells; a slot without an answer stops the run."""
    parts = []
    for reader, part in asked.groupby("reader"):
        read = pd.read_csv(READINGS / f"third_{reader}.tsv", sep="\t", dtype={"name": str, "reading": str})
        parts.append(part.merge(read, on="slot", how="outer", validate="one_to_one"))
    out = pd.concat(parts, ignore_index=True) if parts else asked.assign(name="", reading="")
    if out.isna().any().any():
        raise ValueError("a third look has no answer")
    return out


def settled(slots: pd.DataFrame, third: pd.DataFrame) -> pd.DataFrame:
    """Return one row per cell: the number that two readings give, or ? when no two agree on one."""
    new = slots.loc[slots["role"] == "new", ["cell_id", "name", "reading"]]
    rows = []
    for cell, part in pd.concat([new, third[["cell_id", "name", "reading"]]]).groupby("cell_id"):
        count = part.loc[part["reading"] != "?", "reading"].value_counts()
        number = str(count.index[0]) if len(count) and count.iloc[0] >= 2 else "?"
        names = part.loc[(part["reading"] == number) & (part["name"] != "?"), "name"]
        rows.append([cell, names.iloc[0] if len(names) else "?", number])
    return pd.DataFrame(rows, columns=["cell_id", "name", "reading"])


def sums(cells: pd.DataFrame) -> dict[str, int]:
    """Count the printed sums that can be made from this round's readings alone, and those that add up."""
    parts = cells["cell_id"].str.split("|", expand=True)
    wide = parts.assign(value=pd.to_numeric(cells["reading"], errors="coerce"))
    made = right = 0
    for table, (total, of) in SUMS.items():
        grid = wide[wide[0] == table].pivot_table(index=[1, 2], columns=3, values="value", aggfunc="first")
        rows = grid[of + [total]].dropna() if of else grid.dropna()
        made += len(rows)
        right += int((rows.drop(columns=total).sum(axis=1) == rows[total]).sum())
    return {"made": made, "add_up": right}


def summary(slots: pd.DataFrame, third: pd.DataFrame, long: pd.DataFrame, verdicts: dict[str, str]) -> dict:
    """Return the counts of round five and the readers' tests."""
    held = two.compared(slots, long)
    cells = two.compared(settled(slots, third).assign(role="new", batch=0, slot=0), long)
    odd = cells[~(cells["agrees"] & cells["name_agrees"])]
    found = [verdicts.get(c, "unsettled") for c in odd["cell_id"]]
    plants, new = held[held["role"] == "planted"], held[held["role"] == "new"]
    pair = new.groupby("cell_id")["reading"]
    truth = new.drop_duplicates("cell_id").set_index("cell_id")["published"].astype(str)
    every = pd.concat([new[["cell_id", "reading"]], third[["cell_id", "reading"]]])
    numbers = every[every["reading"] != "?"]
    caught = int((~plants["agrees"] & (plants["reading"] != "?")).sum())
    return {
        "cells": len(cells),
        "readings": len(new),
        "differ": len(found),
        **{k: found.count(k) for k in KINDS},
        "first_readings": {
            "ours": int(new["agrees"].sum()),
            "asked": int((new["reading"] == "?").sum()),
            "another_number": int((~new["agrees"] & (new["reading"] != "?")).sum()),
            "cells_unlike": int((pair.nunique() > 1).sum()),
        },
        "third_looks": {"read": len(third), "asked": int((third["reading"] == "?").sum())},
        "all_numbers": {
            "read": len(numbers),
            "not_ours": int((numbers["reading"] != numbers["cell_id"].map(truth)).sum()),
        },
        "by_table": {
            table: {"cells": len(part), "unsettled": int((part["reading"] == "?").sum())}
            for table, part in cells.groupby(cells["cell_id"].str[:2])
        },
        "planted": {
            "read": len(plants),
            "caught": caught,
            "read_right": int((plants["reading"] == plants["published"].astype(str)).sum()),
            "low": round(two.one.clopper_pearson(caught, len(plants))[0], 7),
            "passed": len(plants) - caught <= len(plants) // two.PLANTS_PER_MISS,
        },
        "sums": sums(cells),
        "odd_cells": list(odd["cell_id"]),
    }


def published() -> pd.DataFrame:
    """Return the published values, with a name that is held twice in a row once."""
    long = pd.read_csv(two.one.LONG, usecols=[*two.one.KEY, "municipio_ocr", "valor"]).dropna(subset="valor")
    return long.assign(municipio_ocr=long["municipio_ocr"].map(four.once))


def main(argv: list[str]) -> int:
    """CLI: questions, or results."""
    if argv == ["questions"]:
        asked = questions(slots_read())
        asked.to_csv(HERE / "again5.csv", index=False, lineterminator="\n")
        print(asked.groupby("reader").size().to_dict(), "third looks, half of them cells without a doubt")
        return 0
    if not two.committed(sorted(READINGS.glob("*.tsv"))):
        print("commit the readings first (RULE-5.md, section 4)")
        return 1
    file = HERE / "verdicts5.csv"
    verdicts = dict(pd.read_csv(file)[["cell_id", "verdict"]].to_numpy()) if file.exists() else {}
    result = summary(slots_read(), third_looks(pd.read_csv(HERE / "again5.csv")), published(), verdicts)
    (HERE / "summary5.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
