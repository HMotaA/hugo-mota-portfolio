# Brief B-066: raise the explainer's token cap (exact-code fix brief, edit of an existing file)

## Goal
In `src/desk_explain.py`, change one line as below. The tests in `tests/test_desk_explain.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/desk_explain.py` (the file you edit)
- `tests/test_desk_explain.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `runs/`, `extraction/`, `contracts/`**
  or any other file in `src/`.
- **Never call the LM Studio server and never run any script under the scripts folder**; the judge does.

## Context
M3 T-303, fix. The model spends its tokens on hidden reasoning before it answers; with a cap of 300 every reply was
empty. Measured replies took up to 4,163 tokens, so the rule's Amendment 1 sets the cap to 10,000.

## Edit (one targeted edit with the edit tool; never rewrite the file)
Replace the line
```python
MAX_TOKENS = 300
```
with exactly
```python
MAX_TOKENS = 10000  # Amendment 1 of docs/prereg-desk.md: measured replies took up to 4,163 tokens
```

## How to work
- One edit with the edit tool, then run the checks. Run commands from the current folder; don't `cd`. Keep your
  reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/desk_explain.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only edit `src/desk_explain.py`; no other file, inside or outside the repo. Change nothing else in it.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/desk_explain.py && .venv/bin/python -m ruff check src/desk_explain.py tests/test_desk_explain.py && .venv/bin/python -m mypy src/desk_explain.py && .venv/bin/python -m pytest -q tests/test_desk_explain.py tests/test_src_hygiene.py`
