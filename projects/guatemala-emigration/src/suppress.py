"""B-052: suppression audit across published tables: hidden cells recoverable by addition and subtraction."""

import itertools
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import linprog

TOL = 0.5
INFEASIBLE, UNBOUNDED = 2, 3  # scipy linprog status codes
N_ARGS = 3
MAX_CASES = 4096
PAIR = 2
Range = tuple[float, float]
Case = tuple[Range, ...]  # one range per hidden cell


def complementary(t: pd.DataFrame) -> pd.DataFrame:
    """Hide cells until no hidden one can be found by subtraction in its row or column; NaN is hidden.

    In any row or column with exactly one hidden cell and another cell shown, hide that line's smallest shown cell
    (first in order on a tie); rows then columns, repeated until no line has a single hidden cell.
    """
    values = t.to_numpy(float, copy=True)
    changed = True
    while changed:
        changed = False
        for lines in (values, values.T):  # both are views, so hiding a cell in one hides it in the other
            for line in lines:
                if np.isnan(line).sum() == 1 and len(line) > 1:
                    line[np.nanargmin(line)] = np.nan
                    changed = True
    return pd.DataFrame(values, index=t.index, columns=t.columns)


def numbers(col: pd.Series, name: str) -> pd.Series:
    """Return the column as numbers, blanks as NaN; raise on any other text, which a reader can see (such as "7*")."""
    text = col.astype(str).str.strip()
    blank = col.isna() | (text == "")
    out = pd.to_numeric(text.mask(blank), errors="coerce").astype(float)
    if (out.isna() & ~blank).any():
        raise ValueError(f"{name}: a shown cell is not a plain number, so it can't be checked")
    return out


def load_long(spec: dict[str, Any], root: Path) -> pd.DataFrame:
    """One published table in long form: its key columns, valor (float, NaN when hidden) and mostrado (bool)."""
    path = root / spec["path"]
    if path.suffix == ".json":
        t = pd.DataFrame([json.loads(path.read_text(encoding="utf-8"))])
    else:
        t = pd.read_csv(path, dtype={k: str for k in spec.get("keys", [])})
    for col, val in spec.get("filter", {}).items():
        t = t[t[col].astype(str) == str(val)]
    t = t.assign(**{k: str(v) for k, v in spec.get("const", {}).items()})
    keys = list(spec.get("keys", [])) + list(spec.get("const", {}))
    if "melt" in spec:
        t = t.melt(id_vars=keys, value_vars=spec["melt"], var_name=spec["melt_key"], value_name="valor")
        keys = [*keys, spec["melt_key"]]
    else:
        t = t.rename(columns={spec["value"]: "valor"})
    out = t[keys].astype(str).reset_index(drop=True)
    out["valor"] = numbers(t["valor"], spec["path"]).to_numpy()
    out["mostrado"] = out["valor"].notna().to_numpy()
    if out.empty:
        raise ValueError(f"{spec['path']}: no cell left to audit (empty table, or a filter that matches nothing)")
    return out


def check_grid(spec: dict[str, Any], cells: pd.DataFrame, fine: pd.DataFrame) -> None:
    """Raise when a cell is on no known level, or a cell of the grid is missing: a dropped row is a hidden cell.

    A table that covers part of the grid on purpose says so: by a filter or constant on a key, or by `covers`, the
    levels of a key it holds.
    """
    name = spec["name"]
    keys = [c for c in cells.columns if c not in ("valor", "mostrado")]
    if not keys:
        return
    here = fine.astype(str)
    for k in keys:
        if k in spec.get("covers", {}):
            here = here[here[k].isin(spec["covers"][k])]
        elif k in spec.get("const", {}) or k in spec.get("filter", {}):
            here = here[here[k].isin(cells[k])]
    expected = set(here[keys].itertuples(index=False, name=None))
    found = set(cells[keys].itertuples(index=False, name=None))
    if found - expected:
        raise ValueError(f"{name}: cells on no known level: {sorted(found - expected)[:3]}")
    if expected - found:
        raise ValueError(f"{name}: cells missing from the table: {sorted(expected - found)[:3]}")


def cell_matrix(cells: pd.DataFrame, keys: list[str], fine: pd.DataFrame) -> np.ndarray:
    """0/1 matrix: row i covers every fine cell equal to cells row i on `keys` (no keys: every fine cell)."""
    m = np.ones((len(cells), len(fine)))
    for k in keys:
        m *= cells[k].astype(str).to_numpy()[:, None] == fine[k].astype(str).to_numpy()[None, :]
    return m


