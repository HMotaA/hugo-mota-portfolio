# Brief B-052: suppression audit across published tables (spec brief)

## Goal
Create `src/suppress.py` with the constant, the 4 functions and `main` below. The tests in `tests/test_suppress.py`
must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_suppress.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any other file in `src/`.
- **Never run `main` on the project's real tables**; the judge runs the module.

## Context
Published tables hide some cells. A hidden cell is still exposed if it can be found by adding and subtracting shown
cells, within one table or across tables that share cells. Every table is a set of sums over **fine cells** (one
fine cell per combination of the key values). For each hidden cell this module finds the smallest and largest value
it can take over non-negative fine cells that reproduce every shown cell exactly (two linear programmes). A range
narrower than `TOL` means the cell is recoverable. It also lists shown cells under their table's minimum.

## Constant (copy exactly)
```python
TOL = 0.5
```

## Functions (exact signatures and rules)
```python
def load_long(spec: dict, root: Path) -> pd.DataFrame:
    """One published table in long form: its key columns, valor (float, NaN when hidden) and mostrado (bool)."""
    # path = root / spec["path"]
    # If path.suffix == ".json": t = pd.DataFrame([json.loads(path.read_text(encoding="utf-8"))])   (one row)
    # else: t = pd.read_csv(path, dtype={k: str for k in spec.get("keys", [])})
    # For each col, val in spec.get("filter", {}).items(): keep rows where t[col].astype(str) == str(val)
    # t = t.assign(**{k: str(v) for k, v in spec.get("const", {}).items()})
    # keys = list(spec.get("keys", [])) + list(spec.get("const", {}))
    # If "melt" in spec: t = t.melt(id_vars=keys, value_vars=spec["melt"], var_name=spec["melt_key"],
    #                               value_name="valor"); keys = keys + [spec["melt_key"]]
    # else: t = t.rename(columns={spec["value"]: "valor"})
    # out = t[keys].astype(str).reset_index(drop=True)
    # out["valor"] = pd.to_numeric(t["valor"], errors="coerce").to_numpy()
    # out["mostrado"] = out["valor"].notna().to_numpy(); return out

def cell_matrix(cells: pd.DataFrame, keys: list[str], fine: pd.DataFrame) -> np.ndarray:
    """0/1 matrix: row i covers every fine cell equal to cells row i on `keys` (no keys: every fine cell)."""
    # m = np.ones((len(cells), len(fine)))
    # for k in keys: m *= (cells[k].astype(str).to_numpy()[:, None] == fine[k].astype(str).to_numpy()[None, :])
    # return m

def feasible_ranges(tables: list[tuple[str, pd.DataFrame, list[str]]], fine: pd.DataFrame) -> pd.DataFrame:
    """Min and max of every hidden cell over non-negative fine cells that reproduce every shown cell exactly."""
    # rows, b, hidden = [], [], []
    # For each (name, cells, keys) in tables, in order: m = cell_matrix(cells, keys, fine); for i in range(len(cells)):
    #   if cells["mostrado"].iloc[i]: rows.append(m[i]); b.append(float(cells["valor"].iloc[i]))
    #   else: label = ", ".join(f"{k}={cells[k].iloc[i]}" for k in keys) or "total"; hidden.append((name, label, m[i]))
    # a_eq = np.array(rows) if rows else np.zeros((0, len(fine)))
    # For each (name, label, c) in hidden:
    #   lo = linprog(c, A_eq=a_eq, b_eq=b, bounds=(0, None), method="highs")
    #   hi = linprog(-c, A_eq=a_eq, b_eq=b, bounds=(0, None), method="highs")
    #   if lo.status == 2 or hi.status == 2: raise ValueError("the shown cells are inconsistent with each other")
    #   top = np.inf if hi.status == 3 else -hi.fun      (status 3 = unbounded)
    #   append {"tabla": name, "celda": label, "minimo": float(lo.fun), "maximo": float(top)}
    # Return pd.DataFrame(those dicts, columns=["tabla", "celda", "minimo", "maximo"])

def audit_family(family: dict, root: Path) -> dict:
    """Shown cells below each table's minimum, and hidden cells whose feasible range is narrower than TOL."""
    # Fine cells:
    #   if "fine_from" in family: src = family["fine_from"];
    #     fine = pd.read_csv(root / src["path"], usecols=src["columns"], dtype=str)[src["columns"]]
    #     fine = fine.drop_duplicates().reset_index(drop=True)
    #   else: fine = pd.DataFrame(list(pd.MultiIndex.from_product(family["levels"].values()).to_flat_index()),
    #                             columns=list(family["levels"]))
    # tables, low = [], []
    # For each spec in family["tables"]: cells = load_long(spec, root)
    #   keys = [c for c in cells.columns if c not in ("valor", "mostrado")]
    #   small = cells[cells["mostrado"] & (cells["valor"] < spec.get("minimum", 0))]
    #   low += [f"{spec['name']}: {r.to_dict()}" for _, r in small.iterrows()]
    #   tables.append((spec["name"], cells, keys))
    # ranges = feasible_ranges(tables, fine); exposed = ranges rows where (maximo - minimo) < TOL
    # Return {"ocultas": int(len(ranges)), "bajo_minimo": low,
    #         "recuperables": [f"{r.tabla}: {r.celda} = {r.minimo:g}" for r in exposed.itertuples()]}

def main(argv: list[str]) -> int:
    """CLI: families_json root out_json; exit 1 if any shown cell is under its minimum or any hidden cell is exact."""
    # Raise ValueError("expected 3 arguments") unless len(argv) == 3.
    # families = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    # report = {name: audit_family(f, Path(argv[1])) for name, f in families.items()}
    # Write json.dumps(report, indent=1, sort_keys=True) + "\n" to Path(argv[2]) (utf-8)
    # bad = sum(len(r["bajo_minimo"]) + len(r["recuperables"]) for r in report.values())
    # print(json.dumps({"familias": len(report), "ocultas": total of r["ocultas"], "problemas": bad}))
    # return 1 if bad else 0
```
End the file with `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`.

## Known pitfalls
- Keys are compared as text everywhere (`astype(str)`): a CSV read without `dtype=str` turns codes into numbers.
- `linprog` on `-c` returns the negated maximum: the maximum is `-hi.fun`. An unbounded maximum is `np.inf`.
- A hidden cell with no keys (a hidden total) is labelled `"total"`.
- Imports: `json`, `sys`, `pathlib.Path`, `numpy as np`, `pandas as pd`, `from scipy.optimize import linprog`.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/suppress.py`. No other file. Type hints and a one-line docstring on every function (the
  docstrings above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m ruff check src tests && /opt/anaconda3/bin/python3 -m pytest -q tests/test_suppress.py tests/test_src_hygiene.py`
