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
