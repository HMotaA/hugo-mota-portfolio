# Brief B-002: assemble the development dataset (spec brief, with the algorithm)

## Goal
Create `src/dataset.py` with the constants and functions below. The tests in `tests/test_dataset.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_dataset.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/` or `src/target2018.py`.**

## Context
The 2002 census tables are stored in one long file (one row per table, department, row position, variable). A key
file gives each (table, department, row position) its municipality code; the key matters because one table prints
two municipalities in a different order. This module turns the long file into one row per municipality, adds the
department's earlier emigration rate, and joins the 2018 target of the development municipalities.

## Constants (copy exactly)
```python
ROW_KEY = ["cuadro", "departamento", "fila"]
DEPT_CODES = {
    "Guatemala": 1, "El Progreso": 2, "Sacatepéquez": 3, "Chimaltenango": 4, "Escuintla": 5, "Santa Rosa": 6,
    "Sololá": 7, "Totonicapán": 8, "Quetzaltenango": 9, "Suchitepéquez": 10, "Retalhuleu": 11, "San Marcos": 12,
    "Huehuetenango": 13, "Quiché": 14, "Baja Verapaz": 15, "Alta Verapaz": 16, "Petén": 17, "Izabal": 18,
    "Zacapa": 19, "Chiquimula": 20, "Jalapa": 21, "Jutiapa": 22,
}
```

## Functions (exact signatures and rules)
```python
def load_inputs(long_path: Path, keys_path: Path) -> pd.DataFrame:
    # long = pd.read_csv(long_path, usecols=[*ROW_KEY, "variable", "valor", "estado"], encoding="utf-8")
    # keys = pd.read_csv(keys_path, usecols=[*ROW_KEY, "muni_2002"], encoding="utf-8")
    # Drop rows whose estado starts with "promedio" (averages: their decimal point was lost in the scan).
    # Merge long with keys on ROW_KEY, how="left", validate="many_to_one".
    # If any muni_2002 is missing after the merge: raise ValueError (never drop the row).
    # muni_2002 -> int64, valor -> float64 (doubtful cells are empty and stay NaN).
    # Return columns muni_2002, cuadro, variable, valor in that order.

def to_wide(inputs: pd.DataFrame) -> pd.DataFrame:
    # col = cuadro in lower case + "__" + variable   (e.g. "a1__poblacion_total")
    # pivot: index muni_2002, columns col, values valor; reorder the columns alphabetically; columns.name = None.
    # reset_index (muni_2002 becomes the first column), sort by muni_2002, reset_index(drop=True).

def earlier_rate(cuadro16_path: Path) -> pd.DataFrame:
    # read usecols ["departamento", "tasa_hogares_con_emigrante_pct"] (utf-8);
    # departamento -> DEPT_CODES[name] as int64; rename the rate to "emig_previa_1992_2002_pct".
    # Return columns departamento, emig_previa_1992_2002_pct.

def build(wide: pd.DataFrame, rate: pd.DataFrame, target_dev: pd.DataFrame) -> pd.DataFrame:
    # out = target_dev merged with rate on "departamento", how="left", validate="many_to_one"
    # out = out merged with wide on "muni_2002", how="left", validate="one_to_one"
    # If any emig_previa_1992_2002_pct is missing, or len(out) != len(target_dev): raise ValueError.
    # Return out sorted by muni_2002 with reset_index(drop=True).
    # (Column order: the target's columns, then emig_previa_1992_2002_pct, then the 2002 columns.)

def main(argv: list[str]) -> int:
    # argv = [long_csv, keys_csv, cuadro16_csv, target_dev_csv, test_json, out_csv]
    # test codes = {DEPT_CODES[n] for n in json test file's "test_departments"}
    # target = pd.read_csv(target_dev_csv); if any target departamento is a test code: raise ValueError.
    # data = build(to_wide(load_inputs(long, keys)), earlier_rate(cuadro16), target)
    # create the output folder (parents=True, exist_ok=True); data.to_csv(out, index=False)
    # print(json.dumps({"rows": number of rows, "columns": number of columns})) and return 0. Print nothing else.

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## Known pitfalls
- pandas 3: use the reads exactly as written; do not add dtype arguments.
- Merge on all three ROW_KEY columns; department and row position alone give wrong municipalities (a test checks).
- A missing key or a test-department row is an error (`ValueError`), never a silent drop.

## How to work
- Create the file with the write tool, then fix failures with small, targeted edits; never rewrite the whole file.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/dataset.py`. Allowed imports: `json`, `sys`, `pathlib.Path`, `pandas as pd`.
- One-line docstring on every function and on the module; type hints as above; no prints except in `main`.
- Do not run the module on the real files; the judge will.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_dataset.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
