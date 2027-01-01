"""Decide which of the 74 empty cells of page 89 can be proposed (RULE-6.md).

Run from the project folder:
  python docs/checks/reread/compare6.py questions   again6.csv: the second looks; nothing is compared
  python docs/checks/reread/compare6.py results     proposals6.csv and summary6.json
Reads sample6.csv and readings6/first_X.tsv, second_X.tsv (slot, name, reading of reader X). It stops when an answer is
missing or a file of readings is not committed.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import random

import compare2 as two
import compare5 as five
import pandas as pd

HERE = Path(__file__).resolve().parent
READINGS, DATA = HERE / "readings6", Path("data/ine2002")
SEED = 20270106
TOTAL, D1_TOTAL = "poblacion_locales_particulares", "poblacion_particulares"  # the same count in tables A3 and D1
LOOKS_LIKE = {
    "0": "68",
    "1": "47",
    "2": "73",
    "3": "85",
    "4": "19",
    "5": "63",
    "6": "58",
    "7": "12",
    "8": "63",
    "9": "48",
}


def look(slots: pd.DataFrame, name: str, folder: Path = READINGS) -> pd.DataFrame:
    """Return the slots of a look with the readers' answers; a slot without a well formed answer stops the run."""
    parts = []
    for reader, part in slots.groupby("reader"):
        read = pd.read_csv(folder / f"{name}_{reader}.tsv", sep="\t", dtype={"name": str, "reading": str})
        if not read["reading"].astype(str).str.fullmatch(r"\?|0|[1-9][0-9]*").all():
            raise ValueError(f"{name}_{reader}: a reading is neither digits nor ?")
        parts.append(part.merge(read, on="slot", how="outer", validate="one_to_one"))
    if not parts:  # no reader had a slot to see
        return slots.assign(name="", reading="")
    out = pd.concat(parts, ignore_index=True)
    if out.isna().any().any():
        raise ValueError(f"{name}: a slot has no answer")
    return out


def questions(first: pd.DataFrame) -> pd.DataFrame:
    """Return each reader's own ? cells, mixed with as many others, in a new order."""
    out = []
    for _, part in first.groupby("reader"):
        asked = part["reading"] == "?"
        calm = part[~asked]
        mixed = pd.concat([part[asked], calm.sample(min(int(asked.sum()), len(calm)), random_state=SEED)])
        mixed = mixed.sample(frac=1, random_state=SEED + 1)
        out.append(mixed[["reader", "cell_id", "role"]].assign(slot=range(1, len(mixed) + 1)))
    return pd.concat(out, ignore_index=True)[["reader", "slot", "cell_id", "role"]]


def agreed(first: pd.DataFrame, second: pd.DataFrame, names: pd.DataFrame) -> pd.DataFrame:
    """Return one row per cell: each reader's number, and the number both give with the right name, or ?."""
    rows = []
    for (cell, role, reader), part in pd.concat([first, second]).groupby(["cell_id", "role", "reader"]):
        numbers = set(part["reading"]) - {"?"}
        told = {n for n in part["name"] if n != "?"}
        right = bool(told) and all(two.one.closest_row(n, cell, names) for n in told)
        rows.append([cell, role, reader, numbers.pop() if len(numbers) == 1 and right else "?"])
    wide = pd.DataFrame(rows, columns=["cell_id", "role", "reader", "number"])
    wide = wide.pivot(index=["cell_id", "role"], columns="reader", values="number").reset_index()
    wide.columns.name = None
    return wide.assign(number=wide["A"].where(wide["A"] == wide["B"], "?"))


def column_test(cells: pd.DataFrame, totals: pd.Series) -> dict[tuple[str, str], str]:
    """Return, for each column of a department, whether its agreed numbers add up to the printed total."""
    out = {}
    for key, part in cells.groupby(["departamento", "variable"]):
        made = (part["number"] != "?").all()
        out[key] = "not made" if not made else "adds" if part["number"].astype(int).sum() == totals[key] else "breaks"
    return out


