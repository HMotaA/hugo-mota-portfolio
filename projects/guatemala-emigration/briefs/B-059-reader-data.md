# Brief B-059: training cells for the reader network (spec brief, algorithm given in full)

## Goal
Create `src/reader_data.py` with the constants, the 4 functions and `main` below. The tests in
`tests/test_reader_data.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_reader_data.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`, `extraction/`, `contracts/`** or any
  other file in `src/`.
- **Never run `main` or `python -m src.reader_data`** on real files; the judge runs it.

## Context
M2 T-202. A small network will learn to read the printed numbers of the scanned 2002 report from cell crops. This
module picks the cells it may train on (verified cells with a crop, on train or validation pages only), turns each
value into its printed text ("942,348"), turns text into network targets, and turns a crop into a fixed-size input
array. It refuses to run if any cell of an evaluation set sits on a page it would train on.

## What you import
`hashlib`, `json`, `sys`, `pathlib.Path`, `typing.Any`, `numpy as np`, `from PIL import Image`, and
`from __future__ import annotations` as the first import. Nothing else.

## Constants (copy exactly)
```python
ALPHABET = "0123456789,"
HEIGHT, WIDTH = 32, 160
IMAGE_NDIM = 2
WEIGHTS = {"verificado": 1.0, "verificado A1": 1.0, "verificado A4": 1.0}
SET_FILES = ("representative", "hard_set", "columns_test", "columns_validation")
DEFAULT_ARGS = ["data/cells/index.jsonl", "data/eval/page_split.json", "data/eval"]
```

## Functions (exact signatures and docstrings)

```python
def label_text(value: int) -> str:
    """Return the printed form of a cell value: digits with a comma every three digits."""
```
If `isinstance(value, bool) or not isinstance(value, int) or value < 0`: raise
`ValueError(f"value must be a non-negative int, got {value!r}")`. Otherwise `return f"{value:,}"`.

```python
def encode(text: str) -> list[int]:
    """Return the CTC targets of a label: ALPHABET position plus one (0 is the blank)."""
```
For each character: if it is not in `ALPHABET`, raise `ValueError(f"character {ch!r} is not in the alphabet")`;
else append `ALPHABET.index(ch) + 1`. Return the list (empty for empty text).

```python
def prepare(gray: np.ndarray) -> np.ndarray:
    """Return a HEIGHT x WIDTH float32 array in [0, 1]: the crop resized to HEIGHT rows, right-aligned on white."""
```
```
if gray.ndim != IMAGE_NDIM or gray.shape[0] == 0 or gray.shape[1] == 0:
    raise ValueError(f"crop must be a non-empty 2-D array, got shape {gray.shape}")
h, w = gray.shape
new_w = max(1, min(WIDTH, round(w * HEIGHT / h)))
img = Image.fromarray(gray.astype(np.uint8), mode="L").resize((new_w, HEIGHT), Image.Resampling.BILINEAR)
out = np.ones((HEIGHT, WIDTH), dtype=np.float32)
out[:, WIDTH - new_w :] = np.asarray(img, dtype=np.float32) / 255.0
return out
```

```python
def load_cells(
    index: list[dict[str, Any]],
    pages: dict[str, str],
    set_cells: dict[str, set[str]],
    split: str,
    drop_a1: bool = False,
) -> list[dict[str, Any]]:
    """Return the trainable cells of one split, sorted by cell id; raise if any evaluation page sits in it."""
```
`index` rows have keys `cell_id`, `page` (int), `box` (list or None), `value` (int or None), `estado` (str).
`pages` maps a page number as a string to "train", "validation" or "test". `set_cells` maps a name in `SET_FILES`
to a set of cell ids (a name may be missing: treat it as empty). Exactly these steps, in this order:
```
if split not in ("train", "validation"):
    raise ValueError(f"split must be 'train' or 'validation', got {split!r}")
page_of = {row["cell_id"]: row["page"] for row in index}
guarded = SET_FILES if split == "train" else ("representative", "hard_set", "columns_test")
for name in guarded:
    for cell_id in sorted(set_cells.get(name, set())):
        page = page_of.get(cell_id)
        if page is not None and pages.get(str(page)) == split:
            raise ValueError(f"page {page} holds {name} cell {cell_id} and is a {split} page")
out = []
for row in index:
    skip the row if pages.get(str(row["page"])) != split, or row["box"] is None, or row["value"] is None
    skip the row if not str(row["estado"]).startswith("verificado")
    key = str(row["estado"]).split(":")[0]
    if key not in WEIGHTS: raise ValueError(f"unknown estado {row['estado']!r} for {row['cell_id']}")
    skip the row if drop_a1 and key == "verificado A1"
    name = hashlib.sha256(row["cell_id"].encode("utf-8")).hexdigest()[:20]
    append {"cell_id": row["cell_id"], "page": row["page"], "crop": f"s44/p{row['page']:03d}/{name}.png",
            "text": label_text(row["value"]), "weight": WEIGHTS[key]}
return sorted(out, key=lambda c: c["cell_id"])
```

```python
def main(argv: list[str]) -> int:
    """CLI: [index_jsonl page_split_json eval_dir]; prints cell counts and id hashes per split."""
```
```
index_path, split_path, eval_dir = [Path(a) for a in (argv or DEFAULT_ARGS)]
index = [json.loads(line) for line in index_path.read_text(encoding="utf-8").splitlines()]
pages = json.loads(split_path.read_text(encoding="utf-8"))["pages"]
set_cells: dict[str, set[str]] = {}
for name in SET_FILES:
    ids: set[str] = set()
    for line in (eval_dir / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        ids.update(rec["cell_ids"] if "cell_ids" in rec else [rec["cell_id"]])
    set_cells[name] = ids
result: dict[str, Any] = {}
for split in ("train", "validation"):
    cells = load_cells(index, pages, set_cells, split)
    joined = "\n".join(c["cell_id"] for c in cells).encode("utf-8")
    result[split] = len(cells)
    result[f"{split}_sha256"] = hashlib.sha256(joined).hexdigest()
print(json.dumps(result))  # noqa: T201 - one result line
return 0
```
End the file with `if __name__ == "__main__":` and `raise SystemExit(main(sys.argv[1:]))`.

## Known pitfalls
- `True` is an `int` in Python: `label_text(True)` must raise.
- `prepare` uses `round` (not `int`) for the new width, and `/ 255.0` (not 256).
- Cells are right-aligned: the white padding is on the **left**.
- The ids hash joins ids with `"\n"` and no trailing newline.
- The guard checks every set name for "train", but only the three test-side sets for "validation": the validation
  column set is meant to lie on validation pages.
- The `print` line needs the `# noqa: T201 - one result line` comment exactly as above.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits with the
  edit tool. If the file lacks its final newline, add it with the edit tool, never with a shell command.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/reader_data.py`. No other file. Type hints and a one-line docstring on every function (the
  docstrings above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/reader_data.py && .venv/bin/python -m ruff check src/reader_data.py tests/test_reader_data.py && .venv/bin/python -m mypy src/reader_data.py && .venv/bin/python -m pytest -q tests/test_reader_data.py tests/test_src_hygiene.py`
