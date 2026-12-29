# Plan: fixes from the final review

Cost to undo: costly. It changes public copy, published 2002 values and the audit cards.

**Status:** approved by Hugo, 2026-12-24, with every recommendation below ("Approve the plan"). Each merge still needs his word.
**Why:** the final review (`docs/plans/FINAL-REVIEW.md`) found 32 problems. The 6 privacy ones are merged (PR 36). This
plan covers the other 26, F6 to F30 and F32.

## At a glance

| Change | Now | After | Touches |
|---|---|---|---|
| A. Wrong or misleading claims (F6 to F17, F19) | Public pages hold false or loose sentences | Each sentence matches its report | README, site copy, results docs, model card |
| B. 2002 census values (F23, F32) | 15 rows in 5 tables miss their printed total | Each is corrected from the scan, or marked as INE's own error | `data/ine2002/`, `data/cells/index.jsonl`, `data/derived/`, checksums, extraction docs |
| C. Analyses promised, never run (F18, F20) | No output exists | Run under a rule committed first, and reported | `src/`, `reports/`, results docs |
| C. Audit cards (F21, F22) | Part 4's card fails its checker; three cards missing | All pass their checker, in the gate | `docs/ds-audit-*.md`, `.gates` |
| D. Code (F24 to F27, F30) | Runs can reuse stale results; no rebuild guide | Stale results refused; a "Reproduce" section; audit passes | `src/`, `scripts/`, tests, CI, README |
| E. Shared repository (F28, F29) | Old Pillow; loose CI settings | Pillow 13.0.0; actions pinned; secret scan | requirements, `.github/workflows/` |

**You decide:** (1) the order and the separate PRs, (2) how to correct the 2002 values, (3) what to do with scores that
used them, (4) Pillow, (5) the shared CI changes.

**What does not change:** every pre-registered result and verdict (B stops and asks if one would move), the locked test data, the suppression
rules, git history. PR 10 and the deployment stay as they are.

## A. Claims

- **Say what is counted.** The site says "someone abroad in 2018" but counts people who left in 2008 to 2018 and were
  still abroad. The board, map, legend and table all change. "73.0% left in 2013 to 2018" becomes 57.3% of everyone
  listed with a year, or says its base.
- **Correct two false statements:** 97% becomes 90% (419,025 of 464,597 households); "the other traits were not
  refitted" is replaced: 41 were. Without counting emigrants
  back, age 25 to 29 is 5.77, and services and housing survive Holm (descriptive).
- **Municipality types:** the site title becomes "No stable types", and the 2.1 ratio gets its interval, 0.91 to 3.62.
- **Add what is missing:** what the design could detect (gains of 0.70 to 1.31 points); the failed checks of the causal
  diagram; the scan reading and the assistant, with the bars they missed; credit to INE and the boundary sources.
- **Narrow or restate:** "holds under every check" is true of Part 2 only; education holds on one of two spatial graphs;
  the "Reading error" column names the row it did not test; the calibration slope; border distance per 15.9 km; the
  README's "every rule was committed before the result".
- **Recorded answer q038:** an editor's note. The recorded text is not edited.
- **Audit card, Parts 1 to 3:** the "pass" for the promised runs becomes "not yet run" now, not when C is done.

**Done means:** the claim check passes; every changed number is recomputed from its report by a second path; the site
passes `ui-audit` and `story-audit`.

## B. The 2002 values (its own PR, as the incident runbook asks)

- **What is wrong:** the extraction checked that columns add up, never that rows do. Adding the rows shows 15 that miss
  their printed total by 2 to 64. In Retalhuleu, 9 and 9 make both rows add up, and both scans show 9.
- **Model inputs:** three of the five tables hold some (Mayan language, farm work, dirt floors). In those tables the gaps
  are 3 to 11 per row, against totals of 1,305 to 29,424. Which cell is wrong is not known yet.
- **Steps:** read each of the 15 rows on the scans, without seeing our value; correct ours, or note INE's; add row totals
  as a permanent test.
- **If a model input changes:** stop, and bring you the size of the change before rerunning anything.
- **Frozen files:** `data/cells/index.jsonl` is pinned by hash in two pre-registrations. The old hash stays, and a dated
  amendment records the new one.
- **Scores that used these cells:** the reading desk counts 2 accepted cells as wrong, probably the Retalhuleu pair. The
  extraction scores and the error budget read the same file.

**Done means:** every row and column adds up or is listed as INE's own error; the checksums and amendments match.

## C. Missing analyses and audit cards