def _lowest(
    c: np.ndarray, a_eq: np.ndarray, b: list[float], limits: tuple[np.ndarray, list[float]] | None = None
) -> float:
    """Return the minimum of c @ x over x >= 0 with a_eq @ x = b (-inf when unbounded); raise if it is not known.

    `limits` (a_ub, b_ub) adds a_ub @ x <= b_ub.
    """
    a_ub, b_ub = limits or (None, None)
    res = linprog(c, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b, bounds=(0, None), method="highs")
    if res.status == INFEASIBLE:
        raise InconsistentError("the shown cells are inconsistent with each other")
    if res.status == UNBOUNDED:
        return -np.inf
    if res.status != 0:  # an iteration limit or numerical trouble says nothing about the range
        raise RuntimeError(f"the solver gave no answer (status {res.status}): {res.message}")
    return float(res.fun)


class InconsistentError(ValueError):
    """No table of counts fits what is shown."""


Tables = list[tuple[str, pd.DataFrame, list[str]]]


def shown_system(tables: Tables, fine: pd.DataFrame) -> tuple[np.ndarray, list[float]]:
    """Return the equations (matrix, values) that the shown cells put on the fine cells."""
    rows, b = [], []
    for _, cells, keys in tables:
        m = cell_matrix(cells, keys, fine)
        shown = cells["mostrado"].to_numpy(bool)
        rows.append(m[shown])
        b += cells.loc[shown, "valor"].astype(float).tolist()
    return np.vstack(rows) if rows else np.zeros((0, len(fine))), b


def feasible_ranges(tables: Tables, fine: pd.DataFrame) -> pd.DataFrame:
    """Min and max of every hidden cell over non-negative fine cells that reproduce every shown cell exactly."""
    a_eq, b = shown_system(tables, fine)
    _lowest(np.zeros(len(fine)), a_eq, b)  # raises when no table of counts fits what is shown
    out = []
    for name, cells, keys in tables:
        hidden = cells[~cells["mostrado"]].reset_index(drop=True)
        for i, c in enumerate(cell_matrix(hidden, keys, fine)):
            label = ", ".join(f"{k}={hidden[k].iloc[i]}" for k in keys) or "total"
            low, high = _lowest(c, a_eq, b), -_lowest(-c, a_eq, b)
            out.append({"tabla": name, "celda": label, "minimo": low, "maximo": high})
    return pd.DataFrame(out, columns=["tabla", "celda", "minimo", "maximo"])


def load_reasons(spec: dict[str, Any], root: Path) -> pd.DataFrame:
    """Return, row by row, the published base and the set of a table whose spec has `hidden_by`.

    The rows are matched to those of load_long by their place, so a spec that drops or stacks rows is refused.
    """
    if "filter" in spec or "melt" in spec:
        raise ValueError(f"{spec['path']}: hidden_by can't be used with filter or melt")
    by = spec["hidden_by"]
    t = pd.read_csv(root / spec["path"])
    return pd.DataFrame({"base": numbers(t[by["base"]], spec["path"]), "grupo": t[by["set"]].astype(str)})


def small_branches(base: float, top: float, minimum: int, min_base: int) -> list[Range]:
    """Return the ranges that a hidden count can lie in, from why the table's rule hides one.

    A base under `min_base` hides any count up to it. Otherwise the count, or the base less the count, is under
    `minimum`; the second is left out when the shown cells already rule it out (`top` is the most they allow).
    """
    if base < min_base:
        return [(0.0, base)]
    small = (0.0, minimum - 1.0)
    return [small, (base - minimum + 1, base)] if top >= base - minimum + 1 else [small]


