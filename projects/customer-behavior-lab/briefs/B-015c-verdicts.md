# Brief B-015c: verdicts and the build rule (effects.py)

## Goal
Spec amendment v0.6b: a bank-visible check that contains its exact value but can't exclude zero is reported as
"real but not visible in the data", not failed. Add three things to `spike/src/generator/effects.py`, replace
`public_report`, with targeted edits. Test: `spike/tests/test_generator_effects_b.py`. **Do not edit any test.**

## Files to read
- `spike/src/generator/effects.py`: only `judge`, `recoverability` and `public_report`.
- `spike/tests/test_generator_effects_b.py`. **Do not open any other file.** Don't `cd`.

## Edits
Replace the whole `public_report` function with this block (constant, two functions, then `public_report`):
```python
NOT_VISIBLE = "real but not visible in the data"


def verdict(r: dict) -> str:
    """Plain-language verdict for one contrast (spec section 14 and amendment v0.6b)."""
    if r["kind"] == "decoy":
        return "decoy silent" if r["passed"] else "decoy shows an effect"
    if not r["contains_exact"]:
        return "estimate wrong"
    if r["passed"]:
        return "visible" if r["kind"] == "observable" else "real"
    return NOT_VISIBLE if r["kind"] == "observable" else "not detectable"


def build_passed(results: dict, leak_passed: bool) -> bool:
    """The build passes when every pattern and decoy passes, every observable estimate contains its exact value
    (an observable that is real but not visible is reported, not failed: amendment v0.6b), and the leak alarm is quiet."""
    for r in results.values():
        if r["kind"] == "observable":
            if not r["contains_exact"]:
                return False
        elif not r["passed"]:
            return False
    return leak_passed


def public_report(results: dict) -> dict:
    """Strip effect sizes from results for a publicly shareable report."""
    pub = {}
    for name, r in results.items():
        pub[name] = {
            "kind": r["kind"],
            "passed": r["passed"],
            "contains_exact": r["contains_exact"],
            "excludes_zero": r["excludes_zero"],
            "cell": int(r["cell"]),
            "verdict": verdict(r),
        }
    return pub
```

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_effects_b.py -q` and `.venv/bin/ruff check spike`;
  both must pass.
