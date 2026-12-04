# Code audit (code-audit skill)

| | |
|---|---|
| Date | 2026-11-30 |
| Scope | `spike/src` (17 modules), `spike/tests` |
| Standard | `studio/skills/code-audit/SKILL.md`, Part 1 |

## Results after the fixes (B-012a1, a1b, a2, b, c)

| Check | Before | After | Pass |
|---|---|---|---|
| ruff, project rules | 0 | 0 | ✅ |
| mypy (`check_untyped_defs`) | 5 errors | 0 errors | ✅ |
| Coverage (lines, `spike/src`) | 95% | 95% | ✅ |
| bandit (medium or high) | 0 | 0 | ✅ |
| pip-audit | 0 known vulnerabilities | 0 known vulnerabilities | ✅ |
| radon complexity, grade C or worse | 3 (`validate` 14, `unknown_tests` 17, `sample_offer` 17) | 2, both accepted (below) | see below |
| ruff extended rules, source only | 172 (88 with the 110-character line length) | 62 | report only |

## Fixed

- **Type errors** in `forest.select` and `audit.unknown_tests`.
- **A wrong comment:** "Holm step-up" → step-down (the code was right).
- **`unknown_tests`** split into `_unknown_row`, `_holm` and `_annotate_unknown`; complexity 17 → B.
- **Named thresholds:** `HOLM_ALPHA`, `PSI_MAX`, `ADVERSARIAL_AUC_MAX`, `LOCKED_YEAR`, `STABILITY_MAX_DIFF`.
- **The `999` sentinel** repeated in 7 files → one `NEVER_CONTACTED_PDAYS`.
- **Planted-rule numbers** hard-coded in the generator (P1 payday window 5/3 days, P3 12-month lock-in)
  → `sealed/params.json` v0.5. They had been written into the code because the B-005 brief said so;
  that was the judge's mistake.
- **The project line length** set to 110 in `pyproject.toml`; long lines wrapped.
- **Unclear names** (`l`, and row dicts called `level`).

## Accepted, with reasons

| Finding | Where | Why it stays |
|---|---|---|
| Complexity C: `clean.validate` | One check per documented rule, in order | It reads as the data contract; splitting it would hide the order of the checks |
| Complexity C: `sampling.sample_offer` | The decision chain mirrors spec section 6 step by step | Its order is the specification; a test compares it with `p_accept` |
| N803/N806, capital variable names (`X`, `O`, `E`, `N`) | Matrices in forest, effects and leak code | ML convention for matrices |
| PLR0913/0917, many arguments | `run()` and CLI functions | Explicit inputs beat hidden configuration |
| PLR2004, magic values left | Age bands, the calendar month 12, statistical literals inside formulas | Named where they carry meaning; the rest are definitions |
| Inner import in `clustering._main` | Avoids an import cycle with `clean.py` | Commented in the code |
| CLI `main()` functions show lower coverage | They are tested through subprocesses, which coverage does not track | The behavior is tested (`test_cli`, `test_run_*`) |

## Open, for a later small brief

- 7 long lines and 1 one-letter name (`O`) in the generator and `clean.py`, files the cleanup didn't
  touch.
- 11 remaining magic values: review them one by one, and name those that carry meaning.

## Rule for future code

New code adds no extended-rule findings beyond the accepted categories. mypy stays at 0, enforced by a
test since B-012a1.
