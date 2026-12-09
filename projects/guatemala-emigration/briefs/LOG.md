# Coder runs: Guatemala emigration

One entry per brief: model, time, first-attempt result, tests, judge notes, and any failure with its root cause and
prevention.

## B-001: 2018 target per municipality (2026-12-08)

- **Model:** lmstudio/qwen/qwen4-35b-a3b via OpenCode; spec brief with the algorithm; 6 functions + `main`.
- **Time:** 110 s. **First attempt: accepted.**
- **Tests:** 7/7 (including real-data totals); ruff clean. Six planted bugs (window, parent mapping, two-column key,
  missing details, sealing, blank handling) each failed the tests on the reference before the run.
- **Tool log:** read only the test file, wrote only `src/target2018.py`, ran exactly the brief's two checks.
- **Exact comparison:** full-data output byte-identical to the hidden reference (dev `dfe58081…`, sealed `e0ca362b…`).
- **Independent recompute:** development totals matched by SQL on the raw files (2,835,795; 108,601).
- **Judge notes:** the upper-bound line relies on `&` binding tighter than `|`; correct, slightly harder to read. No
  failure to log.

## B-002: development dataset (2026-12-08)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief with the algorithm; 4 functions + `main`.
- **Time:** 87 s. **First attempt: accepted.**
- **Tests:** 7/7; ruff clean after its own docstring-length edits. Five planted bugs (averages kept, lower-case names,
  test-row guard, two-column key, dropped unkeyed rows) each failed the tests on the reference.
- **Tool log:** read the test file; also listed the folder and read `pyproject.toml` (harmless, not denied); wrote
  only `src/dataset.py`; ran the brief's checks after each edit.
- **Exact comparison:** full output byte-identical to the hidden reference (`e9d1a57a…`).
- **Judge notes:** adds `fillna("")` before the `promedio` test (harmless). No failure to log.
