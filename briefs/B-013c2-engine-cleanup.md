# Brief B-013c2: engine clean-up (types and docstrings)

## Goal
`spike/src/simulator/engine.py` is correct and its output matches the reference exactly. Fix two quality
problems with **small targeted edits**; behaviour must not change. Tests: `spike/tests/test_code_quality_d.py`
and `spike/tests/test_simulator_engine.py`. **Do not edit any test.**

## Files to read
- `spike/src/simulator/engine.py` only. **Do not open any other file.** Don't `cd`.

## Edits
1. **Remove every `# type: ignore[...]` comment** in the file (there are six; mypy says none is needed).
   Where removing one would make mypy complain, fix the code instead (for example
   `if len(ordered) != int(np.prod(shape)):`). Don't add new ignores.
2. **Module docstring:** replace it with:
   ```
   """Decision A scenario engine (B-013c): 200 futures per persona type, regret and labels.

   A_t(o) = R_t(c, tau) * S_t(c, tau, k, l, r) + (1 - R_t(c, tau)) * B_t(c): the open rate times the
   yes-rate once opened, plus the call-back route for unopened messages. Every cell is drawn from its
   Beta posterior once per scenario; R is shared by every content option. Model uncertainty and thin
   data add noise on the logit scale.
   """
   ```
3. **`acceptance` docstring:** `"""A = R * S + (1 - R) * B for every offer: open rate, yes-rate once opened,
   call-back yes-rate. Shapes: R (n, T, C, Tau), B (n, T, C), S (n, T, C, Tau, K, L, Rt)."""`

## Rules
- Run `.venv/bin/python -m pytest spike/tests/test_code_quality_d.py spike/tests/test_simulator_engine.py -q`,
  `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy spike/src`; all must pass.
