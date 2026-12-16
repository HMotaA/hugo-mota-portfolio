# Brief B-056: the cell index of the 2002 report (spec brief, algorithm given in full)

## Goal
Create `src/cells.py` with the constants, the 4 functions and `main` below. The tests in `tests/test_cells.py` must
pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_cells.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`, `extraction/`, `contracts/`** or any
  other file in `src/`.
- **Never run `main` or `python -m src.cells`** on real files; the judge runs it.

## Context
M1 T-103. The published long CSV of the INE 2002 report has one row per municipal cell. A box file (one JSON object
per line) gives each cell's position on a rendered page. This module joins them into one row per count cell
(averages left out), in the shape of `contracts/cell.schema.json` v1.0, written as JSON lines.

## What you import
`csv`, `json`, `sys`, `pathlib.Path`, `typing.Any`. Nothing else.

## Constants (copy exactly)
```python
SCHEMA_VERSION = "1.0"
REASON_NOT_PARSED = "block not parsed by the T-102 rebuild"
REASON_SCREENSHOT = "page 89: box is on a screenshot, not the rendered page"
REASON_NO_RECORD = "no box record"
DEFAULT_ARGS = [
    "data/ine2002/censo2002_municipios_formato_largo.csv",
    "data/work/boxes.jsonl",
    "extraction/records/tilt/boxes_v2.json",
    "data/cells/index.jsonl",
]
```

## Functions (exact signatures and docstrings)

```python
def load_published(path: Path) -> list[dict[str, str]]:
    """Return the long CSV's count cells in file order (rows whose estado starts with 'promedio' left out)."""
```
Open with `encoding="utf-8", newline=""`; `csv.DictReader`; keep a row when `not r["estado"].startswith("promedio")`.

```python
def load_boxes(path: Path) -> dict[tuple[str, str, int, str], dict[str, Any]]:
    """Return the box records of boxes.jsonl keyed by (cuadro, departamento, fila, variable)."""
```
One `json.loads` per line of `path.read_text(encoding="utf-8").splitlines()`; key
`(b["cuadro"], b["departamento"], b["fila"], b["variable"])` (`fila` is already an int in the file).

```python
def tilted_pages(path: Path) -> set[int]:
    """Return the pages that hold a per-row tilt box (the first item of every value in boxes_v2.json)."""
```
`return {int(v[0]) for v in json.loads(path.read_text(encoding="utf-8")).values()}`

```python
def cell_row(pub: dict[str, str], box: dict[str, Any] | None, tilted: set[int]) -> dict[str, Any]:
    """Return the index row (cell.schema.json v1.0) of one published cell and its box record."""
```
Algorithm (exactly these branches, in this order):
```
reason = None; page = int(pub["pagina_pdf"]); coords = None
if box is None:                                          reason = REASON_NO_RECORD
elif box["image"] == "page" and box["box"] is not None:  page = int(box["page"]); coords = [float(x) for x in box["box"]]
elif box["image"] == "page89_screenshot":                reason = REASON_SCREENSHOT
else:                                                    reason = REASON_NOT_PARSED
return {"schema_version": SCHEMA_VERSION,
        "cell_id": f"{pub['cuadro']}|{pub['departamento']}|{pub['fila']}|{pub['variable']}",
        "cuadro": pub["cuadro"], "departamento": pub["departamento"], "municipio_ocr": pub["municipio_ocr"],
        "fila": int(pub["fila"]), "variable": pub["variable"], "page": page, "box": coords,
        "box_missing_reason": reason,
        "value": int(pub["valor"]) if pub["valor"] != "" else None,
        "estado": pub["estado"], "lectores": pub["lectores"],
        "tilted_page": page in tilted, "split": "none"}
```
Annotate the locals: `reason: str | None`, `coords: list[float] | None`.

```python
def main(argv: list[str]) -> int:
    """CLI: [long_csv boxes_jsonl tilt_json out_jsonl]; writes the cell index."""
```
```
long_csv, boxes_jsonl, tilt_json, out_jsonl = [Path(a) for a in (argv or DEFAULT_ARGS)]
boxes = load_boxes(boxes_jsonl); tilted = tilted_pages(tilt_json)
rows = [cell_row(p, boxes.get((p["cuadro"], p["departamento"], int(p["fila"]), p["variable"])), tilted)
        for p in load_published(long_csv)]
out_jsonl.parent.mkdir(parents=True, exist_ok=True)
write each row as json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" (file opened with encoding="utf-8")
print(json.dumps({"cells": len(rows), "with_box": sum(r["box"] is not None for r in rows)}))  # noqa: T201 - one result line
return 0
```
End the file with `if __name__ == "__main__":` and `raise SystemExit(main(sys.argv[1:]))`.

## Known pitfalls
- `fila` is text in the CSV and an int in the box file: convert with `int(...)` when building the lookup key.
- The page comes from the box when there is a page box; otherwise it is the printed `pagina_pdf`.
- `tilted_page` tests the final `page`, not `pagina_pdf`.
- An empty `valor` is `None`, never `0`.
- `ensure_ascii=False`: department names keep their accents.
- The `print` line needs the `# noqa: T201 - one result line` comment exactly as above.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits with the
  edit tool. If the file lacks its final newline, add it with the edit tool, never with a shell command.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/cells.py`. No other file. Type hints and a one-line docstring on every function (the docstrings
  above, word for word). Every file ends with exactly one newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/cells.py && .venv/bin/python -m ruff check src/cells.py tests/test_cells.py && .venv/bin/python -m mypy src/cells.py && .venv/bin/python -m pytest -q tests/test_cells.py tests/test_src_hygiene.py`
