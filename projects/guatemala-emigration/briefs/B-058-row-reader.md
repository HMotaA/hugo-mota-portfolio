# Brief B-058: whole-row baseline reader, pure functions (spec brief, algorithm given in full)

## Goal
Create `src/row_reader.py` with the constants and the 4 functions below. The tests in `tests/test_row_reader.py`
must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_row_reader.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`, `extraction/`, `contracts/`,
  `scripts/`** or any other file in `src/`.
- Never open, list or run anything on real data. The judge writes and runs the runner script.

## Context
M1 T-111. A baseline reader: instead of one number per image, the local model sees the whole printed row of a table
and replies with every number in it, left to right. This module holds the pure parts: group the cells of each
printed row, compute the row's strip box, parse the model's reply strictly, and map the numbers to the cells by
position. Each index row is a dict with at least `cell_id` (str), `cuadro` (str), `page` (int), `departamento` (str),
`fila` (int) and `box` (a list `[left, top, right, bottom]` as shares of the page, or None). Index rows also carry
`value`, the true number: **never read `value`** (a test checks the output does not depend on it).

## What you import
`re`, `collections.defaultdict`, `typing.Any`. Nothing else.

## Constants (copy exactly)
```python
PAD = 0.004
KEY = ("cuadro", "page", "departamento", "fila")
ROW_REPLY = re.compile(r"^(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\s+(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+))*$")
TOKEN = re.compile(r"[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+")
```
Use `[0-9]`, never `\d`: in Python `\d` also matches full-width digits such as "１", which the tests refuse.

## Functions (exact signatures and docstrings)

```python
def row_groups(index_rows: list[dict[str, Any]], cell_ids: set[str]) -> dict[str, list[dict[str, Any]]]:
    """Return {row key: the row's cells sorted left to right} for rows with a wanted cell and every cell boxed."""
```
1. Build `rows = defaultdict(list)`; for each `r` in `index_rows`, append `r` to `rows["|".join(str(r[k]) for k in KEY)]`
   (so the key looks like `"A3|70|Zacapa|2"`).
2. Make `out = {}`. For each key and its `cells` in `rows.items()`: keep the row only if **any** cell's `cell_id` is
   in `cell_ids` **and all** cells have `box is not None`. A kept row's value is
   `sorted(cells, key=lambda c: (c["box"][0], c["cell_id"]))`. A kept row keeps every one of its cells, wanted or
   not.
3. Return `out`. Never change the input dicts.

```python
def strip_box(cells: list[dict[str, Any]]) -> tuple[float, float, float, float]:
    """Return the union of the cells' boxes, widened PAD page widths left and right, within 0..1."""
```
Return, in this order: `max(0.0, min(left) - PAD)`, `min(top)`, `min(1.0, max(right) + PAD)`, `max(bottom)`, where
left, top, right and bottom are `box[0]`, `box[1]`, `box[2]` and `box[3]` over all `cells`.

```python
def parse_row(text: str) -> list[int]:
    """Return the reply's numbers left to right, or [] unless it is only numbers like 12,345 or 7 split by spaces."""
```
`t = text.strip()`; if `ROW_REPLY.match(t)` is None, return `[]`; else return
`[int(x.replace(",", "")) for x in TOKEN.findall(t)]`.

```python
def map_row(cells: list[dict[str, Any]], values: list[int]) -> dict[str, int | None]:
    """Return {cell id: value} by position when the counts match, else every cell None."""
```
If `len(values) != len(cells)`, return `{c["cell_id"]: None for c in cells}`. Otherwise return
`{c["cell_id"]: v for c, v in zip(cells, values, strict=True)}`.

## Known pitfalls
- A row with even one cell whose `box` is None is dropped whole: its numbers cannot be mapped by position.
- Sort by the left edge, not by `cell_id` and not in input order (the tests list cells out of order).
- Any reply with words, a dot, a comma not followed by exactly three digits, a dash or a full-width digit gives `[]`.
- No prints, no files, no network: these are pure functions.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits with the
  edit tool. If the file lacks its final newline, add it with the edit tool, never with a shell command.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/row_reader.py`. No other file. Do not edit any test. Type hints and a one-line docstring on every
  function (the docstrings above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/row_reader.py && .venv/bin/python -m ruff check src/row_reader.py tests/test_row_reader.py && .venv/bin/python -m mypy src/row_reader.py && .venv/bin/python -m pytest -q tests/test_row_reader.py tests/test_src_hygiene.py`
