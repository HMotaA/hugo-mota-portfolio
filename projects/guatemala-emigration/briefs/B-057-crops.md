# Brief B-057: cell crops of the 2002 report (spec brief, algorithm given in full)

## Goal
Create `src/crops.py` with the constants, the 4 functions and `main` below. The tests in `tests/test_crops.py` must
pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_crops.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`, `extraction/`, `contracts/`** or any
  other file in `src/`. The test imports the method's crop function from another folder; you do not need to open
  it, its rule is copied below.
- **Never run `main` or `python -m src.crops`** on real files; the judge runs it.

## Context
M1 T-104. Each row of the cell index has a box `[left, top, right, bottom]` as shares of the page. This module cuts
two crops per cell: a 64x150 grey crop, right-aligned, from the page rendered at scale 2.2 (the method's rule), and a
plain grey crop of the same box from the page rendered at scale 4.4. Every box is first widened 0.004 page widths to
the right so a thin last digit is not cut.

## What you import
`hashlib`, `json`, `sys`, `collections.defaultdict`, `pathlib.Path`, `typing.Any`, `numpy as np`,
`from PIL import Image`. Nothing else.

## Constants (copy exactly)
```python
H_ROWS, W_COLS = 64, 150
RIGHT_MARGIN = 0.004
DEFAULT_ARGS = ["data/cells/index.jsonl", "data/work/mh/png", "data/work/mh/png44", "data/cells/crops"]
```

## Functions (exact signatures and docstrings)

```python
def crop_box(box: list[float]) -> tuple[float, float, float, float]:
    """Return the box widened to the right by RIGHT_MARGIN page widths (at most 1.0)."""
```
`return box[0], box[1], min(1.0, box[2] + RIGHT_MARGIN), box[3]`

```python
def crop_22(im: Image.Image, b: tuple[float, float, float, float]) -> np.ndarray:
    """Return the 64x150 uint8 crop, right-aligned and centred vertically on white (export_cells.crop)."""
```
Copy this algorithm exactly (`int(...)`, never `round`):
```
w_px, h_px = im.size
c = np.asarray(im.crop((int(b[0] * w_px), int(b[1] * h_px), int(b[2] * w_px), int(b[3] * h_px))).convert("L"))
out = np.full((H_ROWS, W_COLS), 255, np.uint8)
h, w = min(c.shape[0], H_ROWS), min(c.shape[1], W_COLS)
top = (H_ROWS - h) // 2
out[top : top + h, W_COLS - w :] = c[:h, c.shape[1] - w :]
return out
```

```python
def crop_44(im: Image.Image, b: tuple[float, float, float, float]) -> np.ndarray:
    """Return the plain grey crop of the box from the 4.4-scale page, unscaled."""
```
`w_px, h_px = im.size`; return `np.asarray(im.crop((int(b[0] * w_px), int(b[1] * h_px), int(b[2] * w_px),
int(b[3] * h_px))).convert("L"))`.

```python
def crop_name(cell_id: str) -> str:
    """Return the crop's file stem: the first 20 hex digits of the SHA-256 of the UTF-8 cell id."""
```
`return hashlib.sha256(cell_id.encode("utf-8")).hexdigest()[:20]`

```python
def main(argv: list[str]) -> int:
    """CLI: [index_jsonl png22_dir png44_dir out_dir]; writes s22/ and s44/ PNG crops and crops.sha256."""
```
```
index, png22, png44, out = [Path(a) for a in (argv or DEFAULT_ARGS)]
by_page: dict[int, list[dict[str, Any]]] = defaultdict(list)
for each line of index.read_text(encoding="utf-8").splitlines(): row = json.loads(line);
    if row["box"] is not None: by_page[row["page"]].append(row)
hashes = []
for page in sorted(by_page):
    im22 = Image.open(png22 / f"p{page:03d}.png"); im44 = Image.open(png44 / f"p{page:03d}.png")
    for row in by_page[page]:
        b = crop_box(row["box"])
        for scale, arr in (("s22", crop_22(im22, b)), ("s44", crop_44(im44, b))):
            rel = f"{scale}/p{page:03d}/{crop_name(row['cell_id'])}.png"
            path = out / rel; path.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(arr).save(path, format="PNG")
            hashes.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {rel}")
hashes.sort(key=lambda h: h.split("  ", 1)[1])
(out.parent / "crops.sha256").write_text("\n".join(hashes) + "\n", encoding="utf-8")
print(json.dumps({"cells": sum(len(v) for v in by_page.values()), "files": len(hashes)}))  # noqa: T201 - one result line
return 0
```
End the file with `if __name__ == "__main__":` and `raise SystemExit(main(sys.argv[1:]))`.

## Known pitfalls
- Pixel edges use `int(...)` (truncation), as the method did; `round` gives different crops.
- A crop wider than 150 px keeps its **right** part; a crop taller than 64 px keeps its top 64 rows.
- `crops.sha256` goes in the **parent** of the output folder, two spaces between hash and path, sorted by path.
- Rows whose `box` is `None` get no crop and are not counted.
- The `print` line needs the `# noqa: T201 - one result line` comment exactly as above.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits with the
  edit tool. If the file lacks its final newline, add it with the edit tool, never with a shell command.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/crops.py`. No other file. Type hints and a one-line docstring on every function (the docstrings
  above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/crops.py && .venv/bin/python -m ruff check src/crops.py tests/test_crops.py && .venv/bin/python -m mypy src/crops.py && .venv/bin/python -m pytest -q tests/test_crops.py tests/test_src_hygiene.py`