1. **Rule first.** One rule file fixes the three sensitivity runs, their reading and what counts as "the finding
   changed". It is committed before any run, and says that the main results were already known.
2. **Three runs, on Part 1's comparison and Part 2's theme models, development departments only:** without the
   municipalities affected by later splits (7 of the 9 promised, since 2 are in test departments); departures in 2009 to
   2018; the upper bound for undeclared years. A finding "changed" when its sign flips, its 95% interval starts or stops
   including 0, or a model clears or loses the 0.5-point bar. The columns already exist in `data/derived/`, so no microdata
   is read.
3. **Published output:** coefficients and comparisons only, no municipal rows, and the suppression tests must pass.
4. **Part 4:** publish the Brier scores and reliability curves; say whether the network's convergence warning fired.
5. **Not run, said plainly:** emigrants per 1,000 people, each theme's gain beyond earlier emigration, PC1 loadings.
6. **Cards:** repair Part 4's; write the extraction, desk and assistant cards; add all of them to the gate. The
   extraction rule gets a dated amendment for H2.

**Done means:** each run is reproduced by a hidden reference; a changed finding is reported as changed, in the README
too if it touches one of its five findings.

## D. Code

- A saved partial run is refused when its inputs changed. `summaries` stops on a missing count.
- One "Reproduce" section in the README. The suppression audit runs in CI.
- The code audit's failures are each fixed, or proposed to you for acceptance with a reason. The local model writes `src/`; I write the tests.

## E. Shared repository (its own PR)

- Pillow 12.3.0 has 4 known vulnerabilities; 13.0.0 fixes 3. The scan reading must give the same output after it.
- CI: pin actions, install with hashes, add a secret scan and Dependabot. 11 of the 13 failures are in the Customer
  Behavior Lab's workflow, so this touches another project.

## Tests

- **Copy:** each corrected number gets a test that reads its report; putting the old sentence back must fail.
- **2002 values:** a test adds every row and column. It fails today on the 15 rows and must pass after.
- **Stale runs:** change one input value and the run must refuse; unchanged inputs must resume.
- **Cards:** a card with a missing row must fail; the repaired ones pass.

## Stress test

| Tried | Found | Done about it |
|---|---|---|
| Pre-mortem: a sensitivity run overturns a finding | Likely for education or border distance, already marked weak | The rule fixes the reading first; changes are reported |
| Pre-mortem: a new output exposes hidden counts again | Real risk: the runs use municipal counts | No municipal rows; the attack test is extended to any new score |
| Assumption: the runs need no microdata | Verified: the columns are in `data/derived/README.md` | None needed |
| Assumption: only two 2002 values are wrong | False: 15 rows miss their total | B covers all 15 |
| Assumption: no model uses the wrong values | True for table A5; not known for A2, A8 and D5 | B stops and asks if an input changes |
| Assumption: the Pillow update leaves scan output unchanged | Not verified | Compared before merging; if it differs, E stops |
| Counter-argument: correct the text and skip the runs | Quicker, but the audit card would still claim checks that never ran | Keep the runs; A ships first, so wrong claims don't wait |
| Edge users: readers of the live copy | They see wrong sentences until A merges | A goes first |

**Kill criterion:** if C is not merged by 2027-01-31, whatever it still lacks (runs, Part 4 scores, cards) is published as
"promised, not done" and the project closes without it.

## Open decisions (recommendation first)

1. **Five small PRs, in the order A to E.** The wrong claims are public now, so they go first. The alternative is one
   large PR, which would hold them back.
2. **Correct a 2002 value only when the scan and the row total agree;** otherwise leave it and mark it doubtful. The
   alternative is to fix only the two known values.
3. **Keep the published extraction, desk and error-budget scores, with a dated note.** Rescoring after seeing the answer
   is weaker evidence. The alternative is to show both.
4. **Update Pillow to 13.0.0.** It is an install, so it needs your yes. The alternative is to accept the risk in writing.
5. **Fix the shared CI settings, last.** 11 of the 13 are in the Customer Behavior Lab's workflow. The alternative is to
   fix only this project's 2.

## Cold review

- **2026-12-23, EGM implementation-readiness agent** (Claude, same family as the author): 0 blockers, 5 major, 3 minor.
- **Fixed:** all 8. The corrections got their own PR and full file list; the row totals are used; the runs name their
  models, the 7 of 9 municipalities and what "changed" means; missing details and decisions were added.
- **Found while checking it:** F32, the 13 further rows.
- **Declined:** none.
