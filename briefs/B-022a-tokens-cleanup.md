# Brief B-022a: tokens.py clean-up (exact-code brief)

## Goal
Apply the two changes below to `spike/src/site_export/tokens.py` with small targeted edits (the edit tool). They are
the specification. The tests in `spike/tests/test_site_tokens.py` must pass. **Do not edit any test.**

## Files to read
- `spike/src/site_export/tokens.py`
- **Do not open any other file.** Don't `cd`: run every command from the current folder.

## Change 1: `srgb_to_linear` has the same channel parsing twice
Replace the whole `if len(digits) == 6: ... else: ...` block (both branches) with:
```python
    r_s, g_s, b_s = (int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4))
    alpha = int(digits[6:8], 16) / 255 if len(digits) == 8 else 1.0
```
Keep `digits = hex_colour[1:]`, the nested `to_linear` and the return line as they are.

## Change 2: `render_ts` must always write the type lists
The brief said these lines are always written. Replace everything from the line
`    # blank line + typeColor / typeDim (only when keys are present)` down to (not including) `    # trailing newline`
with:
```python
    # blank line + typeColor / typeDim (always written: a missing type colour must fail the site's typecheck)
    parts.append("")
    parts.append("/** Index 0 is type 1, index 9 is type 10. */")
    parts.append("export const typeColor = [" + ", ".join(f'color["type-{t}"]' for t in range(1, 11)) + "] as const;")
    parts.append("export const typeDim = [" + ", ".join(f'color["type-{t}-dim"]' for t in range(1, 11)) + "] as const;")

```

## Rules
- Edit only `spike/src/site_export/tokens.py`. Then regenerate with `.venv/bin/python -m spike.src.site_export.tokens`
  (the output must not change).
- These must pass: `.venv/bin/python -m pytest spike/tests/test_site_tokens.py -q`, `.venv/bin/ruff check spike`,
  `.venv/bin/python -m mypy spike/src`.