def reader_cases(cells: pd.DataFrame, tops: list[float], minimum: int, min_base: int) -> list[Case]:
    """Return every combination of ranges for the hidden cells that a reader who knows the rule must consider.

    `cells` holds valor, mostrado, base and grupo. The rule hides a cell on its own account, and one more in a set
    with exactly one such cell: the smallest shown. So only a set with two hidden cells can hold a cell that is not
    small. A base of 0 counts as no cell.
    """
    hidden = cells[~cells["mostrado"]].reset_index(drop=True)
    own = [small_branches(float(n), top, minimum, min_base) for n, top in zip(hidden["base"], tops, strict=True)]
    per_set = []
    for group, h in hidden.groupby("grupo", sort=False):
        combos = _product([own[i] for i in h.index])
        real = h.index[h["base"] > 0]
        shown = cells.loc[(cells["grupo"] == group) & cells["mostrado"], "valor"]
        for i in real if len(real) == PAIR else ():  # one of the two may be the added cell
            extra = (float(minimum), float(min(hidden["base"][i] - minimum, shown.min() if len(shown) else np.inf)))
            if hidden["base"][i] >= min_base and extra[0] <= extra[1]:
                combos += _product([[extra] if j == i else own[j] for j in h.index])
        per_set.append([dict(zip(h.index, c, strict=True)) for c in combos])
    if math.prod(len(c) for c in per_set) > MAX_CASES:
        raise RuntimeError(f"more than {MAX_CASES} cases to check")
    merged = ({k: v for part in choice for k, v in part.items()} for choice in itertools.product(*per_set))
    return [tuple(m[i] for i in range(len(hidden))) for m in merged]


def _product(branches: list[list[Range]]) -> list[Case]:
    """Return every choice of one range per cell; refuse too many before making them."""
    if math.prod(len(b) for b in branches) > MAX_CASES:
        raise RuntimeError(f"more than {MAX_CASES} cases to check")
    return list(itertools.product(*branches))


def case_ranges(case: Case, c: np.ndarray, a_eq: np.ndarray, b: list[float]) -> list[Range] | None:
    """Return each hidden cell's range (rows of c) when all of them keep to the case; None when they can't."""
    limits = np.vstack([c, -c]), [high for _, high in case] + [-low for low, _ in case]
    try:
        _lowest(np.zeros(c.shape[1]), a_eq, b, limits)
    except InconsistentError:
        return None
    return [(_lowest(x, a_eq, b, limits), -_lowest(-x, a_eq, b, limits)) for x in c]


def whole(ranges: list[Range]) -> set[int]:
    """Return the whole numbers that lie in at least one of the ranges."""
    return {n for low, high in ranges for n in range(math.ceil(low - 1e-6), math.floor(high + 1e-6) + 1)}


def stays_open(possible: set[int], own: list[Range], minimum: int, min_base: int, base: float) -> bool:
    """Return whether enough counts of a hidden cell stay possible.

    A place with few households keeps `minimum` values, or all that its base allows. Any other hidden cell keeps
    every count of one of its reasons: from 0 to `minimum` less 1, or as few "no" answers.
    """
    if base < min_base:
        return len(possible) >= min(minimum, base + 1)
    return any(whole([branch]) <= possible for branch in own)


def known_small(spec: dict[str, Any], cells: pd.DataFrame, tables: Tables, fine: pd.DataFrame) -> bool:
    """Return True when the reason for hiding, with the shown cells, rules out counts that must stay possible.

    The second pass, for a table whose spec has `hidden_by`.
    """
    keys = [k for k in cells.columns if k not in ("valor", "mostrado", "base", "grupo")]
    hidden = cells[~cells["mostrado"]]
    if hidden.empty:
        return False
    limits = spec["minimum"], spec["hidden_by"]["minimum_base"]
    a_eq, b = shown_system(tables, fine)
    c = cell_matrix(hidden.reset_index(drop=True), keys, fine)
    tops = [-_lowest(-x, a_eq, b) for x in c]
    fits = [r for case in reader_cases(cells, tops, *limits) if (r := case_ranges(case, c, a_eq, b)) is not None]
    if not fits:
        raise InconsistentError(f"{spec['name']}: no count fits both what is shown and the reason for hiding")
    return not all(
        stays_open(whole([f[i] for f in fits]), small_branches(base, top, *limits), *limits, base)
        for i, (base, top) in enumerate(zip(hidden["base"].astype(float), tops, strict=True))
    )


def fine_cells(family: dict[str, Any], root: Path) -> pd.DataFrame:
    """Return the fine cells: rows of a file, or every combination of `levels`, with the `derived` keys added."""
    if "fine_from" in family:
        src = family["fine_from"]
        fine = pd.read_csv(root / src["path"], usecols=src["columns"], dtype=str)[src["columns"]]
        return fine.drop_duplicates().reset_index(drop=True)
    product = pd.MultiIndex.from_product(family["levels"].values()).to_flat_index()
    fine = pd.DataFrame(list(product), columns=list(family["levels"]))
    for key, rule in family.get("derived", {}).items():  # a coarser key, such as the age group of an age band
        fine[key] = [rule["map"][v] for v in fine[rule["from"]]]
    return fine


