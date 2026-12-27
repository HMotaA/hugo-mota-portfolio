# Proposal: a variance check in the studio's `ds-audit` skill

Cost to undo: cheap. One revert in the studio repository restores it, no data or published number changes, and
`test_fit_gate.py` would show it broke.

**Status: proposed on 2026-12-26, not applied.** The studio is another repository; nothing there has been changed.

| Change | Now | After | Touches |
|---|---|---|---|
| C2 in `SKILL.md` | The success flag, iterations and gradient count as evidence of convergence | The flag alone never passes C2: the criterion is scored again on a coarse grid of SDs, or a second method reaches the same answer | `skills/ds-audit/SKILL.md` |
| C3 in `SKILL.md` | "Variance components at 0" is a finding; an unread variance may be a flag | An unread variance is a **fail**. An SD near 0 is a fail until a second method agrees | `skills/ds-audit/SKILL.md`, `templates/audit-card.md` |
| The table of fits | None | `audit/fits.csv`, one row per variance component, with the columns this project uses | new `templates/fits.csv` |
| A script behind C2 and C3 | `fit_warnings.py` reads warnings; a fit that lies gives none | `fit_gate.py`, from this project's `scripts/fit_gate.py`, with the folders and paths as arguments | new `scripts/fit_gate.py`, `scripts/test_fit_gate.py` |
| The check on the card | `card_check.py` accepts a C3 flag that says "not checked" | A C2 or C3 pass or flag must cite `audit/fit_gate.out` ending in PASS; n/a needs a fit without variances | `scripts/card_check.py`, `scripts/test_card_check.py` |
| A helper for new fits | None | `variance_check.R`, from this project's `src/variance_check.R`, run right after each fit | new `scripts/variance_check.R` |

You decide: (1) whether an unread variance becomes a fail in every project. Recommended: yes, because here it was a flag
and the push went through. (2) Whether cards already accepted are checked again. Recommended: only when their project is
next touched.

**What does not change:** the other rows of the card, the locked rubric and its calibration, and cards of models without
variances.

## Why

`bam(fREML, discrete = TRUE)` lost a department SD (0.02, best 0.60) and reported convergence. It printed no warning, so
C1 passed. The card said that the variances had not been read, and a flag with its disclosure lets a push through.

## Done means

- The skill's tests plant the real row (SD 0.02, criterion 25 units short) and see it fail; a clean table passes.
- `card_check.py` fails a card whose C3 flag says the variances were not read.
- The studio's `CHANGELOG.md` and failure log name the fault, and `cline/sync.sh` has run.

## What could go wrong

| Risk | Answer |
|---|---|
| The table is filled by hand, so a false number passes | The helper prints the SDs, and the cold audit (row G) opens three rows against the logs |
| "Near 0" (0.05) is a log-odds scale; an outcome in small units would always look near 0 | That only asks for a second method. The limit becomes an argument |
| Fits that take hours cannot be repeated on a grid | One better point is enough to stop. A `not_checked` row still needs its SD and a reason |
| Projects without R | The gate is Python and reads only the table; the helper is optional |
| The two copies drift apart | This project's gate line would call the studio's script, and its own copy would be deleted |
