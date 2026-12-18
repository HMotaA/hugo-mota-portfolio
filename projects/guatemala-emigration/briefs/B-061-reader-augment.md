# Brief B-061: training augmentations for the reader network (spec brief, edit of an existing file)

## Goal
Add the constants and the one function below to `src/reader_data.py`, which exists already. The tests in
`tests/test_reader_augment.py` and `tests/test_reader_data.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/reader_data.py` (the file you edit)
- `tests/test_reader_augment.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`, `extraction/`, `contracts/`** or any
  other file in `src/`.

## Context
M2 T-202. During training each crop is changed a little at random so the network sees blur, thicker ink, a small
tilt, JPEG loss and a few pixels cut at the edges, as real scans do. The changes come from a seeded generator, so a
run can be repeated. The function draws exactly six random numbers per call, always all six, in the order below.

## Edits (small, targeted, with the edit tool; never rewrite the file)
1. In the imports: add `import io` after `import hashlib`, and change `from PIL import Image` to
   `from PIL import Image, ImageFilter`.
2. Insert these constants on the line before `DEFAULT_ARGS = [` (copy exactly):
```python
BLUR_SIGMA = (0.0, 1.2)
INK_BLEED = 0.3
TILT_DEGREES = 2.0
JPEG_QUALITY = (40, 95)
EDGE_CUT_PX = 4
MIN_KEEP_PX = 8
```
3. Insert this function between `prepare` and `load_cells`, with two blank lines on each side:

```python
def augment(gray: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Return a uint8 copy of the crop with seeded blur, ink bleed, tilt, JPEG loss and edge cuts (training only)."""
```
Exactly these steps, in this order:
```
if gray.ndim != IMAGE_NDIM or gray.shape[0] == 0 or gray.shape[1] == 0:
    raise ValueError(f"crop must be a non-empty 2-D array, got shape {gray.shape}")
sigma = float(rng.uniform(BLUR_SIGMA[0], BLUR_SIGMA[1]))
bleed = bool(rng.random() < INK_BLEED)
angle = float(rng.uniform(-TILT_DEGREES, TILT_DEGREES))
quality = int(rng.integers(JPEG_QUALITY[0], JPEG_QUALITY[1] + 1))
left = int(rng.integers(0, EDGE_CUT_PX + 1))
right = int(rng.integers(0, EDGE_CUT_PX + 1))
img = Image.fromarray(gray.astype(np.uint8), mode="L")
if sigma > 0:
    img = img.filter(ImageFilter.GaussianBlur(radius=sigma))
if bleed:
    img = img.filter(ImageFilter.MinFilter(3))
img = img.rotate(angle, resample=Image.Resampling.BILINEAR, expand=False, fillcolor=255)
buf = io.BytesIO()
img.save(buf, format="JPEG", quality=quality)
buf.seek(0)
out = np.asarray(Image.open(buf).convert("L"), dtype=np.uint8)
if out.shape[1] - left - right >= MIN_KEEP_PX:
    out = out[:, left : out.shape[1] - right]
return out.copy()
```

## Known pitfalls
- All six draws happen on every call, before any image work, even when a step does nothing (sigma 0, no bleed).
- `rng.integers` excludes its upper end: hence `+ 1` for quality (40 to 95) and for each edge cut (0 to 4).
- `MinFilter` (not `MaxFilter`) thickens dark ink on a white page; the rotation fills new corners with white (255).
- Return `out.copy()`: `np.asarray` of an image can be read-only.

## How to work
- Small targeted edits with the edit tool; never rewrite the whole file. Run commands from the current folder;
  don't `cd`. Keep your reasoning short.

## Rules
- Only edit `src/reader_data.py`. Change nothing already in it. Every file ends with a newline. Type hints and the one-line docstring above, word
  for word.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/reader_data.py && .venv/bin/python -m ruff check src/reader_data.py tests/test_reader_augment.py && .venv/bin/python -m mypy src/reader_data.py && .venv/bin/python -m pytest -q tests/test_reader_augment.py tests/test_reader_data.py tests/test_src_hygiene.py`
