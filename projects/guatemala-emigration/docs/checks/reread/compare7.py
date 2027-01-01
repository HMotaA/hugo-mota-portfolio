"""Hold round seven's readings of the sharp part of page 89 against the published values (RULE-7.md).

Run from the project folder:
  python docs/checks/reread/compare7.py questions   again7.csv: the second looks; nothing is compared
  python docs/checks/reread/compare7.py results     cells7.csv and summary7.json
Reads sample7.csv and readings7/first_X.tsv, second_X.tsv (slot, name, reading of reader X). It stops when an answer is
missing or a file of readings is not committed.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

import compare2 as two
import compare5 as five
import compare6 as six
import pandas as pd

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings7"
KINDS = ("confirmed", "looks wrong", "unsettled")


def row_sum(row: pd.Series, total: int) -> str:
    """Return whether a row's ten parts, and its own total, are the population printed in table D1."""
    if row.isna().any():
        return "not made"
    return "adds" if row.drop(six.TOTAL).sum() == row[six.TOTAL] == total else "breaks"


def verdict(number: str, ours: int, row: str, column: str) -> str:
    """Return the outcome of a cell (RULE-7.md, section 4)."""
    if number == "?":
        return "unsettled"
    if number != str(ours):
        return "looks wrong"
    return "confirmed" if "breaks" not in (row, column) and "adds" in (row, column) else "unsettled"


def decide(cells: pd.DataFrame, long: pd.DataFrame, departments: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return the cells of the round with their sums and outcomes, and the counts."""
    a3 = long[long["cuadro"] == "A3"]
    truth = pd.Series(a3["valor"].to_numpy(), index=two.one.with_ids(a3))
    cells = cells.assign(ours=cells["cell_id"].map(truth).astype(int))
    held, new = cells[cells["role"] == "control"], cells[cells["role"] == "new"].copy()
    known = held[held["number"] != "?"].astype({"number": int})
    changed = [six.planted(v, c) for v, c in zip(known["ours"], known["cell_id"], strict=True)]
    missed, misread = int((known["number"] == changed).sum()), int((known["number"] != known["ours"]).sum())
    passed = missed <= 1 and misread <= 1

    values = truth.copy()
    read = new[new["number"] != "?"]
    values[read["cell_id"]] = read["number"].astype(int).to_numpy()
    grid = a3.assign(valor=values.to_numpy()).pivot_table(
        index=["departamento", "fila"], columns="variable", values="valor", aggfunc="first", dropna=False
    )
    of_d1 = (long["cuadro"] == "D1") & (long["variable"] == six.D1_TOTAL)
    d1 = long[of_d1].set_index(["departamento", "fila"])["valor"]
    printed = departments[departments["cuadro"] == "A3"].set_index(["departamento", "variable"])["valor"]
    rows, columns = [], []
    for cell in new["cell_id"]:
        _, dept, fila, variable = cell.split("|")
        rows.append(row_sum(grid.loc[(dept, int(fila))], d1[dept, int(fila)]))
        columns.append("adds" if grid.loc[dept][variable].sum() == printed[dept, variable] else "breaks")
    new["row_total"], new["column_total"] = rows, columns
    each = zip(new["number"], new["ours"], rows, columns, strict=True)
    new["outcome"] = [verdict(*v) for v in each]
    if not passed:
        new.loc[new["outcome"] == "confirmed", "outcome"] = "unsettled"
    sure = new[new["outcome"] == "confirmed"]
    counts = {
        "cells": len(new),
        "outcomes": {k: int((new["outcome"] == k).sum()) for k in KINDS},
        "confirmed_by_row": int((sure["row_total"] == "adds").sum()),
        "confirmed_by_column_alone": int((sure["row_total"] == "not made").sum()),
        "controls": {"cells": len(held), "agreed": len(known), "misread": misread},
        "planted": {"caught": len(known) - missed, "missed": missed, "not_read": len(held) - len(known)},
        "passed": passed,
    }
    return new, counts


def outcome() -> tuple[pd.DataFrame, dict]:
    """Return the table and the counts from the files in git."""
    first = six.look(pd.read_csv(HERE / "sample7.csv"), "first", READINGS)
    second = six.look(pd.read_csv(HERE / "again7.csv"), "second", READINGS)
    names = five.published().drop_duplicates(["cuadro", "departamento", "fila"])
    departments = pd.read_csv(six.DATA / "censo2002_departamentos_formato_largo.csv")
    new, counts = decide(six.agreed(first, second, names), pd.read_csv(two.one.LONG), departments)
    for name, part in (("first_look", first), ("second_look", second)):
        counts[name] = {"read": len(part), "asked": int((part["reading"] == "?").sum())}
    table = new.rename(columns={"A": "reader_a", "B": "reader_b"})
    return table[["cell_id", "outcome", "reader_a", "reader_b", "ours", "row_total", "column_total"]], counts


def main(argv: list[str]) -> int:
    """CLI: questions, or results."""
    if argv == ["questions"]:
        asked = six.questions(six.look(pd.read_csv(HERE / "sample7.csv"), "first", READINGS))
        asked.to_csv(HERE / "again7.csv", index=False, lineterminator="\n")
        print(asked.groupby("reader").size().to_dict(), "second looks, half of them cells without a doubt")
        return 0
    if not two.committed(sorted(READINGS.glob("*.tsv"))):
        print("commit the readings first (RULE-7.md, section 3)")
        return 1
    table, counts = outcome()
    table.to_csv(HERE / "cells7.csv", index=False, lineterminator="\n")
    (HERE / "summary7.json").write_text(json.dumps(counts, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(counts, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
