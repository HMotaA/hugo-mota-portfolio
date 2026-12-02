# Brief B-015b: the inertia gate and 32 history messages (sampling.py)

## Goal
B-015a added `p_inertia` to `response.py`. Use it in `sample_offer` so a sampled customer who passes fit may stop at
inertia. One file, `spike/src/generator/sampling.py`, **small targeted edits**. Test:
`spike/tests/test_generator_sampling.py`. **Do not edit any test.**

## Files to read
- `spike/src/generator/sampling.py`: only the `from .response import (...)` block and `sample_offer`.
- `spike/tests/test_generator_sampling.py`. **Do not open any other file.** Don't `cd`.

## Edits
1. Add `p_inertia,` to the `from .response import (...)` list, in alphabetical order (after `p_fit,`).
2. In `sample_offer`, replace the decision branch
```python
    elif u["u_dec"] >= p_decide(state, offer, decide_ctx, params):
        reasons.append("declined")
        accepted = False
```
   with (one uniform for both gates, so no new random draw and every other draw stays the same):
```python
    elif u["u_dec"] >= p_inertia(params):
        reasons.append("inertia")
        accepted = False
    elif u["u_dec"] >= p_inertia(params) * p_decide(state, offer, decide_ctx, params):
        reasons.append("declined")
        accepted = False
```

3. Change the constant `HISTORY_MESSAGES = 16` to `HISTORY_MESSAGES = 32` (spec amendment v0.6b). Nothing else.

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_sampling.py spike/tests/test_generator_response.py -q`
  and `.venv/bin/ruff check spike`; both must pass. Other test files fail until the data is regenerated; expected.
