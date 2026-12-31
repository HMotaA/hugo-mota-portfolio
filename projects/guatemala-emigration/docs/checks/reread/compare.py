"""Compare the blind readings with the published values and compute the exact intervals (RULE.md, sections 3 to 5).

Run from the project folder: python docs/checks/reread/compare.py. Reads sample.csv, readings.tsv and, when it exists,
verdicts.csv (cell_id, verdict: published_wrong, reader_wrong or unsettled); writes cells.csv and summary.json.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import difflib
import json
import unicodedata

import pandas as pd
from scipy.stats import beta

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LONG = ROOT / "data/ine2002/censo2002_municipios_formato_largo.csv"
FIXED = [ROOT / f"data/ine2002/correcciones_{name}_2002.csv" for name in ("filas", "columnas")]
KEY = ["cuadro", "departamento", "fila", "variable"]
STRATA = {"twice": 14495, "column": 795, "filled": 138}


def clopper_pearson(wrong: int, n: int, level: float = 0.95) -> tuple[float, float]:
    """Return the exact two-sided interval of a share."""
    tail = (1 - level) / 2
    low = 0.0 if wrong == 0 else float(beta.ppf(tail, wrong, n - wrong + 1))
    high = 1.0 if wrong == n else float(beta.ppf(1 - tail, wrong + 1, n - wrong))
    return low, high


def plain(name: str) -> str:
    """Return a name in lower case with no accents, spaces or marks."""
    kept = unicodedata.normalize("NFD", str(name)).encode("ascii", "ignore").decode().lower()
    return "".join(c for c in kept if c.isalpha())


def closest_row(name: str, cell: str, names: pd.DataFrame) -> bool:
    """Return whether the name read is closer to our name for the cell's own row than to any other of its department."""
    table, dept, fila, _ = cell.split("|")
    block = names[(names["cuadro"] == table) & (names["departamento"] == dept)]
    alike = [difflib.SequenceMatcher(None, plain(name), plain(ours)).ratio() for ours in block["municipio_ocr"]]
    best = [int(f) for f, a in zip(block["fila"], alike, strict=True) if a == max(alike)]
    return best == [int(fila)]


def with_ids(frame: pd.DataFrame) -> pd.Series:
    """Return the cell ids of a table that has the four key columns."""
    return frame["cuadro"] + "|" + frame["departamento"] + "|" + frame["fila"].astype(str) + "|" + frame["variable"]


def compared() -> pd.DataFrame:
    """Return every slot with its reading, the value it is held against, and whether name and number agree."""
    cells = pd.read_csv(HERE / "sample.csv")[["slot", "cell_id", "stratum", "page"]]
    cells = cells.merge(pd.read_csv(HERE / "readings.tsv", sep="\t"), on="slot", validate="one_to_one")
    long = pd.read_csv(LONG, usecols=[*KEY, "municipio_ocr", "valor"])
    long.index = pd.Index(with_ids(long))
    fixed = pd.concat([pd.read_csv(file) for file in FIXED])
    old = pd.Series(fixed["valor_anterior"].to_numpy(), index=with_ids(fixed))
    cells["published"] = cells["cell_id"].map(long["valor"])
    planted = cells["stratum"] == "planted"
    cells.loc[planted, "published"] = cells["cell_id"].map(old).fillna(cells["published"])[planted]
    cells["published"] = cells["published"].astype("int64")
    names = long.drop_duplicates(["cuadro", "departamento", "fila"])
    cells["name_agrees"] = [closest_row(n, c, names) for n, c in zip(cells["name"], cells["cell_id"], strict=True)]
    cells["agrees"] = cells["reading"] == cells["published"]
    return cells


def summary(cells: pd.DataFrame, verdicts: dict[str, str]) -> dict[str, object]:
    """Return the counts, the exact intervals and the bound over all the inputs."""
    out: dict[str, object] = {}
    ceiling = 0.0
    for name, size in STRATA.items():
        part = cells[cells["stratum"] == name]
        differs = part.loc[~(part["agrees"] & part["name_agrees"]), "cell_id"]
        found = [verdicts.get(c, "unsettled") for c in differs]
        bad, n = len(found) - found.count("reader_wrong"), len(part)
        low, high = clopper_pearson(bad, n)
        out[name] = {
            "cells": size,
            "read": n,
            "differ": len(found),
            "published_wrong": found.count("published_wrong"),
            "reader_wrong": found.count("reader_wrong"),
            "unsettled": found.count("unsettled"),
            "low": round(low, 7),
            "high": round(high, 7),
        }
        ceiling += bad if name == "filled" else clopper_pearson(bad, n, 0.975)[1] * size
    planted = cells[cells["stratum"] == "planted"]
    out["planted"] = {"read": len(planted), "caught": int((~planted["agrees"]).sum())}
    out["all_inputs"] = {
        "cells": sum(STRATA.values()),
        "at_most_wrong": int(ceiling),
        "high": round(ceiling / sum(STRATA.values()), 7),
    }
    return out


def main() -> None:
    """Write cells.csv and summary.json, and print the disagreements."""
    cells = compared()
    file = HERE / "verdicts.csv"
    verdicts = dict(pd.read_csv(file)[["cell_id", "verdict"]].to_numpy()) if file.exists() else {}
    cells.to_csv(HERE / "cells.csv", index=False, lineterminator="\n")
    result = summary(cells, verdicts)
    (HERE / "summary.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    odd = cells[~(cells["agrees"] & cells["name_agrees"]) & (cells["stratum"] != "planted")]
    print(odd.to_string())
    print(cells[cells["stratum"] == "planted"].to_string())


if __name__ == "__main__":
    main()