def row_test(cells: pd.DataFrame, published: pd.Series, totals: pd.Series) -> dict[tuple[str, int], str]:
    """Return, for each row, whether its agreed numbers and its published cells add up to the printed total."""
    out = {}
    for key, part in cells.groupby(["departamento", "fila"]):
        made = (part["number"] != "?").all()
        whole = part["number"].astype(int).sum() + published[key] if made else 0
        out[key] = "not made" if not made else "adds" if whole == totals[key] else "breaks"
    return out


def verdict(number: str, column: str, row: str) -> str:
    """Return what the rule says of a cell (RULE-6.md, section 4)."""
    if number == "?":
        return "not agreed"
    if "breaks" in (column, row):
        return "contradicted"
    if "adds" not in (column, row):
        return "not confirmed"
    return "both totals" if column == row else "column total" if column == "adds" else "row total"


def planted(number: int, cell: str) -> int:
    """Return the number with one digit changed to one that looks like it."""
    rng = random.Random(f"{SEED}-{cell}")  # noqa: S311 - a seeded draw, not a secret
    digits = list(str(number))
    at = rng.randrange(len(digits))
    digits[at] = rng.choice(LOOKS_LIKE[digits[at]])
    return int("".join(digits))


def decide(cells: pd.DataFrame, long: pd.DataFrame, departments: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return the 74 cells with what the rule says of each, and the counts."""
    parts = cells["cell_id"].str.split("|", expand=True)
    cells = cells.assign(departamento=parts[1], fila=parts[2].astype(int), variable=parts[3])
    a3 = long[long["cuadro"] == "A3"]
    columns = departments[departments["cuadro"] == "A3"].set_index(["departamento", "variable"])["valor"].astype(int)
    of_d1 = (long["cuadro"] == "D1") & (long["variable"] == D1_TOTAL)
    rows = long[of_d1].set_index(["departamento", "fila"])["valor"].astype(int)
    inside = a3[a3["variable"] != TOTAL].groupby(["departamento", "fila"])["valor"].sum().astype(int)

    new, held = cells[cells["role"] == "new"].copy(), cells[cells["role"] == "control"].copy()
    column, row = column_test(new, columns), row_test(new, inside, rows)
    new["column_total"] = [column[k] for k in zip(new["departamento"], new["variable"], strict=True)]
    new["row_total"] = [row[k] for k in zip(new["departamento"], new["fila"], strict=True)]
    new["verdict"] = [verdict(*v) for v in zip(new["number"], new["column_total"], new["row_total"], strict=True)]

    truth = pd.Series(a3["valor"].to_numpy(), index=two.one.with_ids(a3))
    held["ours"] = held["cell_id"].map(truth).astype(int)
    held["changed"] = [planted(v, c) for v, c in zip(held["ours"], held["cell_id"], strict=True)]
    known = held[held["number"] != "?"].astype({"number": int})
    wrong = known[known["number"] != known["ours"]]
    missed = int((known["number"] == known["changed"]).sum())
    tests = column_test(held, columns)
    slipped = [k for k in zip(wrong["departamento"], wrong["variable"], strict=True) if tests[k] == "adds"]
    passed = missed <= 1 and len(wrong) <= 1 and not slipped
    new["proposed"] = new["verdict"].str.contains("total") & passed
    names = ["both totals", "row total", "column total", "not confirmed", "contradicted", "not agreed"]
    counts = {
        "cells": len(new),
        "verdicts": {k: int((new["verdict"] == k).sum()) for k in names},
        "column_tests": pd.Series(column).value_counts().sort_index().to_dict(),
        "row_tests": pd.Series(row).value_counts().sort_index().to_dict(),
        "controls": {
            "cells": len(held),
            "agreed": len(known),
            "misread": len(wrong),
            "column_tests": pd.Series(tests).value_counts().sort_index().to_dict(),
        },
        "planted": {"caught": len(known) - missed, "missed": missed, "not_read": len(held) - len(known)},
        "passed": passed,
        "proposed": int(new["proposed"].sum()),
    }
    return new, counts


def earlier(new: pd.DataFrame) -> pd.DataFrame:
    """Return the cells with two earlier readings on record: the author's own by hand, and how many others agree."""
    lines = (DATA / "municipios_celdas_dudosas.jsonl").read_text(encoding="utf-8").splitlines()
    old = {"{cuadro}|{departamento}|{fila}|{variable}".format(**r): r for r in map(json.loads, lines)}
    by_hand, others = [], []
    for cell, number in zip(new["cell_id"], new["number"], strict=True):
        record = old[cell]
        seen = [record.get(k) for k in ("vision", "qwen4", "ojo", "V_inclinacion", "Q_inclinacion", "relectura_ciega")]
        lists = [v if isinstance(v, list) else [v] for v in seen]
        hand = {str(record.get(k)) for k in ("hugo", "hugo_2") if record.get(k) is not None}
        by_hand.append("not read" if number == "?" or not hand else "same" if number in hand else "another")
        others.append(sum(number in map(str, v) for v in lists))
    return new.assign(by_hand=by_hand, other_readings_alike=others)


def outcome() -> tuple[pd.DataFrame, dict]:
    """Return the table and the counts from the files in git."""
    first = look(pd.read_csv(HERE / "sample6.csv"), "first")
    second = look(pd.read_csv(HERE / "again6.csv"), "second")
    long = pd.read_csv(two.one.LONG)
    names = five.published().drop_duplicates(["cuadro", "departamento", "fila"])
    departments = pd.read_csv(DATA / "censo2002_departamentos_formato_largo.csv")
    new, counts = decide(agreed(first, second, names), long, departments)
    new = earlier(new)
    shaky = pd.read_csv(HERE / "verdicts5.csv")["cell_id"].str.rsplit("|", n=1).str[0]
    new["unsettled_cells_in_row"] = new["cell_id"].str.rsplit("|", n=1).str[0].map(shaky.value_counts()).fillna(0)
    new["unsettled_cells_in_row"] = new["unsettled_cells_in_row"].astype(int)
    counts["first_look_asked"] = first[first["reading"] == "?"].groupby("reader").size().to_dict()
    counts["second_look"] = {
        "read": len(second),
        "asked": int((second["reading"] == "?").sum()),
    }
    good = new[new["proposed"]]
    counts["after_the_fact"] = {
        "by_hand": good["by_hand"].value_counts().sort_index().to_dict(),
        "no_other_reading_alike": int((good["other_readings_alike"] == 0).sum()),
    }
    place = ["departamento", "fila", "variable"]
    table = new.rename(columns={"A": "reader_a", "B": "reader_b"}).sort_values(place)
    table["proposal"] = table["number"].where(table["proposed"], "")
    keep = ["cell_id", "proposal", "verdict", "reader_a", "reader_b", "column_total", "row_total"]
    return table[[*keep, "unsettled_cells_in_row", "by_hand", "other_readings_alike"]], counts


def main(argv: list[str]) -> int:
    """CLI: questions, or results."""
    if argv == ["questions"]:
        asked = questions(look(pd.read_csv(HERE / "sample6.csv"), "first"))
        asked.to_csv(HERE / "again6.csv", index=False, lineterminator="\n")
        print(asked.groupby("reader").size().to_dict(), "second looks, half of them cells without a doubt")
        return 0
    if not two.committed(sorted(READINGS.glob("*.tsv"))):
        print("commit the readings first (RULE-6.md, section 3)")
        return 1
    table, counts = outcome()
    table.to_csv(HERE / "proposals6.csv", index=False, lineterminator="\n")
    (HERE / "summary6.json").write_text(json.dumps(counts, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(counts, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
