"""Test the independences that the causal diagram implies and docs/prereg-part2.md does not list.

Computed after: no rule was written before these results. The arrows are read from the pre-registration, the list is
derived from them by d-separation, and the tests are those of src/dagchecks.py: same rows, seed and Holm family, with
the missing pairs added at the end. No 2018 outcome is read.

From the project folder: python docs/checks/diagram-independences/run.py [out_csv]
"""

import json
import re
import sys
from itertools import combinations
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "docs/checks"), str(ROOT)]

import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

from src import dagchecks as dc  # noqa: E402 - the project root must be on the path first
from src.themes import build_indices, load_config  # noqa: E402

UNMEASURED = {"Income", "Dept", "Y"}
Arrows = set[tuple[str, str]]


def arrows(round_: int) -> Arrows:
    """Read the arrows of the committed diagram; round 2 adds those of Amendment 1."""
    text = (ROOT / "docs/prereg-part2.md").read_text(encoding="utf-8")
    found = set(re.findall(r"^  (\w+) -> (\w+)$", text, re.M))
    if round_ == 2:  # noqa: PLR2004 - the second of two rounds
        added = text.split("Two edges are added:")[1].split("Both")[0]
        found |= set(re.findall(r"(\w+) → (\w+)", added))
    return found


def separated(edges: Arrows, a: str, b: str, given: set[str]) -> bool:
    """Say whether `given` d-separates a and b: no path between them in the moral graph of their ancestors."""
    keep = {a, b} | given
    while more := {s for s, t in edges if t in keep} - keep:
        keep |= more
    inside = [(s, t) for s, t in edges if t in keep]
    links = {frozenset(e) for e in inside}
    for node in keep:
        links |= {frozenset(p) for p in combinations(sorted(s for s, t in inside if t == node), 2)}
    reached = {a}
    while more := {n for e in links if e & reached for n in e} - reached - given:
        reached |= more
    return b not in reached


def implied(edges: Arrows) -> dict[frozenset[str], list[set[str]]]:
    """Return each pair of measured conditions that some set of measured conditions separates, with those sets."""
    nodes = sorted({n for e in edges for n in e} - UNMEASURED)
    out = {}
    for a, b in combinations(nodes, 2):
        if (a, b) in edges or (b, a) in edges:
            continue
        rest = [n for n in nodes if n not in (a, b)]
        sets = [set(z) for k in range(len(rest) + 1) for z in combinations(rest, k)]
        if closed := [z for z in sets if separated(edges, a, b, z)]:
            out[frozenset((a, b))] = closed
    return out


def missing(round_: int, listed: list[Any]) -> list[Any]:
    """Return the implied independences not in the list, given the measured causes of the later condition."""
    edges = arrows(round_)
    have = {frozenset(row[:2]) for row in listed}
    out = []
    for pair, sets in implied(edges).items():
        if pair in have:
            continue
        a, b = sorted(pair)
        for first, second in ((a, b), (b, a)):
            causes = {s for s, t in edges if t == second} - UNMEASURED
            if causes in sets:
                out.append([first, second, sorted(causes)])
                break
        else:
            raise ValueError(f"no set of causes separates {a} and {b}")
    return sorted(out)


def main(out_csv: Path) -> None:
    """Write the added rows, and stop unless the listed rows come back as published."""
    data = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    themes = load_config(ROOT / "config/themes.json")
    x, _ = build_indices(data, themes, pd.Series(data=True, index=data.index))
    geo = pd.read_csv(ROOT / "data/derived/geo_2002.csv")[["muni_2002", "dist_capital_km", "dist_frontera_mx_km"]]
    x = x.merge(geo, on="muni_2002", how="left", validate="one_to_one")
    for col in ("emig_previa_1992_2002_pct", "departamento"):
        x[col] = data[col].to_numpy()
    config = json.loads((ROOT / "config/dag_implications.json").read_text(encoding="utf-8"))
    published = pd.read_csv(ROOT / "reports/dag_checks.csv")
    draws = dc.boot_rows(x["departamento"].to_numpy(), dc.N_BOOT, dc.SEED)
    parts = []
    for k in (1, 2):
        listed = config[f"round_{k}"]
        rows = dc.run_checks(x, config["nodes"], listed + missing(k, listed), draws)
        rows.insert(0, "ronda", k)
        old = published[published["ronda"] == k].reset_index(drop=True)
        pd.testing.assert_frame_equal(rows.iloc[: len(old)], old, check_dtype=False)
        counts = rows["estado"].value_counts().to_dict()
        print(f"round {k}: {len(rows)} tests, {counts}, {rows['falla_sin_ajuste'].sum()} fail before Holm")  # noqa: T201 - one result line a round
        parts.append(rows.iloc[len(old) :])
    pd.concat(parts, ignore_index=True).to_csv(out_csv, index=False)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("added.csv"))
