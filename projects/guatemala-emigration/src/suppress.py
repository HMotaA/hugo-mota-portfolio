"""B-052: suppression audit across published tables: hidden cells recoverable by addition and subtraction."""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import linprog

TOL = 0.5
INFEASIBLE, UNBOUNDED = 2, 3  # scipy linprog status codes
N_ARGS = 3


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
    out["valor"] = pd.to_numeric(t["valor"], errors="coerce").to_numpy()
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


def _lowest(c: np.ndarray, a_eq: np.ndarray, b: list[float]) -> float:
    """Return the minimum of c @ x over x >= 0 with a_eq @ x = b (-inf when unbounded); raise if it is not known."""
    res = linprog(c, A_eq=a_eq, b_eq=b, bounds=(0, None), method="highs")
    if res.status == INFEASIBLE:
        raise ValueError("the shown cells are inconsistent with each other")
    if res.status == UNBOUNDED:
        return -np.inf
    if res.status != 0:  # an iteration limit or numerical trouble says nothing about the range
        raise RuntimeError(f"the solver gave no answer (status {res.status}): {res.message}")
    return float(res.fun)


def feasible_ranges(tables: list[tuple[str, pd.DataFrame, list[str]]], fine: pd.DataFrame) -> pd.DataFrame:
    """Min and max of every hidden cell over non-negative fine cells that reproduce every shown cell exactly."""
    rows, b, hidden = [], [], []
    for name, cells, keys in tables:
        m = cell_matrix(cells, keys, fine)
        for i in range(len(cells)):
            if cells["mostrado"].iloc[i]:
                rows.append(m[i])
                b.append(float(cells["valor"].iloc[i]))
            else:
                label = ", ".join(f"{k}={cells[k].iloc[i]}" for k in keys) or "total"
                hidden.append((name, label, m[i]))
    a_eq = np.array(rows) if rows else np.zeros((0, len(fine)))
    _lowest(np.zeros(len(fine)), a_eq, b)  # raises when no table of counts fits what is shown
    out = []
    for name, label, c in hidden:
        low, high = _lowest(c, a_eq, b), -_lowest(-c, a_eq, b)
        out.append({"tabla": name, "celda": label, "minimo": low, "maximo": high})
    return pd.DataFrame(out, columns=["tabla", "celda", "minimo", "maximo"])


def audit_family(family: dict[str, Any], root: Path) -> dict[str, Any]:
    """Shown cells below each table's minimum, and hidden cells whose feasible range is too narrow.

    A reader already knows that a hidden cell is under its table's minimum, so a range narrower than that minimum
    tells them more than the table does. A table with no minimum uses TOL.
    """
    if "fine_from" in family:
        src = family["fine_from"]
        fine = pd.read_csv(root / src["path"], usecols=src["columns"], dtype=str)[src["columns"]]
        fine = fine.drop_duplicates().reset_index(drop=True)
    else:
        fine = pd.DataFrame(
            list(pd.MultiIndex.from_product(family["levels"].values()).to_flat_index()), columns=list(family["levels"])
        )
    tables, low, widths = [], [], {}
    for spec in family["tables"]:
        cells = load_long(spec, root)
        keys = [c for c in cells.columns if c not in ("valor", "mostrado")]
        check_grid(spec, cells, fine)
        widths[spec["name"]] = max(TOL, spec.get("minimum", 0))
        small = cells[cells["mostrado"] & (cells["valor"] < spec.get("minimum", 0))]
        low += [f"{spec['name']}: {r.to_dict()}" for _, r in small.iterrows()]
        tables.append((spec["name"], cells, keys))
    ranges = feasible_ranges(tables, fine)
    exposed = ranges[(ranges["maximo"] - ranges["minimo"]) < ranges["tabla"].map(widths)]
    return {
        "ocultas": len(ranges),
        "bajo_minimo": low,
        "recuperables": [f"{r.tabla}: {r.celda} {_found(r.minimo, r.maximo)}" for r in exposed.itertuples()],
    }


def _found(low: float, high: float) -> str:
    """Return what the shown cells give away: one value, or the range it must lie in."""
    return f"= {low:g}" if high - low < TOL else f"between {low:g} and {high:g}"


ROW_MINIMUMS = {"y": 10, "si": 10, "eventos": 10, "persona_anios": 1000}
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
        for col, minimum in ROW_MINIMUMS.items():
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
