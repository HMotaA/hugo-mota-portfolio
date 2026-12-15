# Brief B-050: municipal share of households receiving remittances (spec brief)

## Goal
Create `src/remittances.py` with the constants and 4 functions plus `main` below. The tests in
`tests/test_remittances.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_remittances.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any other file in `src/`.
- **Never open, print or run anything on the raw census files or the sealed and reports folders**; the judge runs
  the module.

## Context
The 2018 household file asks whether the household regularly receives remittances from people abroad (`PCH15`:
1 = yes, 2 = no; anything else is "not declared"). This module counts the answers per 2002 municipality and writes
each municipality's share with a Wilson 95% interval. A share is shown only when both the "yes" and the "no" counts
are at least 10 and the base is at least 1,000 households, because the base is published and either count could be
recovered from the share. A total of "yes" answers is published elsewhere, so within each set (development, test) a
single hidden municipality would be recoverable by subtraction: then a second one is hidden too.

Functions you call from other modules (do not open them):
- `src.target2018.parent_codes(crosswalk_path: Path) -> dict[int, int]` maps a 2018 municipality code to its 2002
  parent's code (codes not in the dict are already 2002 codes).
- `src.dataset.DEPT_CODES: dict[str, int]` maps a department name to its code.

## Constants (copy exactly)
```python
MIN_CELL = 10
MIN_BASE = 1000
Z95 = 1.959963984540054
COLUMNS = ["muni_2002", "departamento", "conjunto", "hogares_base", "si", "no_declarado", "cuota", "ic_inf", "ic_sup",
           "mostrado"]
```

## Functions (exact signatures and rules)
```python
def load(path: Path) -> pd.DataFrame:
    """Read MUNICIPIO (int64) and PCH15 (1, 2, or 0 for any other value or a blank) from the household file."""
    # pd.read_csv(path, usecols=["MUNICIPIO", "PCH15"], dtype=str, encoding="utf-8-sig")
    # muni = MUNICIPIO stripped, to int64 (errors="raise").
    # code = PCH15 with NaN -> "" and stripped; pch15 = 1 where code == "1", 2 where code == "2", else 0 (int64).
    # Return DataFrame({"muni": ..., "pch15": ...}) in file order.

def by_municipality(h: pd.DataFrame, parents: dict[int, int]) -> pd.DataFrame:
    """Count per 2002 municipality si (1), no (2) and no_declarado (other); departamento = muni_2002 // 100."""
    # muni_2002 = h["muni"] mapped with parents.get(x, x) (int64).
    # Group by muni_2002 (sorted): si = count of pch15 == 1, no = count of pch15 == 2, no_declarado = count of 0.
    # Columns, in order: muni_2002, departamento, si, no, no_declarado (all int64).

def wilson(k: np.ndarray, n: np.ndarray, z: float) -> tuple[np.ndarray, np.ndarray]:
    """Wilson score interval for k successes out of n (n > 0), as two arrays (low, high)."""
    # p = k / n (as floats); centre = (p + z*z/(2n)) / (1 + z*z/n);
    # half = z * sqrt(p(1-p)/n + z*z/(4n*n)) / (1 + z*z/n); return centre - half, centre + half

def publish(c: pd.DataFrame, test_depts: set[int]) -> pd.DataFrame:
    """Build the COLUMNS table: base si + no; share and interval only if si, no >= MIN_CELL and base >= MIN_BASE."""
    # base = si + no; shown = (si >= MIN_CELL) & (no >= MIN_CELL) & (base >= MIN_BASE)   (a numpy bool array)
    # conjunto = "prueba" where departamento is in test_depts, else "desarrollo"
    # Complementary step, exactly once per set, for s in ("desarrollo", "prueba"):
    #   in_set = conjunto == s
    #   if exactly one row has in_set & ~shown & (base > 0), and at least one row has in_set & shown:
    #     among the rows with in_set & shown, set shown = False for the one with the smallest si
    #     (the first in row order on a tie; rows are sorted by muni_2002): np.flatnonzero, then np.argmin
    # safe = base where base > 0, else 1 (to avoid dividing by 0); lo, hi = wilson(si, safe, Z95); share = si / safe
    # si column: nullable Int64, <NA> where not shown; cuota, ic_inf, ic_sup: NaN where not shown
    # hogares_base, no_declarado: always shown; mostrado = shown. Return the columns in COLUMNS order.

def main(argv: list[str]) -> int:
    """CLI: hogar_csv crosswalk_csv test_json out_dir; writes remesas_municipio.csv and resumen.json; prints totals."""
    # Raise ValueError unless len(argv) == 4.
    # names = json.loads(test_json text)["test_departments"]; test codes = {DEPT_CODES[n] for n in names}
    # c = by_municipality(load(hogar_csv), parent_codes(crosswalk_csv)); t = publish(c, test codes)
    # Make out_dir (parents=True, exist_ok=True); t.to_csv(out_dir / "remesas_municipio.csv", index=False)
    # summary = {"hogares_si": total si, "hogares_no": total no, "hogares_no_declarado": total no_declarado,
    #            "municipios": len(t), "municipios_mostrados": number of shown rows}   (plain ints)
    # Write json.dumps(summary, indent=1) + "\n" to out_dir / "resumen.json"; print(json.dumps(summary)); return 0.
```
End the file with `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`.

## Known pitfalls
- pandas 3 reads text as a string dtype; strip before comparing, and treat a missing PCH15 as not declared.
- Not-declared answers are outside the base: base = si + no only.
- Counts in the summary must be plain `int`, so `json.dumps` works.
- Imports: `json`, `sys`, `pathlib.Path`, `numpy`, `pandas`; `from src.dataset import DEPT_CODES`;
  `from src.target2018 import parent_codes`.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/remittances.py`. No other file. Type hints and a one-line docstring on every function (the
  docstrings above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m ruff check src tests && /opt/anaconda3/bin/python3 -m pytest -q tests/test_remittances.py tests/test_src_hygiene.py`
