# Brief B-015d: the generator script uses the build rule (cli.py)

## Goal
Use `build_passed` and `NOT_VISIBLE` (added to `effects.py` by B-015c) in `spike/src/generator/cli.py`. Targeted edits
only. Test: `spike/tests/test_generator_cli.py`. **Do not edit any test.**

## Files to read
- `spike/src/generator/cli.py` only. **Do not open any other file.** Don't `cd`.

## Edits
1. In the `from .effects import (...)` list add `NOT_VISIBLE,` (first) and `build_passed,` (after `add_flags,`).
2. In `run`, replace `passed = all(r["passed"] for r in results.values()) and leak["passed"]` with
   `passed = build_passed(results, leak["passed"])`.
3. In `main`, replace the line `print(f"generated {n} customers; checks PASSED")` with:
```python
        hidden = [name for name, r in public["recoverability"].items() if r["verdict"] == NOT_VISIBLE]
        note = f"; {NOT_VISIBLE}: {', '.join(hidden)}" if hidden else ""
        print(f"generated {n} customers; checks PASSED{note}")
```

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_cli.py -q` and `.venv/bin/ruff check spike`;
  both must pass.
