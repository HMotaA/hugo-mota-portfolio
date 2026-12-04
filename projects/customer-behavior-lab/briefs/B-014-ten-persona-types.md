# Brief B-014: persona types use 10 types

## Goal
The clustering selection rule was amended (amendment 2): the persona types are latent class analysis
with **10** types, not 12. Change one constant. All tests in `spike/tests/` must pass. Do not edit tests.

## Files to read
- Only `spike/src/persona_types.py`, line `N_TYPES = 12`. **Do not open other files.**

## How to work
- One targeted edit with the edit tool. Don't rewrite the file. Don't `cd`.

## Edit
`N_TYPES = 12` → `N_TYPES = 10` in `spike/src/persona_types.py`. Nothing else.

## Rules
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike`; both must pass.