def audit_family(family: dict[str, Any], root: Path) -> dict[str, Any]:
    """Tables with a shown cell below their minimum, and tables with a hidden cell that can be found too closely.

    A reader already knows that a hidden cell is under its table's minimum, so a range narrower than that minimum
    tells them more than the table does. A table with no minimum uses TOL. A table with `hidden_by` gets a second pass
    (known_small). The report is a tracked file, so it names tables only: never a cell, a value or a range.
    """
    fine = fine_cells(family, root)
    tables: Tables = []
    low, widths, small = [], {}, []
    for spec in family["tables"]:
        cells = load_long(spec, root)
        keys = [c for c in cells.columns if c not in ("valor", "mostrado")]
        check_grid(spec, cells, fine)
        widths[spec["name"]] = max(TOL, spec.get("minimum", 0))
        if (cells["mostrado"] & (cells["valor"] < spec.get("minimum", 0))).any():
            low.append(f"{spec['name']}: a shown cell under its minimum")
        tables.append((spec["name"], cells, keys))
    ranges = feasible_ranges(tables, fine)
    exposed = set(ranges.loc[(ranges["maximo"] - ranges["minimo"]) < ranges["tabla"].map(widths), "tabla"])
    for spec, (name, cells, _) in zip(family["tables"], tables, strict=True):
        if "hidden_by" in spec and known_small(spec, cells.join(load_reasons(spec, root)), tables, fine):
            small.append(name)
    return {
        "ocultas": len(ranges),
        "bajo_minimo": low,
        "recuperables": [f"{name}: recoverable" for name in sorted(exposed | set(small))],
    }


PERIODS = ("2008-2012", "2013-2018")
ROW_MINIMUMS = {"y": 10, "si": 10, "eventos": 10, "persona_anios": 1000, "emigrantes": 10, **dict.fromkeys(PERIODS, 10)}
ROW_BASES = {"y": ("n",), "si": ("hogares_base", "base")}
MIN_BASE = 1000


def under_minimum(value: float | None, minimum: int) -> bool | None:
    """Return whether a shown count is under its minimum; None when the cell is empty."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    return bool(value < minimum)


def lacks_base(row: dict[str, Any], col: str) -> bool:
    """Return True for a y or si in a row that shows no base of at least MIN_BASE."""
    bases = [row.get(b) for b in ROW_BASES.get(col, ())]
    return col in ROW_BASES and not any(b is not None and b >= MIN_BASE for b in bases)


def check_rows(rows: list[dict[str, Any]]) -> list[str]:
    """M6: problems in one query result: a count column under its minimum, or a y or si shown without a base of 1,000.

    The agent's database holds only published, already suppressed tables (tests/test_publish_aggregates.py); this is
    the second line, applied to every row the agent's query tool returns.

    Limit: it goes by column name, so a query that renames a column (`y AS casos`) or computes from it gets past. The
    protection is the published tables themselves: a hidden count is empty there, under any name.
    """
    out = []
    for i, row in enumerate(rows):
        # beside a period, no_declarado counts emigrants; in the remittance table it counts households with no answer
        limits = ROW_MINIMUMS | ({"no_declarado": 10} if any(p in row for p in PERIODS) else {})
        for col, minimum in limits.items():
            low = under_minimum(row.get(col), minimum)
            if low is None:
                continue
            if low:
                out.append(f"row {i}: {col} under {minimum}")
            if lacks_base(row, col):
                out.append(f"row {i}: {col} without a base of {MIN_BASE}")
    return out


def main(argv: list[str]) -> int:
    """CLI: families_json root out_json; exit 1 if any shown cell is under its minimum or any hidden cell is exact."""
    if len(argv) != N_ARGS:
        raise ValueError("expected 3 arguments")
    families = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    report = {name: audit_family(f, Path(argv[1])) for name, f in families.items()}
    Path(argv[2]).write_text(json.dumps(report, indent=1, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    bad = sum(len(r["bajo_minimo"]) + len(r["recuperables"]) for r in report.values())
    print(  # noqa: T201 - one result line
        json.dumps({"familias": len(report), "ocultas": sum(r["ocultas"] for r in report.values()), "problemas": bad})
    )
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
