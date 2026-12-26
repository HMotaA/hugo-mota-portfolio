# Coder runs: Guatemala emigration

One entry per brief: model, time, first-attempt result, tests, judge notes, and any failure with its root cause and
prevention.

**Standing rule (Hugo, 2026-12-14):** briefs for heavy jobs follow `docs/rule-compute.md`: parallel across cores,
sized by memory, room left for Qwen, no needless disk writes, the same answers as a serial run.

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

## B-002: development dataset (2026-12-08)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief with the algorithm; 4 functions + `main`.
- **Time:** 87 s. **First attempt: accepted.**
- **Tests:** 7/7; ruff clean after its own docstring-length edits. Five planted bugs (averages kept, lower-case names,
  test-row guard, two-column key, dropped unkeyed rows) each failed the tests on the reference.
- **Tool log:** read the test file; also listed the folder and read `pyproject.toml` (harmless, not denied); wrote
  only `src/dataset.py`; ran the brief's checks after each edit.
- **Exact comparison:** full output byte-identical to the hidden reference (`e9d1a57a…`).
- **Judge notes:** adds `fillna("")` before the `promedio` test (harmless). No failure to log.

## B-003: 2018 centres, distances and neighbours (2026-12-08)

- **Model:** lmstudio/qwen/qwen4-35b-a3b (65,536-token context, 4 parallel slots); spec brief with the algorithm;
  6 functions + `main`.
- **Time:** 900 s, **time limit hit (exit 142).** The file was complete at 324 s; it was accepted on judgment, as B-005
  was in the portfolio.
- **What happened:** the write step used 12,859 reasoning tokens, which OpenCode keeps in the history (input rose from
  20,233 to 35,622 tokens). Every later request failed with LM Studio's "Context size has been exceeded", and OpenCode
  retried until the limit. The coder never ran the brief's final checks.
- **Tests:** 8/8 and ruff clean, run by the judge. Nine planted bugs (weighting, parent mapping, joined parts, no
  clip, no cos-latitude, degrees, directed edges, blanks, an outcome column read) each failed the tests on the
  reference before the run.
- **Tool log:** read the test file; listed the folder and read `pyproject.toml`; wrote only `src/geo2018.py`; one edit.
- **Exact comparison:** full output byte-identical to the hidden reference (`2ea1ffdb…`, `ccd2a4aa…`).
- **Failure (F-019 candidate, `too-much-context`):** root cause: a brief with numeric geometry invites long reasoning,
  and the loaded context is shared by 4 slots; nothing stops the run when the provider reports a full context.
  Prevention, proposed to the owner: `run_coder.sh` stops at the first "Context size has been exceeded" and reports
  it, instead of retrying to the time limit; geometry-heavy briefs give the exact formulas (as this one did) and
  stay at 4 or fewer functions.

## B-004: theme indices (2026-12-08)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief with the algorithm; 5 small functions (sized after F-019).
- **Time:** 25 s. **First attempt: accepted.** It ran its own final checks.
- **Tests:** 7/7; ruff clean. Seven planted bugs (sample SD, no anchor flip, NaN skipped, fit on all rows,
  re-standardised new rows, PC2, first numerator only) each failed the tests on the reference; PC2 first slipped
  through and a direction test was added before the run. Writing the tests also caught a reference bug: pandas `sum`
  turned a missing input into a share of 0 (`min_count` added).
- **Tool log:** read the test file; listed `src`, `tests`, and checked that two data files exist (harmless); wrote only
  `src/themes.py`; ran the two checks.
- **Exact comparison:** the full development index table is identical to the hidden reference's.

## B-005: outcome-free checks of the causal diagram (2026-12-08)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; **exact-code brief** (the statistics are pre-registered decisions, so the
  code is the specification); 5 functions + `main`.
- **Time:** 58 s. **First attempt: accepted.** Ran its own final checks.
- **Tests:** 7/7; ruff clean. Eight planted bugs (no intercept, ICC not floored, power ignoring the conditioning set,
  row bootstrap, Holm only on powered rows, low power counted as a pass, no p floor, unadjusted failures) each failed
  the tests on the reference. One test error of mine (a hand-computed ICC, 1/3 for 2/3) was fixed before the run.
- **Tool log:** read the test file, wrote only `src/dagchecks.py`, ran the checks.
- **Exact comparison:** source identical to the reference; `reports/dag_checks.csv` identical to the reference output.

## B-006: per-theme multilevel models and stability (2026-12-08)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; **exact-code brief** (every modelling choice is pre-registered); two files
  (`src/part2.py`, 6 functions; `src/glmm.R`).
- **Time:** 60 s. **First attempt: accepted.** Ran its own final checks.
- **Tests:** 6/6; ruff clean. 13 planted bugs (no z-score, sample SD, mean for the department-level column, no
  department means, subsets with replacement, 0.5 sign rule, interval-only stability, wrong label, no municipality
  effect, no department effect, two wrong covariance choices) each failed the tests on the reference. The covariance
  plants slipped through at first; the reference SE and SDs on synthetic data were pinned before the run.
- **Tool log:** read the test file, wrote only the two files, ran the checks.
- **Exact comparison:** `part2.py` identical to the reference; `glmm.R` identical except a missing final newline (added
  by the judge). Full-data output compared after the official run.

## B-007 to B-010: prediction comparison (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; four **exact-code briefs** run one after another, each with its own test
  file committed with it (F-016): B-007 fold frames and baselines (6 functions), B-008 model (c) in R, B-009 models
  (d) and (e) (4 functions), B-010 scores and comparison (4 functions).
- **Time:** 29 s, 41 s, 47 s, 41 s. **All accepted on the first attempt**; each ran its own final checks.
- **Tests:** 6, 2, 4 and 7. Planted bugs caught: 8/8, 9/9, 9/11, 8/8 (after fixes below). Not caught, accepted:
  the boosting stop rule `>=` vs `>` (differs only on an exact deviance tie) and 3 vs 10 GP restarts (same optimum on
  the test data); the exact comparison covers both.
- **Test gaps found by planting, fixed before the runs:** the municipality and department variances of (c) were
  absorbed by the spatial term on a synthetic line (departments interleaved, noise raised); the comparison rule
  needed uneven folds, a gain exactly at the threshold and a seed-sensitive interval. One expected value of mine was
  wrong (a bootstrap quantile, 1.5 for 1.125) and was corrected with its derivation.
- **Tool logs:** each wrote only its files and ran the checks; B-008 made one edit and B-007 did not read the test file.
- **Exact comparison:** all source identical to the reference except `glmm_pred.R`'s missing final newline (second
  time after B-006; added by the judge). The four output files of the full run are byte-identical to the reference.
- **Judge's own failure:** the first reference run used 6 processes that each started a full set of BLAS threads
  (load average 112); stopped after 27 minutes before writing any result. `compare.main` now sets one math thread
  per worker. Lesson proposed for the studio skills.

## B-011: spatial step (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, two files (`src/spatial.py` 5 functions, `src/spatial.R`).
- **Time:** 57 s. **First attempt: accepted.** Ran its own final checks.
- **Tests:** 6/6; ruff clean. 12 planted bugs caught (no cap, one-way links, unweighted rows, no isolation check,
  p without +1, two-sided p, wrong seed stream, no centring, no cap in R, no department effect, wrong covariance, no
  spatial term). Two expected values of mine were wrong before the run (Moran's I on a 4-chain is 0.4, not 1/3).
- **New brief rule tried: "every file ends with a newline".** The coder checked its files' last bytes and added the
  newline to the R file itself; both files are identical to the reference.
- **Judge's own failure:** I planted bugs into `src/spatial.R` while the reference run read that same file; the run
  was killed and rerun from a scratch copy of the script. Rule: never edit files a running job reads.

## B-012: second readings of the comparison (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 3 functions + `main`. **Time:** 19 s. **First attempt:
  accepted**; it ran its final checks (did not open the test file).
- **Tests:** 4/4; 6 planted bugs caught after adding a tie check (the name tie-break first slipped through).
- **Exact comparison:** source identical to the reference; official outputs equal the prototype readings.

## B-013: step 9, opening the test departments once (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 6 functions + `main`. **Time:** 70 s. **First attempt:
  accepted.** Tool log: read the test file, wrote `src/step9.py` once, ran pytest, ruff and a final-newline check.
- **Tests:** 8/8; ruff clean. 18 planted bugs, 18 caught (seed stream, overlap and column checks, sort, department
  restore, pooling, GP variant and seed, gain sign and absolute value, `<=` vs `<`, max vs mean, `>=` vs `>`,
  conclusion swap, run-once guard, train/test swap for model c).
- **Dry run:** `dry_run_brief.py` only lints diff briefs; the brief's own commands were run by hand on a scratch
  worktree of the brief's commit with the brief's code block: 8 passed, ruff clean, file ends with a newline.
- **Exact comparison:** source identical to the hidden reference.

## B-014: number of mixture types (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 5 functions. **Time:** 41 s. **First attempt: accepted.**
- **Tests:** 7/7; ruff clean. 20 planted bugs, 19 caught; the one missed (`spawn(5)` for `spawn(6)`) is not a bug,
  because NumPy's spawned children do not depend on how many are spawned. A first pass missed 3 more (start counts and
  seed streams that do not change results on easy data); a spy test on the calls closed them.
- **Dry run:** the brief's code block and commands on a scratch worktree of its commit: 7 passed, ruff clean.
- **Exact comparison:** source identical to the hidden reference.

## B-015: municipality types (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 3 functions + `main`. **Time:** 44 s. **First attempt:
  accepted.** Tool log: read the test file, wrote the file once, ran pytest and ruff.
- **Tests:** 6/6; ruff clean. 18 planted bugs, 18 caught after strengthening (a first pass missed 6: seed and
  resample choices invisible on 3-row groups, median vs mean on symmetric values, unstandardised inputs, and test rows
  numbered by raw label; a 12-row fixture, asymmetric values and spies on the fit and numbering closed them).
- **Dry run:** the brief's code block and commands on a scratch worktree of its commit: 6 passed, ruff clean.
- **Exact comparison:** source identical to the hidden reference.

## B-016: k = 5 nearest-neighbour graph (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 1 function + `main`. **Time:** 43 s. **First attempt:
  accepted.** Tool log: read the test file, wrote the file once, ran pytest and ruff.
- **Tests:** 8/8; ruff clean. 11 planted bugs, 10 caught. The one missed (`quicksort` for `stable`) is equivalent
  here: NumPy sorts arrays this small by insertion sort, and the real graph has no ties at the 5th neighbour. A first
  tie test missed 2 plants, because the tied point's choice did not change the edge set; a 5-point fixture where it
  does closed them. My first expected k = 2 edge list was wrong; the reference was right.
- **Dry run:** the brief's code block and commands on a scratch worktree of its commit: 8 passed, ruff clean.
- **Exact comparison:** source identical to the hidden reference.

## B-017: seed sensitivity (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 5 functions + `main`. **Time:** 52 s. **First attempt:
  accepted.** Tool log: read the test file, wrote the file once, ran pytest and ruff.
- **Tests:** 10/10; ruff clean. 26 planted bugs, 24 caught; the 2 missed are equivalent (`s + 0`, and a spawn count,
  which NumPy's children do not depend on). A first pass missed 3 more (the `>=` at an interval bound, the 0.97
  coverage cut, unstandardised inputs); a boundary fixture, a slope-bound fixture and a check on the fitted inputs'
  means closed them.
- **Dry run:** the brief's code block and commands on a scratch worktree of its commit: 10 passed, ruff clean.
- **Exact comparison:** source identical to the hidden reference.
- **Runs:** `ari` 19 s; `gp` 2 min 52 s on 9 workers (108 GP fits), with thread variables set before Python started.

## B-018: residual checks (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 4 functions + `main`. **Time:** 91 s. **First attempt:
  accepted.** Tool log: read the test file, wrote the file once, ran pytest and ruff.
- **Tests:** 8/8; ruff clean. 16 planted bugs, 16 caught after strengthening. A first pass missed "curvature from the
  raw p-value instead of Holm"; a planted weak curvature (raw p 0.005, Holm 0.08) closed it.
- **Dry run:** the brief's code block and commands on a scratch worktree of its commit: 8 passed, ruff clean.
- **Exact comparison:** source identical to the hidden reference.
- **Run:** 52 s; R run with `LANGUAGE=en`, stderr kept, scanned by `fit_warnings.py`: no warnings in 12 fits.

## B-019: R in English, stderr kept (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 1 function. **Time:** 20 s. **First attempt: accepted.**
  It wrote the file without a final newline, saw it, added one with `printf`, and re-ran the checks.
- **Tests:** 6/6, against real `Rscript` (an English warning even with `LANGUAGE=es`; the log appends; a warning
  without a log; failure raises with R's message; environment kept). 10 planted bugs, 10 caught.
- **Dry run:** the brief's code block and commands on a scratch worktree: 6 passed, ruff clean. The first attempt to
  start the coder was refused by `run_coder.sh` because the repo had uncommitted work (the guard working).
- **Exact comparison:** source identical to the hidden reference.

## B-020: every R call through rlog (2026-12-09)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; diff brief across 3 files (2 edits each). **Time:** 3 min 58 s, most of it
  the tests' three real R fits. **First attempt: accepted.** 9 edits rather than 6, with the same end result. The
  reads, glob and grep stayed inside the three files and `src/`.
- **Tests:** `tests/test_r_calls.py` (no direct `subprocess` in `src/` outside `rlog.py`; each call site writes the
  named log) plus the three modules' existing tests.
- **Dry run:** `dry_run_brief.py` (the diff applies; the brief's commands pass on the reference).
- **Exact comparison:** all three files identical to the reference.
- **Brief rule check:** a refactor across 3 files goes against "one file each" (F-006). It worked here because
  every change was an exact diff of 2 lines per file. Logged as an exception, not a new rule.

## B-021: household rebuild for Parts 3 and 4 (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief (DuckDB SQL), 5 functions. **Time:** 1 min 40 s.
  **First attempt: accepted.** Wrote the file once, ran the checks, added the final newline, re-ran them.
- **Tests:** 7, on an 11-household fixture worked out by hand plus one tie-out on the real files (every household in
  both versions; emigrant flags per development municipality equal Part 1's target in all 266).
- **Planted bugs:** 24; 22 caught. My first fixture missed 8, all boundaries (identity tie, ages 9/10 and 59/60, PCP15
  22/23, 2 children, the unlisted path into the upper bound). Fixed by 4 more households and 2 more members. The 2
  left are equivalent on the real data, checked: no household that said "no" lists or reports an emigrant, and no
  crosswalk child crosses a department.
- **Reference bug found before the brief:** a household with nobody present in 2008 got no row, and its missing size
  fell into "7+". `coalesce` added; none on the real data, one in the fixture.
- **Exact comparison:** source identical to the hidden reference. The tool log shows one write and the checks only.

## B-022: latent class analysis by EM (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 7 small functions. **Time:** 37 s. **First attempt:
  accepted.** One write, the checks, the final newline, the checks again.
- **Tests:** 10 (draw order, a log-joint and a posterior by hand, BIC parameter count, recovery of known classes
  from exact expected counts, log-likelihood never falls, the stop rule on both sides of TOL, the iteration cap, the
  floor, best-of-starts with the first winning a tie, the weighted ARI against sklearn on expanded households).
- **Planted bugs:** 15; 14 caught. The first tests missed a missing renormalisation after the floor (rows summed to
  1 + 1e-10 and `allclose` passed); the check is now exact to 1e-13. The one left is equivalent (class sizes are
  rescaled to sum to 1 on the next line).
- **Exact comparison:** source identical to the hidden reference.

## B-023: household types, rule for k and shares (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 6 functions. **Time:** 51 s. **First attempt:
  accepted.** Read the test, wrote the file once, ran the checks, added the final newline.
- **Tests:** 8, with spies on `lca.fit`, `lca.posterior` and `stability` (seed stream and child per k and per refit,
  starts, the same rng after the resample, BIC's n, smallest type by households, the floor of 1,000).
- **Planted bugs:** 20; 20 caught after two fixes to my tests. The first spy's median always landed on 1.0, and the
  first share fixture had 2 municipalities, so every seed and every quantile gave the same interval.
- **Exact comparison:** source identical to the hidden reference.

## B-024: household types runner (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 6 functions. **Time:** 48 s. **First attempt:
  accepted.** One write, the checks; nothing else.
- **Tests:** 6 (numbering through `types_of`, the share frame per run and sample, profiles, schooling, the
  agglomerative check, and `main` with spies on `select` and `fit`).
- **Planted bugs:** 16; 16 caught after two fixes to my tests: the first fixture gave every run the same types and
  the same household total, so four plants (wrong fit reused, unlisted filter dropped, wrong total, a hard-coded ARI)
  passed.
- **Exact comparison:** source identical to the hidden reference; the real-data run is the judge's (about 20 min).

## B-025: emigrant cross-tabulations (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 4 functions. **Time:** 35 s. **First attempt:
  accepted.**
- **Tests:** 7, including every age-band edge (14/15, 17/18, 29/30, 44/45, age 0), every year edge (2007 out,
  2012/2013, 9999), primary and complementary suppression traced by hand, and a real-data tie-out (150,278 emigrants
  in 2008–2018 and 10,609 with year 9999, equal to Part 1's development totals in all three tables).
- **Planted bugs:** 18; 18 caught. My first suppression test had a wrong expected answer (the cascade went further
  than I traced); replaced by a table whose result I traced completely.
- **Decision (disclosed in the results doc):** development departments only. The design names no sample; the 4 test
  departments stay locked for Part 4 and are added after its final evaluation.
- **Exact comparison:** source identical to the hidden reference.

## B-026: look-alike counts library (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 6 functions. **Time:** 39 s. **First attempt:
  accepted.** One read of the test, one write, the checks.
- **Run note:** the first start was refused by `run_coder.sh` (exit 4, uncommitted `reports/emigrantes/`), as it
  should be; committed, then started again. Not a coder failure.
- **Tests:** 7 (national share and rural share, strict "above" for high types, Hungarian matching by household weight,
  the refits' seeds and column reordering via spies, expected counts on households without an emigrant, suppression
  at the minimum).
- **Planted bugs:** 14; 14 caught. My first high-types fixture had a wrong expected answer (a type above the share I
  had not noticed); fixed before the brief.
- **Exact comparison:** source identical to the hidden reference.

## B-027: look-alike runner and decision-4 label (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 5 functions. **Time:** 60 s. **First attempt:
  accepted.** One read of the test, one write, the checks.
- **Tests:** 6 (type-ordered posterior, profile per type, the label's strict tests, the wide table with intervals and
  suppression, `main` with spies on the fit and the refits, and the no-high-type path).
- **Planted bugs:** 17; 17 caught.
- **Decisions in this code (disclosed in the results doc):** development municipalities only (the 2018 outcome of the
  test departments stays locked); "at least 50" applies to the look-alike count itself; the per-municipality total
  goes through complementary suppression with the type cells; the 2002 Education index is rebuilt from
  `dataset_dev.csv` (equal to Part 3.1's values in all 266 municipalities, largest difference 0).
- **Exact comparison:** source identical to the hidden reference.

## B-028: Part 4 person-year cells and the year-9999 imputation (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 5 functions. **Time:** 48 s. **First attempt:
  accepted.** One write, the checks.
- **Tests:** 7 on a 4-household hand fixture (ages 9/10 and 59/60, departure at 60, 2007, 9999, a child who left
  under 10, a collective member, the crosswalk child, the national fallback), the imputation order and window over
  20 seeds, and `main` compared cell by cell with a fresh rebuild.
- **Planted bugs:** 20; 17 caught. The 3 left are equivalent code: `spawn(3)[0]` and `spawn(6)[0]` give the same
  child; the event's age filter repeats the row filter; a 2007 departure has no rows from 2008 on. My first fixture
  missed the draw order, the in-window count and a missing rebuild in `main`; tests strengthened before the brief.
  Two of my hand-worked expected rows were wrong (a child at home in 2018; two people sharing an age band) and were
  corrected against a recount.
- **Exact comparison:** source identical to the hidden reference.

## B-029: Part 4 model frame (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 3 functions. **Time:** 29 s. **First attempt:
  accepted.**
- **Tests:** 5, including Part 2's inputs reproduced exactly when every municipality is in development, and the fit
  and standardisation using development rows only. **Planted bugs:** 8; 8 caught.
- **Exact comparison:** source identical to the hidden reference.

## B-030: Part 4 logistic model in R (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, one R script. **Time:** 30 s. **First attempt:
  accepted.**
- **Tests:** 5, through `Rscript` on synthetic cells from a known logistic model: held-out predictions equal the
  fixed part (random intercepts 0) within 0.004, one or two smooth terms, fit-only mode, row order, a held-out frame
  missing the first levels.
- **Planted bugs:** 9; 7 caught. The 2 left are equivalent: R drops a duplicated formula term, and mgcv's `predict`
  matches factor levels by name, so the explicit `levels =` is a safeguard the tests keep pinned.
- **Exact comparison:** source identical to the hidden reference.

## B-031: Part 4 scores, calibration and the winner rule (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 6 functions. **Time:** 37 s. **First attempt:
  accepted.**
- **Tests:** 7 (clipped log loss, calibration slope and intercept on exact counts, the limits at their edges, the
  ratio-of-sums bootstrap, both arms of the rule, order and qualification). **Planted bugs:** 15; 13 caught. The 2
  left are equivalent (groupby already sorts; one `integers` call draws the same numbers as successive calls). One
  real gap was found and closed before the brief: no case had a large mean gain with an interval crossing 0.
- **Exact comparison:** source identical to the hidden reference.

## B-032: Part 4 gradient boosting and MLP ensemble (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 6 functions. **Time:** 61 s. **First attempt:
  accepted.**
- **Tests:** 5 (levels, codes with unseen values, one-hot, weighted rows, both models' pre-registered settings, seeds,
  and recovery of a known model). **Planted bugs:** 10; 10 caught.
- **Exact comparison:** source identical to the hidden reference.

## B-033: Part 4 bake-off pieces (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 5 functions. **Time:** 62 s. **First attempt:
  accepted.**
- **Tests:** 8 (seeds, the R model through `Rscript`, a non-converged fit stopping the run, boosting equal to a
  direct fit, the MLP seeds and mean, the inner split and map, the map, deciles). **Planted bugs:** 13; 12 caught;
  the one left is equivalent (`spawn(18)` and `spawn(19)` give the same child). Two real gaps closed before the
  brief: no test for a non-converged R fit, and departments already sorted in the fixture.
- **Exact comparison:** source identical to the hidden reference.

## B-034: Part 4 bake-off runner (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 3 functions. **Time:** 52 s. **First attempt:
  accepted.**
- **Tests:** 6 with a fake fit (folds and resume, per-fold recalibration, development only, the outputs, the
  comparison recomputed from the saved folds, the comparison seed, disqualification after a failed recalibration).
- **Planted bugs:** 10; 10 caught after three fixes to my tests: a model still outside the limits after
  recalibration was not disqualified, the comparison could use raw predictions, and the seed was not pinned. With 4
  departments there are only 256 resamples, so the percentiles barely depend on the seed; a spy on `draws` pins it.
- **Exact comparison:** source identical to the hidden reference.

## B-035: Part 4 R calls through run_rscript (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-edit brief, 3 edits. **Time:** 35 s. **First attempt: accepted.**
- **Why:** the full gate failed `test_r_calls.py::test_no_direct_subprocess`. B-033's `part4_folds.py` (my reference,
  copied exactly by Qwen) called `subprocess.run` itself and dropped R's warnings, against the project rule from
  B-020 that every R call goes through `rlog.run_rscript`. **Root cause (mine, not the coder's):** before B-031 to
  B-034 I ran only each brief's own test file on the reference, not the full suite, although coder-brief already
  says to (F-009). The dry run runs only the brief's commands, so it could not see it. The bake-off had started on
  this code; it was stopped before any fold finished and restarted after the fix with `R_STDERR_LOG` set.
- **Tests:** the logistic test now checks that the R log gets its header; the convergence test fakes `run_rscript`.
- **Exact comparison:** source identical to the hidden reference.

## B-036: Part 4 published crossings (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 4 functions. **Time:** 58 s. **First attempt:
  accepted.**
- **Tests:** 7 (constants and window, grouped weighted means, both primary thresholds at their edges, complementary
  suppression by rows, by a single column and on ties, an absent combination, the table with refit percentiles and
  an override mask). **Planted bugs:** 15; 14 caught; the one left is equivalent (an absent cell is already empty).
  One real gap closed: no case failed on events alone.
- **Process gap found and closed:** one of my expected answers was wrong, and the planting tool still reported 15 of
  15 because it never ran the clean code first. It now refuses unless the unplanted code passes.
- **Exact comparison:** source identical to the hidden reference.

## B-037: Part 4 final fit and department-cluster refits (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 5 functions. **Time:** 45 s. **First attempt:
  accepted.**
- **Tests:** 5 (stream-4 draws, distinct levels for a department drawn twice, routing of each model and the
  single-MLP seed, the child-18 map, refits with stream-5 seeds, the map, float32 files and resume). **Planted
  bugs:** 13; 13 caught. The full suite was run on the reference before the brief (255 passed, 1 skipped).
- **Exact comparison:** source identical to the hidden reference.

## B-038: Part 4 logistic odds ratios in R (2026-12-13)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, one R script. **Runs:** 2.
- **Run 1 (29 s): rejected.** The script matched the reference except for the final newline. **Root cause (brief
  writer):** "end the file with a newline" had no check behind it for R files; ruff only sees Python. **Prevention:**
  `tests/test_src_hygiene.py` checks every `src/*.py` and `src/*.R`, and the final run includes it.
- **Run 2 (59 s): accepted after the judge reverted one out-of-scope edit.** My first version of the guard failed on
  the clean repo (the empty `src/__init__.py`). I read its "1 failed" as the planted case and committed it. Qwen then
  rewrote `src/__init__.py` to make it pass, outside its one allowed file; `git status` showed it and the judge
  reverted it. **Root cause (mine):** I checked the guard by hand instead of with the planting tool, which now refuses
  a failing baseline. **Prevention:** guards go through `plant.py` like every test. The guard now accepts empty
  files; clean passes, both plants (no newline, two newlines) fail.
- **Tests:** 2 (terms without the intercept, estimates near a known model, OR and bounds from estimate and SE, the
  two random intercepts; the SE recomputed by a plain statsmodels GLM, ratio within 0.8-1.25). **Planted bugs:** 6;
  6 caught after adding the GLM recomputation (a variance in place of the SE first passed).
- **Exact comparison:** `src/part4_coef.R` identical to the hidden reference.

## B-039: Part 4 final outputs runner (2026-12-14)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 4 functions. **First attempt: accepted** (the first
  call was refused because ReelSaver had a model loaded; a retry loop started it once ReelSaver was idle).
- **Tests:** 7 (development frame, the run in order with the map, refits and coefficients, resume, the
  not-recalibrated path, the R call and a non-converged fit, the crossings' window and override). **Planted bugs:**
  12; 12 caught after adding the override test (the first set missed a dropped override).
- **Process slip (mine):** while the run was queued I wrote B-040's test file into the repo, against "the repo must
  not change while the coder runs". The tool log shows Qwen never read it, and the output is identical, so there
  was no effect. **Prevention:** while a coder run is queued or running, new tests are written in the scratchpad
  and copied in after the judge's commit.
- **Exact comparison:** source identical to the hidden reference.

## B-040: Part 4 robustness runs (2026-12-14)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 4 functions. **Time:** 56 s. **First attempt:
  accepted.**
- **Tests:** 5 (the map per frame, run (a)'s mask matched as text with absent groups hidden, combining across
  imputations, the extended model for logistic and the winner, run (b) combined, masked and resumable, the
  sensitivity frame, an unknown mode). **Planted bugs:** 14; 14 caught after one real fix: the run (b) test
  computed its expected values with the module's own `combine`, so a median in place of the mean moved both sides.
  The expected values are now recomputed directly, and the imputations are skewed so mean and median differ.
- **Exact comparison:** source identical to the hidden reference.

## B-041: Part 4 locked departments (2026-12-14)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 2 functions. **First attempt: accepted.** The brief
  told it never to run the module itself (it opens the locked data); the tool log shows only the tests and lint.
- **Tests:** 3 (locked cells only, inputs from the development-only PCA fit and z-scores, which differ from a pooled
  fit; the run with map, scores, crossing 1 and the refusal of a second opening; the not-recalibrated path).
  **Planted bugs:** 7 valid; 7 caught. One fixture fix: a constant prediction makes the calibration GLM drop its
  constant, which real predictions never are.
- **Exact comparison:** source identical to the hidden reference.

## B-042: housing and appliances per household type (2026-12-14)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 5 functions. **First attempt: accepted.**
- **Tests:** 6 on hand-built raw files (yes, no and outside-the-base codes; a floor shared by a dwelling's two
  households; a dwelling with no row; 2008 patterns with a household absent in 2008; development only; patterns
  matched as text; a pattern without a type; a duplicated dwelling stops the run). **Planted bugs:** 14; 14 caught
  after adding the duplicate-dwelling test.
- **Exact comparison:** source identical to the hidden reference; `reports/tipos_hogares/bienes.csv` from Qwen's
  code is byte-identical to the reference's full-data run. Type totals equal Part 3's (1,340,650 / 1,030,548 /
  464,597). Recomputed by a separate raw-file query: remittances 8.3% and earth floor 26.0% of the 2,835,795
  development households, both equal.

## B-043: run (b)'s imputation fits in parallel (2026-12-14, Hugo's request)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief (a diff applied with 5 targeted edits), 124 s. **First
  attempt: accepted.**
- **Tests:** 4 new: parallel output byte-identical to serial on imputations that differ in rows and events, with
  the early fits finishing last; two fits provably in progress at once (a 2-party barrier); a leftover part file is
  not taken as done and a failed fit leaves no finished file; the workers argument checked. **Planted bugs:** 8; 7
  caught; the miss (allowing 0 workers) is equivalent, because the thread pool refuses 0 itself. The first version
  missed results gathered out of order; the fixture's imputations were made to differ, as real ones do.
- **Dry run:** caught a lint error in my own test (the scratchpad copy had no ruff settings); fixed before the run.
- **Exact comparison:** source identical to the hidden reference. Tool log: 2 reads (the brief's two files), 5 edits
  to `src/part4_robust.py`, the brief's checks; nothing outside scope.

## B-044: the amended final map (amendment 1) and parallel refits (2026-12-14)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief (diff), 2 large edits. **First attempt: accepted.**
- **Tests:** `pooled_map` checked through the binomial score equations (an independent property, not a refit the
  same way) and against a planted map; it reads every fold and the named column; `final_map` uses `FOLDS_DIR` and
  never the inner fit; parallel refits equal serial ones; two refits in progress at once; per-refit temp folders;
  part files and failures. **Planted bugs:** 12; 12 caught. Full suite with the reference: 286 passed.
- **Exact comparison:** source identical to the hidden reference. **Tool log:** read the test and the module, 2
  edits, then pytest and ruff chained in one command, both passing. (Corrected: the first version of this entry
  said ruff was not run; the judge had read the tool log cut at 90 characters. The audit now prints whole commands.)

## B-045: refit workers in the Part 4 output runner (2026-12-14)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief (diff), 2 edits. **First attempt: accepted.**
- **Tests:** an optional 9th argument sets the workers (default 1); other argument counts refused. **Planted bugs:**
  4; 3 caught; the miss (accepting too few arguments) is equivalent, as the unpacking raises the same error.
- **Exact comparison:** source identical to the hidden reference. **Tool log:** 1 read, 2 edits, pytest and ruff
  chained; nothing outside scope.

## B-046: each refit deletes its own temp files once saved (2026-12-14)

- **Why:** the amended final run left 200 temp folders of 1.2 GB (240 GB) under `sealed/`, inside the iCloud-synced
  Documents folder. Root cause: B-044's reference gave each parallel refit its own temp folder (the serial version
  reused one) and never removed it; no test looked at disk use. Hugo approved moving the folder to the Trash.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief (diff), 3 edits, 90 s. **First attempt: accepted.**
- **Tests:** a finished refit removes only its own `tmp/{b:03d}` (a second refit running at the same time still has
  its files); a failed refit keeps its folder. **Planted bugs:** 3; 2 caught; the miss (deleting before the rename)
  is equivalent.
- **Exact comparison:** source identical to the hidden reference. **Tool log:** 1 read, 3 edits, pytest then ruff;
  nothing outside scope.

## B-047: robustness fits delete their temp files (2026-12-14)

- **Why:** the same leftover as B-046: each run (b) imputation and each extended or sensitivity fit kept about 1.2 GB
  of CSV files in `workdir/.../fit`.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief (diff), 2 edits, 127 s. **First attempt: accepted.**
- **Tests:** every mode removes each fit's `fit` folder after predicting; 23 fits, 16 output files unchanged.
  **Planted bugs:** 2; 1 caught; the miss (removing the whole per-fit work folder) is equivalent, since nothing else
  lives there.
- **Exact comparison:** source identical to the hidden reference. **Tool log:** 2 reads, 2 edits, pytest and ruff
  chained; nothing outside scope.

## B-048: the gap map of plan step 10 (2026-12-15)

- **Why:** P3 T-P307 (HANDOFF v2). Rule first: `docs/rule-gap-map.md`, committed before any output.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief (signatures, constants, algorithm as comments), 4 functions plus
  `main`, 165 s. **First attempt: accepted.**
- **Tests:** 15 (16 with the hygiene test), synthetic prediction rows shaped like `predicciones.csv`. **Planted bugs:**
  9; 8 caught at first, the ninth (dropping zero counts from the summary) after a test that every key is present.
- **Comparison:** spec brief, so outputs, not source: on the real prediction files the coder's `gap_map.csv` and
  `gap_map_resumen.json` are byte-identical to the hidden reference's. The source differs only in wording (module
  docstring, error messages) and in building the table column by column.
- **Tool log:** 4 calls (2 reads, 1 write, 1 shell). `log_audit.py` flags the single shell call twice ("names src",
  "reaches /opt/anaconda3"): that call is the brief's own required final run, so both are expected, not escapes.

## B-049: the spatial stability refits runner (2026-12-15)

- **Why:** P3 T-P308 (ds-audit E1 open item). Rule first: `docs/rule-spatial-stability.md`.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief, 3 functions plus `main`, 180 s. **First attempt: accepted.**
- **Tests:** 12, with a stub fitter (no R). **Planted bugs:** 7; 6 caught. The seventh (writing the result directly
  instead of a part file then a rename) is an atomicity property a test cannot see; reviewed by reading instead.
- **Comparison:** the source differs from the reference only in wording and an inline lambda for the pool call.
- **Tool log:** 4 calls. `log_audit.py` flags the brief's own final command (expected, as in B-048).

## B-050: municipal remittance share (2026-12-15)

- **Why:** P3 T-P305 (the municipal `PCH15` share). Rule first: `docs/rule-remittances.md`, revised the same day
  before the module existed (1,000-household base; complementary step per set).
- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief, 4 functions plus `main`, 443 s (sharing the model with another
  session's run). **First attempt: accepted.**
- **Tests:** 10 (11 with hygiene). **Planted bugs:** 14 over the two rule versions, all caught.
- **Comparison:** on the real household file the summary is byte-identical; the table is equal value for value. The
  bytes differ because the reference wrote the yes-count as a decimal (a reference slip); the coder kept integers.
- **Tool log:** 5 calls; only the expected final-command finding.

## B-052: suppression audit across published tables (2026-12-15)

- **Why:** P3 T-P305a. Rule first: `docs/rule-suppression.md` (D-33).
- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief, 4 functions plus `main`, 188 s. **First attempt: accepted.**
- **Tests:** 14 (15 with hygiene), planting a hidden cell under a published total, a cross-table subtraction, a
  lone hidden cell in a set, a hidden cell with no relation, inconsistent shown cells, and a clean look-alike.
  **Planted bugs:** 10; 9 caught. The tenth (not dropping duplicate fine cells) gives the same ranges, so it is
  equivalent.
- **Comparison:** on the real tables the coder's `reports/suppression_audit.json` is byte-identical to the
  reference's. Real-data plants: a lone hidden test municipality is reported recoverable (exit 1); an event count of 9
  in `cruce_4.csv` is reported under its minimum (exit 1).
- **Tool log:** 6 calls (one glob of `src/*.py`, names only); only the expected final-command finding.

## B-051 and B-051a: full-covariance check of the municipality types (2026-12-15)

- **Why:** P3 T-P308 (ds-audit C5 open item). Rule: `docs/rule-full-cov.md`, with a disclosed early look (BUILD-LOG).
- **Model:** lmstudio/qwen/qwen4-35b-a3b. B-051: spec brief, 4 functions plus `main`, 97 s. B-051a: exact-code brief
  (one line: the shares also as CSV, because `interval_check` reads CSV sources only), 55 s. **Both first attempt.**
- **Tests:** 9, plus assertions added for B-051a. **Planted bugs (B-051), run after the coder (a step missed before
  the run, caught while writing this entry):** 7; 6 caught at first. Leaving the full labels at 0/1 instead of 1/2
  passed every test; an assertion on the type numbers now catches it. The coder's code shifts them.
- **Comparison:** on the real data `full_cov.csv` and `full_cov_resumen.json` are byte-identical to the reference's
  (before and after B-051a); the B-051a diff equals the brief's. One difference in kind: the coder looks up the
  diagonal types with `reindex` (a missing municipality would become a blank) where the reference raises; every
  development municipality is present, so the outputs agree. Noted, not changed.
- **Tool log:** only the expected final-command finding.

## B-053: reading the spatial stability refits (2026-12-15)

- **Why:** P3 T-P308 (the summary half; B-049 is the runner). Rule: `docs/rule-spatial-stability.md`.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief, 3 functions plus `main`, 147 s. **First attempt: accepted.**
- **Tests:** 8 (9 with hygiene), synthetic refit folders. **Planted bugs:** 8, all caught (the own-terms filter after
  a replant: the first plant's text did not match the reference, so it never ran).
- **Comparison:** the source differs only in wording, type hints and one list comprehension for `isin`. The output
  comparison on the real refits waits for the 4,000-fit run to finish.
- **Tool log:** 6 calls; only the expected final-command finding.

## B-049a: the refit runner catches R errors through `src/rlog.py` (2026-12-15)

- **Failure (brief writer's):** B-049's brief told the runner to catch `subprocess.CalledProcessError`, which breaks
  the project rule that only `src/rlog.py` uses `subprocess` (`tests/test_r_calls.py::test_no_direct_subprocess`,
  B-020). The brief's final run named only its own test files, so neither the coder nor the dry run ran that test;
  the full gate found it.
- **Root cause:** a project-wide test about `src/` was outside the brief's final run. `test_src_hygiene.py` was
  included; `test_r_calls.py`'s source scan was not.
- **Fix:** exact-code brief, `rlog.RError` alias and `except RError`; 2 files, the diff equal to the brief's,
  first attempt. Behaviour unchanged (the running refits had imported the old module; same exception class).
- **Prevention (this project):** every brief's final run includes the source-scan tests
  (`tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`). Proposed for the studio: the dry
  run also runs every test that reads `src/` as text.

## Correction to B-050 and B-052 tool-log notes (2026-12-15)

The studio's new `log_audit.py --brief` (portfolio-studio PR #16) lists the brief's own final command as INFO and
still fails any variant. Rerun on the saved logs: B-048 and B-053 pass. Two findings that I had logged as "only the
expected final command" were variants: in B-050 the coder ran `ls src tests; cat pyproject.toml` (folder names and a
config file it may read); in B-052 it ran its own lint-and-test command, with arguments different from the brief's.
Both are harmless (no file in a forbidden folder was opened, nothing was written), but they were real calls, not the
brief's command, and should have been named.

## B-054: post-hoc model (d) tuned on municipality MAE (2026-12-16)

- **Why:** M0 T-006 (GT-002). Rule: `docs/rule-posthoc-d.md` (e1afed7, pushed before the run).
- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief, 4 functions plus `main`, 105 s (78 s in the tool log, 86%
  generating). **First attempt: accepted.**
- **Tests:** 9 (11 with the source-scan tests), passed twice (second run in reverse order); ruff clean.
  **Planted bugs:** 12, all caught.
- **Comparison:** the source differs from the reference only in wording, one equivalent `min` over tuples and line
  breaks. The three full-data outputs are byte-identical to the reference, and a rerun gives the same hashes.
- **Tool log** (merged `log_audit.py --brief`): 5 calls; the brief's own command listed as INFO. One variant: the
  coder appended the final newline with `printf '\n' >> src/predict_ml_posthoc.py` before its final command, a shell
  write to its own allowed file instead of the edit tool. Harmless; named here.

## B-055: minimum detectable effect of the comparison rule (2026-12-16)

- **Why:** M0 T-007 (GT-002). Rule: `docs/rule-mde.md` (efc8546, pushed before the run).
- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief, 4 functions plus `main`, 39 s. **First attempt: accepted.**
- **Tests:** 12 (14 with the source-scan tests), passed twice (second run in reverse order); ruff clean.
  **Planted bugs:** 14, all caught (after one test added for the strict `<`).
- **Comparison:** source equal to the reference except the module docstring and one line break. `mde.json` is
  byte-identical to the reference's, and a rerun gives the same hash.
- **Tool log** (merged `log_audit.py --brief`): 5 calls; the brief's command listed as INFO. Two variants, both
  harmless: `ls src/` (folder names, no file opened) and, as in B-054, the final newline appended with
  `printf '\n' >> src/mde.py` instead of the edit tool. **Second brief in a row with that shell append:** the write
  tool seems to drop the final newline and the hygiene test catches it. Proposed (retrospective): briefs say "if the
  file lacks a final newline, add it with the edit tool".

## B-056: cell index of the 2002 report (2026-12-16)

- **Why:** M1 T-103. One row per municipal count cell (averages left out), its box from T-102, `estado`,
  `lectores`, in `contracts/cell.schema.json` v1.0.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief, 4 functions plus `main`, 62 s (34 s in the tool log, 83%
  generating). **First attempt: accepted.**
- **Tests:** 9 (10 with the hygiene test), passed twice (second run in reverse order); ruff format, ruff (full
  config) and mypy strict clean. **Planted bugs:** 12, all caught (after one test added: `tilted_page` must use the
  box's page).
- **Comparison:** the source equals the reference except the module docstring and one equivalent dict
  comprehension in `load_boxes`. `data/cells/index.jsonl` (75,468 rows) is byte-identical to the reference's.
- **Tool log** (`log_audit.py --brief`): 4 calls (1 read, 1 write, 2 shell: the brief's command); 0 findings; no
  command names `gtm-private`. The dry run first failed one lint (the final-newline sentence not in its exact words);
  fixed before the run.

## B-057: cell crops at scales 2.2 and 4.4 (2026-12-16)

- **Why:** M1 T-104. 64x150 right-aligned crops at scale 2.2 (the method's `export_cells.crop`) and plain crops at
  scale 4.4 for the vision readers, each box widened 0.004 page widths to the right (T-102 box review).
- **Model:** lmstudio/qwen/qwen4-35b-a3b; spec brief, 4 functions plus `main`, 41 s (37.5 s in the tool log, 84%
  generating). **First attempt: accepted.**
- **Tests:** 10 (11 with the hygiene test), passed twice (second run in reverse order); ruff format, ruff (full
  config) and mypy strict clean. **Planted bugs:** 12, all caught.
- **Comparison:** the source equals the reference except the module docstring. On the full data (74,393 cells,
  148,786 PNGs, 47 s) `crops.sha256` is byte-identical to the reference's. The s22 crops equal the method's
  `export_cells.crop` on 200 of 200 seeded cells.
- **Tool log** (`log_audit.py --brief`): 6 calls; 0 findings; no command names `gtm-private`. Variants, all
  harmless and on its own file: `ruff format src/crops.py` (a formatter write) with `git diff --stat`, and
  `grep`/`tail | xxd` to check the noqa comment and the final newline. The dry run first failed one lint (the brief
  named a file in a folder it forbids); reworded before the run.

## B-058: whole-row baseline, pure functions (2026-12-17)

- **Why:** M1 T-111. row_qwen reads a printed row's strip and maps the numbers to cells by position; this brief is
  the pure part (`row_groups`, `strip_box`, `parse_row`, `map_row`). The LM Studio runner is judge-written
  (`scripts/m1_read_rows.py`, tested with the model stubbed).
- **Model:** lmstudio/qwen/qwen4-35b-a3b, loaded by Claude on Hugo's word of 2026-12-18 once no other model was
  loaded; spec brief, 4 functions, 54 s (26.5 s in the tool log, 80% generating). **First attempt: accepted.**
- **Tests:** 32 (33 with the hygiene test), passed twice; ruff format, ruff and mypy strict clean. **Planted bugs:**
  7. Six were caught; sorting by right edge passed, but it gives the same order as left edge when boxes don't overlap.
  One plant (sort by cell id) first passed because the fixture's ids were in left-to-right order; the fixture was
  reordered before the commit. The full-width digit case found `\d` matching "１" in the first reference; the brief
  says `[0-9]`.
- **Comparison:** the source equals the reference except for the module docstring, a loop variable's name and one
  type annotation. On the full index it gives the same 2,355 row groups, the same strip boxes and the same parses as
  the reference.
- **Tool log** (`log_audit.py --brief`): 4 calls (read the test, write the file, run the checks); 0 findings; no
  command names `gtm-private`.

## B-059: training cells for the reader network (2026-12-18)

- **Why:** M2 T-202. `src/reader_data.py`: printed label text, CTC targets, the 32 x 160 input array from the s44
  crop, and the train/validation cell lists with a guard that refuses any evaluation-set page in the split.
- **Model:** lmstudio/qwen/qwen4-35b-a3b (loaded by the Consultant portfolio session and shared, per Hugo's rule);
  spec brief, 4 functions plus `main`, 165 s (137.3 s in the tool log, 87% generating). **First attempt: accepted.**
- **Tests:** 40 (41 with the hygiene test), passed twice; ruff format, ruff and mypy strict clean. **Planted bugs:**
  16 on the reference; 15 caught at first, and the missed one (filtering only `dudoso` instead of keeping only
  `verificado*`) led to a new test before the commit.
- **Comparison:** same behaviour as the reference; differences are the module docstring, a variable name and the
  guard written as `pages.get(str(page_of.get(cell_id)))` (equivalent: a missing id gives "None", never a page key).
  On the full data `main` prints the reference's output exactly: 48,372 train cells (hash c3459b5f...) and 4,152
  validation cells (hash a61360f0...).
- **Tool log** (`log_audit.py`): 16 calls, 0 findings; one warning: the same call 3 times in a row (re-running the
  checks after edits). No command names `gtm-private`.

## B-060: the reader network, decoder and confidence (2026-12-18)

- **Why:** M2 T-203. `src/reader_model.py`: the CRNN (3 conv blocks, 2-layer bidirectional LSTM, 1,148,876
  parameters, under the 2 M cap), greedy CTC decoding, the sequence probability at a temperature, and the parser
  from printed text to an integer.
- **Model:** lmstudio/qwen/qwen4-35b-a3b (shared); spec brief, a class and 3 functions, 184 s (179.7 s in the tool
  log, 91% generating). **First attempt: accepted.**
- **Tests:** 27 at the run (28 with the hygiene test), passed twice; ruff format, ruff and mypy strict clean.
  **Planted bugs:** 15 on the reference; 14 caught. The miss (permuting the conv output's height before its width)
  keeps every shape, so a test on the LSTM's input order was added after the run; the coder's code passes it.
- **Comparison:** the source equals the reference except the module docstring, comments copied from the brief and
  two type annotations.
- **Tool log** (`log_audit.py`): 12 calls, 0 findings. No command names `gtm-private`.

## B-061: training augmentations (2026-12-18)

- **Why:** M2 T-202. `augment` added to `src/reader_data.py`: seeded blur, ink bleed, tilt, JPEG loss and edge cuts,
  six draws per call in a fixed order (the values of `config/reader.yaml`).
- **Model:** lmstudio/qwen/qwen4-35b-a3b (shared); edit brief, one function and six constants, 24.9 s in the tool
  log (79% generating). **First attempt: accepted.**
- **Tests:** 48 new (89 with the data and hygiene tests), passed twice; ruff format, ruff and mypy strict clean.
  **Planted bugs:** 10 (draw order, bleed direction, fill colour, resampling, JPEG range, cut bounds, read-only
  output), all caught.
- **Comparison:** the file is byte-identical to the reference. `main` on the full data still prints 48,372 and
  4,152 cells with the same hashes.
- **Tool log** (`log_audit.py`): 6 calls, 0 findings. No command names `gtm-private`.

## B-062: training helpers, attempt 1 (2026-12-18): rejected

- **Why:** M2 T-204. `src/reader_train.py` part 1: loading crops, character error rate, one batch of inputs and CTC
  targets, the temperature fit on validation pages.
- **Model:** lmstudio/qwen/qwen4-35b-a3b (shared with the Consultant session); spec brief, 4 functions and 2
  constants. **Hit the 900 s limit (exit 142); rejected.**
- **What it wrote:** the 4 functions pass their 15 tests, ruff and mypy strict, and equal the reference apart from
  line wrapping and one type annotation; only `ruff format --check` failed, on a missing final newline.
- **Tool log** (`log_audit.py`): 55 calls, 22 errors, 3 permission denials, **4 escape findings**: to find out why
  the file had no final newline it wrote probe files in `/tmp` and the system temp folder and
  `.gitignore_probe_tmp` in the repo, and looped (the same call up to 5 times in a row); 820 of 893 s generating.
  No command names `gtm-private`. Its files went to the Trash; a copy of its code is kept with the run log.
- **Root cause (brief writer):** OpenCode's write tool leaves a file without its final newline, so
  `ruff format --check` fails once on every new file. The brief said "add it with the edit tool, never with a shell
  command", which forbade the one command that fixes it. B-061 edited an existing file, so it never met the problem.
- **Prevention:** every brief that creates a file names `ruff format <that file>` as the way to fix formatting, and
  says never to create a probe file anywhere, in or outside the repo. Proposed for the studio's `coder-brief` sizing
  table and `coder-failures.md` (studio edits wait for Hugo).

## B-062: training helpers, attempt 2 (2026-12-18): accepted

- **Model:** lmstudio/qwen/qwen4-35b-a3b (shared); the same brief with the formatter named, 53 s (25.4 s in the
  tool log, 84% generating). **Second attempt: accepted.**
- **Tests:** 15 (16 with the hygiene test), passed twice; ruff format, ruff and mypy strict clean. **Planted bugs**
  on the reference: Levenshtein insertion cost, the division, the augment flag, the channel axis, target lengths, the
  tie rule and the grid size, all caught.
- **Comparison:** equal to the reference except three comments copied from the brief and one line the formatter
  keeps whole at the project's line length.
- **Tool log** (`log_audit.py`): 3 calls (read, write, one checks command that starts with `ruff format`), 0
  findings. No command names `gtm-private`. The prevention from attempt 1 worked.

## B-063: training loop and run card (2026-12-18)

- **Why:** M2 T-204. `run_epoch`, `evaluate`, `train` and `main` added to `src/reader_train.py`: seeded order and
  augmentation, weighted CTC loss on the CPU, early stop on validation character error rate (strictly lower, patience
  from the config), best weights restored, temperature fitted on validation pages, `weights.pt` and `card.json` with
  data, split, config and weight hashes.
- **Model:** lmstudio/qwen/qwen4-35b-a3b (shared); exact-code edit brief (the training loop is a decision about
  seeds and draw order), 70 s (65.9 s in the tool log, 85% generating). **First attempt: accepted.**
- **Tests:** 17 new (33 with the helpers and hygiene tests), passed twice; ruff format, ruff and mypy strict clean.
  **Planted bugs:** 14 on the reference (fixed order, no augmentation, unweighted loss, plain mean, train mode in
  evaluate, `<=` on the best rate, patience off by one, best weights not restored, unseeded torch, numpy seed off by
  one, drop_a1 ignored, wrong cell count, state dict not copied, and the seed test added after the numpy plant got
  through); all caught after that test.
- **Comparison:** the file is byte-identical to the reference.
- **Tool log** (`log_audit.py`): 7 calls, 0 findings. No command names `gtm-private`.

## B-064: the reading desk router over recorded readings (2026-12-18)

- **Why:** M3 T-302 under `docs/prereg-desk.md` (rule commit 35f8a27). `src/desk_router.py`: `agreed`,
  `unique_sum` (exact search for one combination), `run_column` (each reader reads only cells without an agreed
  value) and `run_desk`; it never sees published values.
- **Model:** lmstudio/qwen/qwen4-35b-a3b (loaded by the judge at 19:2x UTC, GPU free, ReelSaver idle); exact-code
  brief (the router decides D2), 50 s (22.1 s in the tool log, 92% generating). **First attempt: accepted.**
- **Tests:** 10 new (11 with the hygiene test), passed twice in two orders; ruff format, ruff and mypy strict clean.
  Includes a property test: on 3,000 random columns the router equals M1's vote with its column check, and Claude
  reads only cells without an agreed value. **Planted bugs:** 6 on the reference (Claude reads all cells, one reading
  "agrees", first combination taken when two sum, KeyError on a missing reader, None counted as a value, wrong
  column key); all caught.
- **Comparison:** the file is byte-identical to the reference.
- **Tool log** (`log_audit.py`): 2 calls, 0 findings. No command names `gtm-private`.
- **Dry run:** first lint failed (the brief's "never run" line named a script path inside "Files to read"); reworded,
  exit 0.

## B-065: the desk explainer's prompt, request and answer parsing (2026-12-18)

- **Why:** M3 T-303 under `docs/prereg-desk.md` (rule commit 35f8a27). `src/desk_explain.py`: `fill_prompt`
  (parsable readings in order, with thousands commas), `request_body` (temperature 0, seed 1, 300 tokens, text then
  image) and `parse_answer` (JSON object, fence removed, else the stripped text). The calls are the judge's runner.
- **Model:** lmstudio/qwen/qwen4-35b-a3b (loaded by the judge); exact-code brief, 23 s (19.2 s in the tool log, 82%
  generating). **First attempt: accepted.**
- **Tests:** 5 new (6 with the hygiene test), passed twice in two orders; ruff format, ruff and mypy strict clean.
  **Planted bugs:** 7 on the reference (no commas, None kept, a list accepted as an answer, the json fence kept,
  token cap, no seed, raw text not stripped); the last got through, a test was added, then all caught. The first
  reference failed its own no-side-effects test (the word "requests" in its docstring); fixed before the brief.
- **Comparison:** the file is byte-identical to the reference.
- **Tool log** (`log_audit.py`): 3 calls, 0 findings. No command names `gtm-private`.

## B-066: raise the explainer's token cap (2026-12-18)

- **Why:** M3, `docs/prereg-desk.md` Amendment 1 (during the run). The explainer's first run returned 4 empty
  answers: each call spent the 300-token cap on hidden reasoning. Root cause (judge, brief B-065): the cap was copied
  from M1's reader without measuring this prompt, although BUILD-LOG M1 already said to size `max_tokens` from a
  measured reply. Measured on 10 crops outside the rule's data: up to 4,163 tokens. One-line fix brief to 10,000.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code edit brief, 13 s (10.5 s in the tool log). **First attempt:
  accepted.**
- **Tests:** the two pinned constants in `tests/test_desk_explain.py` updated by the judge; 6 passed twice in two
  orders; ruff and mypy strict clean.
- **Comparison:** byte-identical to the reference. **Tool log:** 4 calls, 0 findings.
- **Prevention:** a brief that sets a model's token cap states the measured reply length it comes from (log here;
  proposed for the studio's `recorded-ai-run` skill: "measure the reply length on cells outside the rule's data
  before the run; cap at about twice the longest"; studio edits wait for Hugo).

## B-067: the error budget's draw generator (2026-12-19)

- **Why:** M4 T-402, `docs/prereg-error-budget.md` (rule 5d6375d). Draws the 2002 report's cells from their
  recorded alternatives with reader-rate weights, column by column under the printed totals, and splits each empty
  column's residual; 200 seeded draws plus a manifest of hashes.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 87 s (56.0 s in the tool log, 82% generating).
  **First attempt: accepted.**
- **Tests:** 16 in `tests/test_budget_draws.py` (17 with the hygiene test), passed twice, the second in a shuffled
  order; ruff format, ruff and mypy strict clean. **Planted bugs on the reference:** 6 (cap off, seed stream d − 1,
  values sorted descending, a reader's rate counted once per value then not split, a rejection that accepts any
  try, no empty-cell residual); all caught. One test reads the real index and rebuilds the candidates in memory
  from tracked files, so it runs in CI.
- **Comparison:** the file is byte-identical to the reference.
- **Tool log** (`log_audit.py`): 5 calls, 0 findings. No command names `gtm-private`.

## B-068: the error budget's refit runner (2026-12-19)

- **Why:** M4 T-403, `docs/prereg-error-budget.md` (rule 5d6375d). Refits draw 0 (the reproduction check), applies
  the 10-hour timing rule, and for each draw that changes a model input patches the long table, rebuilds the dataset
  (`src.dataset`) and refits Part 2 and the Part 1 comparison; empties `reports/budget/refits/` first.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 56 s (51.7 s in the tool log, 85% generating).
  **First attempt: accepted.** An R fit of the judge's draw-0 probe ran on the CPU during the run (no GPU use).
- **Tests:** 10 in `tests/test_budget_run.py` (11 with the hygiene test), spies in place of the three entry points,
  so no R runs in a test; passed twice, the second in a shuffled order; ruff format, ruff and mypy strict clean
  (`--follow-imports=silent`: the imported study modules predate the strict gate and are not checked here).
  **Planted bugs on the reference:** 6 (test departments counted, a missing cell accepted, stale refits kept, the
  timing rule off, the k=5 neighbour graph, the published dataset refitted in place of the draw's); all caught. The
  first reference wrote LF line endings and failed its own round-trip test on the real table (CRLF); fixed before
  the brief.
- **Comparison:** the file is byte-identical to the reference.
- **Tool log** (`log_audit.py`): 4 calls, 0 findings. No command names `gtm-private`.

## B-069: counts from the coder log (2026-12-19)

- **Why:** M5 T-503. The coder note needs the number of briefs, how they ended and how long they took, counted from
  this log, never typed by hand.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 59 s (31.3 s in the tool log, 85% generating).
  **First attempt: accepted.**
- **Tests:** 16 in `tests/test_log_stats.py` (17 with the hygiene test), passed twice, the second in a shuffled
  order; ruff format, ruff and mypy strict clean. The acceptance hand count: five real entries (B-001, B-003, B-038,
  B-062 attempt 1, B-066) read by the judge, their outcome, run time and time-limit flag pinned. **Planted bugs on
  the reference:** 5 (no line join, no heading fallback, any bullet's seconds, entries counted as briefs, no
  time-limit count); the first got through (the regex already crossed a break after the colon), a wrap inside
  "First attempt" was added to the test, then all caught.
- **Design choice:** older entries record outcomes in irregular prose; the module counts them as "not recorded"
  instead of guessing (5 of 65 on this branch's log: B-003, B-007, B-038, B-051, B-049a, all read by the judge).
- **Comparison:** the file is byte-identical to the reference.
- **Tool log** (`log_audit.py`): 3 calls, 0 findings. No command names `gtm-private`. The first launch was refused by
  `run_coder.sh` (untracked `data/budget/`, ignored only on the M4 branch); the folder was moved to the scratch
  folder, then the run started.


## B-070: the agent's database of published tables (2026-12-19)

- **Why:** M6 T-602. "Ask the study" may query only published tables; this module copies the 29 allow-listed tables
  of `config/agent.yaml` into one DuckDB file, building the municipality list and the keyed 2002 report table.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 54 s (26.9 s in the tool log, 92% generating).
  **First attempt: accepted.**
- **Tests:** 12 in `tests/test_publish_aggregates.py` (13 with the hygiene test), passed twice, the second in a
  shuffled order; ruff format, ruff and mypy strict clean. The real-data test builds the database from the real
  allow-list: 331 municipalities, 75,394 accepted 2002 cells, 17 hidden gap-map counts (D-35), no shown count under
  the limits, no hidden remittance count. **Planted bugs on the reference:** 4 (average cells kept, all tables'
  rows taken as municipalities, an old database file kept, table names unchecked); all caught. The reference first
  failed two of its own tests (an expected count that double-subtracted 13 empty average cells; a check that
  counted the 6 hidden rows whose household count is still shown); both tests were wrong and fixed before the brief.
- **Comparison:** the file is byte-identical to the reference.
- **Tool log** (`log_audit.py`): 3 calls, 0 findings. No command names `gtm-private`.

## B-071: the agent's SQL tool, locked at the engine (2026-12-19)

- **Why:** M6 T-605. The local model may write SQL; this module is its only door to the data (engine lock, single
  SELECT or WITH over allow-listed tables, 10-second stop, `suppress.check_rows` on every result).
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 35 s (30.2 s in the tool log, 85% generating).
  **First attempt: accepted.**
- **Tests:** 32 in `tests/test_agent_tools.py` (33 with the hygiene test), passed twice, the second in a shuffled
  order; ruff format, ruff and mypy strict clean. The old app's sandbox attacks are ported (a file outside the data,
  a same-prefix sibling folder, frozen settings, COPY and SET inside a condition, reads through validated SQL), plus
  INSTALL, ATTACH, CREATE, getenv, information_schema, a small-count result and a timeout. **Planted bugs on the
  reference:** 6 (no configuration lock, external access open, no row check, Decimal kept, no keyword check, no
  table check); all caught. The reference first returned `Decimal` values that JSON cannot carry, found by its own
  test and fixed before the brief. The external-access plant let a `COPY` write `out.csv` into the project; the
  test now aims it at the temp folder and asserts no file appears.
- **Brief fix before the run:** the dry run failed on mypy following the import into `src/suppress.py` (two
  baseline type-arg errors); the brief's mypy now uses `--follow-imports=silent`, as B-068 did.
- **Comparison:** the file is byte-identical to the reference.
- **Tool log** (`log_audit.py`): 3 calls, 0 findings. No command names `gtm-private`.

## B-072: the agent's document and scan tools (2026-12-19)

- **Why:** M6 T-605. `lookup_study` (study documents only: list, sections, one section, or a word search) and
  `scan_cell` (accepted cells of the printed 2002 report, by query parameters through the locked connection).
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 50 s (43.4 s in the tool log, 94% generating).
  **First attempt: accepted.**
- **Tests:** 15 in `tests/test_agent_docs.py` (16 with the hygiene test), passed twice, the second in a shuffled
  order; ruff format, ruff and mypy strict clean; no function at radon grade C (the first draft's `lookup_study` was
  C 17, so the search moved into its own function before the brief). **Planted bugs on the reference:** 6 (no
  document check, level-1 headings, any word instead of every word, no hit cap, no municipality filter, a document
  dropped from the list); the "any word" and "dropped document" plants first got through, a one-word-only query and
  the decisions log were added to the tests, then all caught. Path traversal (`../CLAUDE`, `/etc/hosts`) and a
  quote injection in `scan_cell` are refused.
- **Comparison:** the file is byte-identical to the reference.
- **Tool log** (`log_audit.py`): 2 calls, 0 findings. No command names `gtm-private`.

## B-073: the agent's runtime pieces (2026-12-19)

- **Why:** M6 T-606. A chat call that refuses any endpoint but http on loopback, a tool dispatcher that turns a bad
  call into an error the model can read, and the final-answer parser.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 24 s (20.9 s in the tool log, 92% generating).
  **First attempt: accepted.**
- **Tests:** 20 in `tests/test_agent_runtime.py` (21 with the hygiene test), passed twice, the second shuffled; ruff
  format, ruff and mypy strict clean. A local stub server on 127.0.0.1 records the request; the refusal test replaces
  `urlopen` so a broken host check fails at once instead of reaching the network (the first plant run hung on a
  real connection to 10.0.0.5 and was stopped). **Planted bugs on the reference:** 5; the host and scheme checks and
  the object check on arguments are caught. Two plants in the parser survived because their lines could not change
  any result (a fence strip and a type check after a brace-to-brace parse); both lines were removed from the
  reference before the brief, and a third (an index guard) for the same reason.
- **Comparison:** byte-identical to the reference.
- **Tool log** (`log_audit.py`): 2 calls, 0 findings. No command names `gtm-private`.

## B-074: the "Ask the study" loop (2026-12-19)

- **Why:** M6 T-606. The loop over the local model: tool calls with citation ids, a call limit, the final JSON
  checked against the answer contract (anything else becomes "invalid_output"), citations built by the loop, and
  `numbers_checked` per claim from `src/agent_check.py`.
- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 80 s (75.2 s in the tool log, 88% generating).
  **First attempt: accepted.**
- **Tests:** 21 in `tests/test_agent_loop.py` (22 with the hygiene test), passed twice, the second shuffled; ruff
  format, ruff and mypy strict clean; no function at radon grade C (the first draft's `finish` was C 13; the refusal
  moved into its own function). A fake model drives every path; the main test builds the real database and checks
  that the prompt's catalog placeholder is filled and the endpoint is loopback. **Planted bugs on the reference:** 9;
  the extra-field check and the citation order first survived (the schema rejects most extra fields, and order only
  differs past C9), two tests were added, then all caught. **Found while testing:** `SELECT y FROM gap_map` without
  `n` is refused by `suppress.check_rows`, so the prompt now tells the model to select each count with its base
  (iteration 0, before any dev answer).
- **Comparison:** byte-identical to the reference.
- **Tool log** (`log_audit.py`): 3 calls, 0 findings. No command names `gtm-private`.

## B-075: Part 4 household size without the add-back (M7 T-710)

- **Model:** qwen/qwen4-35b-a3b (LM Studio), 91 s; exit 0.
- **First attempt:** accepted.
- **Brief:** exact-code, one new file (`src/part4_addback.py`) and one targeted edit (`rebuild.members_at` gains
  `added_back`, default unchanged). Rule `docs/rule-part4-addback.md` committed and pushed (018ac59) before the
  tests, the brief and any run.
- **Tests:** `tests/test_part4_addback.py`, 7 (a fifth household with no 2018 member alive in 2008-2012; the risk
  set equal with and without the add-back, 86 person-years and 3 events; H2 in 2008 drops from 5-6 to 3-4 members),
  plus the existing rebuild and person-year tests (21 in all), in two orders. **Planted bugs on the reference:** 5
  (inner join in `compare`, `>=` in the reading rule, no zero rows for empty household-years, the flag inverted,
  `drop_unlisted` True); all caught. One test number of the judge's was wrong (80 person-years in 2008-2017, not 82)
  and was fixed against a hand count before the brief.
- **Comparison:** both files byte-identical to the reference.
- **Tool log** (`log_audit.py`): 6 calls, 0 findings. No command names `gtm-private`.
- **Quality baseline:** `src/rebuild.py` S608 from 7 to 8 (the new SQL interpolates only the module's constants
  FIRST, LAST and KEY, like the other seven).

## B-076: match municipal polygons to the 2002 municipalities (M8 T-802)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 77 s (47.2 s in the tool log, 93% generating); exit 0.
  **First attempt: accepted.**
- **Brief:** one new file (`src/geo_match.py`), 4 functions plus `main`, standard library, numpy and pandas only.
  The dry run first failed its lint (no "Reference ran:" line, no diff block: the studio checker had moved on since
  B-075) and then its apply step (diff paths relative to the repo root, not the project folder); both fixed before
  the run. Reference ran: the whole suite, 1157 of 1157.
- **Tests:** `tests/test_geo_match.py`, 11 (accents and spaces, outer rings only, the parent looked up within its
  department, nearest of two same-name municipalities, the lake, unknown name, matched twice, municipality left
  over, the CLI summary), passed twice. **Planted bugs on the reference:** 9 (no accent strip, holes averaged, first
  candidate not nearest, no twice check, no Int64, no left-over check, parent across departments, alias ignored,
  "far" counting new municipalities); all caught.
- **Comparison:** byte-identical to the reference; its output on the real file is byte-identical to the reference's.
- **Tool log** (`log_audit.py`): 3 calls, 0 findings. No command names `gtm-private`.


## B-077: build the site's map geometry (M8 T-802b)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 46 s (40.0 s in the tool log, 92% generating); exit 0.
  **First attempt: accepted.**
- **Brief:** one new file (`site/geo/build-geo.ts`), 5 functions plus `main`, run by Node's own type stripping;
  topojson-server, topojson-simplify (types in the judge's `site/geo/topojson-modules.d.ts`) and topojson-client.
  Reference ran: the whole site suite, 16 of 16. Dry run exit 0.
- **Tests:** `site/tests/geo-build.test.ts`, 13 on made-up squares wound as RFC 7946 files are (columns found by
  name, blank codes, repeated id, rewind of both area types and of nothing else, input left unchanged, code order
  with a four-digit code, departments, the lake, unmatched shape, unmatched row, pinned settings), passed twice in
  shuffled order. **Planted bugs on the reference:** 9 (no rewind, no sort, string sort, ring reversed in place, no
  quantize, department dropped, missing shape ignored, lake kept as land, fixture order); all caught except "lake
  kept as land", which changes nothing (a lake has no code, so it is never merged).
- **Comparison:** byte-identical to the reference; its output on the real boundaries is byte-identical to the
  reference's (155,238 bytes; 331 municipalities, 22 departments, 2 lakes).
- **Tool log** (`log_audit.py`): 2 calls, 0 findings. No command names `gtm-private`.
- **Judge findings on the way (before the brief):** geoBoundaries winds rings anticlockwise, so every merged shape
  first came out inside-out for d3 (area of the globe minus the shape); and `simplify` drops the quantization, which
  is why the quantization setting first changed the size by under 1%. Both fixed in the reference.

## B-078: count emigrants by department and year of leaving (M8 T-804a)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 43 s (37.9 s in the tool log, 81% generating); exit 0.
  **First attempt: accepted.**
- **Brief:** one new file (`src/emigrant_years.py`), 4 functions plus `main`, pandas and numpy. Reference ran: the
  whole suite, 1171 of 1171. Dry run exit 0.
- **Tests:** `tests/test_emigrant_years.py`, 13 on synthetic files in the 2018 layout with a byte-order mark (years
  kept and dropped, period boundaries, full grid with zeros and order, a cell of exactly 10 kept, partners hidden
  within a department's period and within a year column, ties to the first cell, a cascade that needs a second pass,
  the not-declared bin, input unchanged, all 22 departments from `main`, wrong argument count), passed twice.
  **Planted bugs on the reference:** 12 (threshold "more than 10", no year lines, whole-row lines, no shown check,
  largest partner, one pass only, period split off by one, 2008 dropped, input mutated, only seen departments; the
  first and sixth survived the first test set, and two tests were added before the brief); all caught.
- **Comparison:** byte-identical to the reference; its table on the real file is byte-identical to the reference's
  (192,724 emigrants, 264 cells, none hidden: the smallest cell is 29).
- **Tool log** (`log_audit.py`): 4 calls, 0 findings. No command names `gtm-private`.

## B-079: site data for the departures board and the year rail (M8 T-804)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 47 s (42.1 s in the tool log, 87% generating); exit 0.
  **First attempt: accepted.**
- **Brief:** one new file (`src/site_export.py`), 4 functions plus `main`. Reference ran: the whole suite, 1183 of
  1183. Dry run exit 0.
- **Tests:** `tests/test_site_export.py`, 12 on synthetic tables (published rows only, near bounds inclusive, status
  and order on unrounded shares, band edges and ties, hidden years leave the national year empty, JSON with accents
  and no NaN, names from the official codes, wrong argument count). **Planted bugs on the reference:** 10
  (suppressed rows counted, near edge exclusive, `bisect_left`, sort by rounded share, ascending, status on rounded
  shares, hidden years summed as 0, ASCII escapes, NaN allowed, plus a mypy fix); sorting by the rounded share
  survived the first set, and one test was added before the brief; all caught.
- **Comparison:** byte-identical to the reference.
- **Tool log** (`log_audit.py`): 5 calls, 0 findings. No command names `gtm-private`.

## B-080: map geometry for the scroll map (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 29.1 s in the tool log (92% generating); exit 0.
  **First attempt: rejected** (one rule broken), fixed by B-080a.
- **Brief:** one new file (`site/src/map/geometry.ts`), 8 functions, all one to five lines, plus constants. Reference
  ran: `npm --prefix site run check`, 35 of 35 tests. Dry run exit 0.
- **Tests:** `site/tests/map-geometry.test.ts`, 14, on the committed topology (22 departments, 331 municipalities, 2
  lakes; every centre inside the map area; Huehuetenango north-west of Jutiapa, Petén north of both) and hand-made
  values. **Planted bugs on the reference:** 10 (control point at the start, a curve bending north, a fit over the
  rail, a single slot at the top, rail spacing off by one, no maximum guard, no minimum width, band 6 allowed, a
  fractional band, lakes from the wrong collection); all caught. One test was wrong on the reference (50.05 is
  stored as 50.0499..., so it rounds down) and was fixed to 50.06 before the brief.
- **Comparison:** identical to the reference except the final newline, which the brief's rules require.
- **Tool log** (`log_audit.py`): 2 calls (write, then the final run), 0 findings; it did not read the test file.
- **Root cause:** the rule "every file ends with a newline" was in the brief, but nothing in the final run could see
  it: the site lint had no end-of-file rule (Python has ruff W292). **Prevention:** `eol-last` and
  `no-multiple-empty-lines` (max 1, none at the end) in `site/eslint.config.js`; planted both ways (no final
  newline, two final newlines), each fails lint, the clean file passes.

## B-080a: final newline for map geometry (fix brief)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 6.9 s; exit 0. **First attempt: accepted.**
- **Brief:** one command (`printf '\n' >>`); the final run asserts the file ends with exactly one newline. Dry run
  exit 0 (red on the starting code, green on the reference); the first draft failed the dry-run lint (no
  "Do not read" line, no diff block) and was fixed before the run.
- **Comparison:** byte-identical to the reference. **Tool log:** 2 calls, 0 findings.

## B-081: the scroll map's SVG stage (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 38.8 s in the tool log (84% generating); exit 0.
  **First attempt: accepted.**
- **Brief:** two new files (`site/src/data/types.ts`, `site/src/map/MapStage.tsx`), 141 diff lines. Reference ran:
  `npm --prefix site run check`, 48 of 48 tests. Dry run exit 0.
- **Tests:** `site/tests/map-stage.test.tsx`, 13, in jsdom on the committed data and topology (one labelled image;
  outlines before step 1; every department's band token at step 1, Huehuetenango band 5, Sacatepéquez band 1; tooltip
  titles with two decimals; one line per shown cell from step 2, hidden from screen readers, ending on the rail; the
  widest line is Huehuetenango 2016; slots top to bottom; no line for a hidden or zero cell; thin lines first; the 12
  rail labels). **Planted bugs on the reference:** 10 (filled before step 1, band shifted, lines at step 1, lines read
  aloud, zero cells drawn, rail reversed, fixed maximum, 2018 not partial, unformatted share, no lakes); three
  survived the first set (the real data has no zero cell and no share needing a trailing zero, and no test pinned
  the slot) and three tests were added before the brief; all caught.
- **Look:** rendered steps 1 and 2 to static HTML and checked them in the browser pane before the brief. Two fixes
  came from that look: the long rail labels ran past the right edge (now "2018 (part)" and "Not declared"; the legend
  will say the last year is partial), and the lines at 30% opacity merged into one grey mass (now 15%, thin first).
  Accepted for now and noted for the design review: lines from the western departments cross other departments on
  their way east.
- **Comparison:** byte-identical to the reference. **Tool log:** 4 calls, 0 findings.

## B-082: the scroll map's step text and legend (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 37.5 s in the tool log (91% generating); exit 0.
  **First attempt: accepted.**
- **Brief:** two new files (`site/src/map/steps.ts`, `site/src/map/MapLegend.tsx`), 113 diff lines. Reference ran:
  `npm --prefix site run check`, 56 of 56 tests. Dry run exit 0.
- **Tests:** `site/tests/map-legend.test.tsx`, 8, on the committed data. They pin the four step paragraphs word for
  word (Huehuetenango 11.28% against 4.03%; 180,356 with a declared year, 73.0% left in 2013 to 2018; the top three;
  the largest year 2016 with 27,182; 12,368 undeclared), cover hidden national years, follow the board's order, and
  check the band labels, swatches, national line and the step-2 line legend. One expected value in the first draft
  was wrong by hand (68.4% for 68.26%) and was fixed before the brief. **Planted bugs on the reference:** 10 (late
  period from 2012, undeclared counted as a year, ties to the later year, a hidden undeclared bin shown as zero,
  re-sorted departments, two decimals in band labels, no top band, line legend at step 1, swatches read aloud,
  swatches reversed); 9 caught; ties to the later year survives and is equivalent on this data (no two years tie).
- **Comparison:** byte-identical to the reference. **Tool log:** 4 calls, 0 findings.

## B-083: load the scroll map's data with its states (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 25.0 s in the tool log (84% generating); exit 0.
  **First attempt: accepted.**
- **Brief:** one new file (`site/src/map/useMapData.ts`): `loadMapData` and the `useMapData` hook. Reference ran:
  `npm --prefix site run check`, 66 of 66 tests. Dry run exit 0.
- **Tests:** `site/tests/map-data.test.tsx`, 10, with a fake fetch that serves the committed files (the three paths
  under the base, null on any 404, errors on another status, bad JSON or a bad topology, empty preferred over error,
  loading to ready, empty, error then retry, loading during a retry, the default fetch called 3 times across
  re-renders, a stale load ignored after a retry). **Found while writing the reference:** an inline default fetcher
  (a new function each render) would re-run the effect and fetch in a loop in production; lint's set-state-in-effect
  rule pointed at the code, and the default-fetch test now pins the fix. **Planted bugs on the reference:** 9 (inline
  default, 404 as an error, no live guard, retry without loading, double slash, error message lost, retry ignored,
  500 passing, plus the guard again after the race test); the live guard survived the first set, and the race test
  was added before the brief; all caught.
- **Comparison:** byte-identical to the reference. **Tool log:** 3 calls, 0 findings.

## B-084: the scroll map section with its states, steps and table (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 57.9 s in the tool log (93% generating); exit 0.
  **First attempt: accepted.**
- **Brief:** two new files (`site/src/map/ScrollMap.tsx`, `site/src/map/map.css`), 276 diff lines: over the
  TypeScript sizing guideline of about 150, disclosed and kept as one brief because the component imports the
  stylesheet and the extra lines are plain CSS to copy. Reference ran: `npm --prefix site run check`, 76 of 76 tests.
  Dry run exit 0.
- **Tests:** `site/tests/scroll-map.test.tsx`, 10, with a fake fetch and a fake IntersectionObserver (loading, then
  stage, legend, four steps and the ecological sentence; missing file with the repository link and no map; error
  with Retry; step 1 first and the step following the paragraph in view; the step kept when none is in view; step 1
  without IntersectionObserver; the table toggle with both tables and their rows; no table while closed; a hidden
  national year written as Hidden). **Planted bugs on the reference:** 10; three survived the first set (reset when
  none in view, a table rendered while hidden, a hidden year as 0) and three tests were added before the brief; all
  caught.
- **Look (built site, browser pane, 1,211 px and 375 px):** two layout faults were found and fixed in the reference
  before the brief: on laptops the steps sat below a 760 px stage (now two columns), and on phones each step panel
  covered the pinned map (now see-through panels with a text box at the bottom). A first phone fix did not apply
  because the media block came before the base rules; it now comes last. Still open, for the next brief: the rail
  labels are too small to read (about 7 px at 1,211 px wide), which needs the rail moved left.
- **Comparison:** byte-identical to the reference. **Tool log:** 3 calls, 0 findings.

## B-085: a readable year rail (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code edit brief, 19.4 s in the tool log (82% generating); exit 0.
  **First attempt: accepted.**
- **Brief:** five changed lines in two files (`RAIL_X` 880 to 820; rail labels "2018*" and "No year"; label size 12
  to 20 units). The first dry run failed (exit 1): the diff carried repository-root paths from `git diff`; it was
  regenerated with `--relative` before the run. Reference ran: `npm --prefix site run check`, 77 of 77 tests.
- **Tests:** updated expectations in `map-geometry.test.ts` and `map-stage.test.tsx`, plus one new test for the label
  size and font. Each old value planted back (rail, size, two labels) fails at least one test.
- **Comparison:** byte-identical to the reference. **Tool log:** 6 calls (2 reads, 3 edits, the final run), 0
  findings.

## B-086: the legend explains the rail, phone-sized rail labels (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code edit brief, 15.2 s in the tool log; exit 0. **First attempt:
  accepted.**
- **Brief:** the line legend says "2018* covers part of the year. No year: the year was not declared."; inside the
  phone block, rail labels at 36 units (about 13 px on a 375 px stage). Reference ran: `npm --prefix site run check`,
  77 of 77 tests. Dry run exit 0.
- **Tests:** the legend test pins the new sentence; the phone rule is checked in the browser by the e2e test that
  wires the section in (jsdom applies no media queries).
- **Comparison:** byte-identical to the reference. **Tool log:** 5 calls, 0 findings.

## B-087: put the scroll map on the page (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code edit brief, 13.1 s in the tool log; exit 0. **First attempt:
  accepted.**
- **Brief:** `site/src/App.tsx` lists "Where and when" in the nav and renders `ScrollMap` after it, loading from the
  base path. Reference ran: `npm --prefix site run check`, 78 of 78 tests, and `npm --prefix site run e2e`, 8 of 8.
- **Tests:** `site/tests/app.test.tsx` (nav link to `#map`, the section after the nav, the topology requested from
  the base path; planted: the section not wired in fails) and a new judge-written `site/e2e/map.spec.ts` at 1,440
  and 375 px (22 departments, no lines at step 1, lines and `aria-current` at step 2 after scrolling, the stage still
  in view, no sideways overflow, axe 0 violations, the "No year" label at least 11 px tall and inside the stage, the
  figures table). **Found while planting:** removing the phone label rule did not fail the e2e run, because
  `npm run e2e` served whatever `dist/` held and never rebuilt; the gate was fresh only because `check` builds first.
  `e2e` now builds first, and the same plant fails (1 of 5).
- **Comparison:** byte-identical to the reference. **Tool log:** 4 calls, 0 findings.

## B-088: site data for the gap map (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code edit brief, 27.5 s in the tool log; exit 0. **First attempt:
  accepted.**
- **Brief:** a `gap` function in `src/site_export.py` and `main` writing `site/public/data/brecha.json`: each
  municipality's class at 90% (more, less, none), no class where `y` is suppressed, the test-department flag, counts.
  Reference ran: the whole suite, 1194 of 1194. Dry run exit 0.
- **Tests:** 3 new and 2 updated in `tests/test_site_export.py`. **Planted bugs on the reference:** 6 (a suppressed
  municipality's class shown, unsorted rows, no test flag, an unknown class read as none, no file, the hidden count
  typed); all caught. On the real table: 15 more, 10 less, 289 no clear gap, 17 hidden, 65 in test departments.
- **Judge's check:** `site/schemas/brecha.schema.json`, and `scripts/check_site_data.py` recomputes every class and
  count from `reports/gap_map.csv`; planted: a suppressed municipality given a class, and the test flag dropped, both
  fail. The site-data gate now also compares `brecha.json` byte for byte.
- **Comparison:** byte-identical to the reference. **Tool log:** 5 calls, 0 findings.

## B-089: the gap map as the scroll map's fifth step (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code edit brief, 46.9 s in the tool log; exit 0. **First attempt:
  accepted.**
- **Brief:** a `Gap` type and, in `MapStage`, from step 5: the 331 municipalities by class (`GAP_FILL`), hatched
  where suppressed, departments as ink outlines on top, no lines or rail; the department map when there is no gap
  data. 132 diff lines. The brief's test count first said 83 (the check ran 82); corrected and committed before the
  run. Dry run exit 0.
- **Tests:** 4 new in `map-stage.test.tsx` (class counts 15, 10, 289 and 17 hidden; fills; outlines above the
  municipalities; no lines or rail; title; no municipalities before step 5 or without data). **Planted:** 5 (colours
  swapped, suppressed shown as neutral, gap at step 4, lines kept, departments filled over the municipalities); all
  caught.
- **Look:** a first render with the diverging midpoint (`--data-div-2`, mid grey) on the 289 "no clear gap"
  municipalities buried the 25 coloured ones; the neutral is now `--surface-3`, a flat light fill, as SITE.md asks.
- **Comparison:** byte-identical to the reference. **Tool log:** 13 calls, 0 findings.

## B-090: the gap map's step text and legend (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code edit brief, 40.2 s in the tool log; exit 0. **First attempt:
  accepted.**
- **Brief:** `mapSteps` takes optional gap data and adds step 5, "More or less than predicted", built from its counts,
  level and test-department flag; `MapLegend` shows from step 5 the four gap classes with their counts (`gapItems`).
  104 diff lines. Dry run exit 0.
- **Tests:** 4 new in `map-legend.test.tsx`. **Planted:** 6 (a step 5 without data, the test count typed, the level
  typed, the gap legend before step 5, the hidden swatch drawn as neutral, no counts); all caught.
- **Comparison:** byte-identical to the reference. **Tool log:** 9 calls, 0 findings.

## B-091: load the gap map and show it in the scroll map (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code edit brief, 47.6 s in the tool log; exit 0. **First attempt:
  accepted.**
- **Brief:** `useMapData` loads `data/brecha.json` as a fourth file; `ScrollMap` passes it to the stage, legend and
  steps, and adds a third figures table with the gap counts. 134 diff lines. Dry run exit 0.
- **Tests:** updated counts in `map-data.test.tsx` (four files, fetch counts) and `scroll-map.test.tsx` (five steps,
  three tables) and one new test (step 5 in view: 331 municipalities, the gap legend, the ecological sentence).
  **Planted:** 5; 4 caught; the survivor (gap counts written without number formatting) is equivalent on this data,
  where every count is under 1,000.
- **Comparison:** byte-identical to the reference. **Tool log:** 14 calls, 0 findings.

## B-092: the gap legend's layout, attempt 1 (2026-12-19): rejected

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code edit brief (one selector in `site/src/map/map.css`), 7.1 s;
  exit 0; output byte-identical to the reference. **First attempt: rejected** (discarded by the judge, not for the
  coder's output).
- **Why it was discarded:** the dry run had exited 1 and the run went ahead anyway. The judge chained the dry run and
  the coder run with `;` instead of `&&`, so the failure did not stop it. The dry run was right: the brief's final
  run (lint and build) checked nothing that fails on the starting code, because the CSS was only tested in the
  browser suite, which the coder may not run. **Root cause:** a command that did not stop on failure, plus a CSS
  brief with no fast acceptance test. **Prevention:** the dry run and the coder run are always one `&&` chain (applied
  for the second run); a CSS brief gets a source test (`site/tests/map-css.test.ts`) that fails first. Guard, added on
  Hugo's word the same day: `scripts/run_coder.sh` refuses (exit 5) a brief with no stamp from `scripts/dry_run.sh`
  for the current commit and the brief's bytes; `tests/test_dry_run_guard.py`, 5 tests, 4 plants caught.
- **Found by the judge's look:** the gap legend showed default list bullets at step 5 (1,211 px, built site); an e2e
  test of the computed style fails on the old CSS (1 of 8) and passes on the reference.

## B-092: the gap legend's layout, attempt 2 (2026-12-19): accepted

- **Model:** lmstudio/qwen/qwen4-35b-a3b; 7.5 s in the tool log; exit 0. Accepted.
- **Brief:** as above, with `site/tests/map-css.test.ts` in the final run (2 tests: the shared rule, and the phone
  block last). The new test fails on the old CSS (1 of 2). Dry run exit 0, chained with `&&` to the run.
- **Comparison:** byte-identical to the reference. **Tool log:** 3 calls, 0 findings.

## B-093: on phones the map and legend stay above the step text (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code edit brief (`site/src/map/map.css`, phone block only), 11.7 s in
  the tool log; exit 0. **First attempt: accepted.** The first brief run through the new guard: `bash
  scripts/dry_run.sh` exit 0 and its stamp, then `run_coder.sh`, chained with `&&`.
- **Brief:** inside the phone block, the pinned map and legend above the steps (`z-index: 3`), the map capped at
  `32vh`, and compact legend spacing (`--space-xs`), so the longest step fits below them on a 667 px screen.
- **Tests:** a judge-written e2e test at 375x812 and 375x667 drives each of the five steps and checks, at the top,
  middle and bottom of each element, that the legend title, the step heading and the step text are all on top. It
  failed on the old CSS at step 1. A first version checked only centres and passed while step 2's heading was half
  covered at 667 px (seen in the browser); it now checks three points. A first fix with a `40vh` cap still covered
  that heading; the legend's default paragraph spacing was the larger cost (the legend was 246 px tall). Planted: the
  pin not on top (2 of 2 fail), loose legend spacing (1 of 2). `site/tests/map-css.test.ts` gained a source check for
  the three phone rules (fails on the old CSS).
- **Found on the way:** `scripts/dry_run.sh` failed on its first real use (exit 2): it split the checker's path,
  which contains "Claude Code", on the space. Its tests had used a fake command with no path. Fixed by quoting; the
  tests now run fake checkers under a folder with a space (the unquoted version fails 3 of 5).
- **Comparison:** byte-identical to the reference. **Tool log:** 3 calls, 0 findings.

## B-094: the departures board table and a one-file loader (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, two new files (`site/src/data/useJsonFile.ts`,
  `site/src/board/DepartureBoard.tsx`), 43.3 s in the tool log; exit 0. **First attempt: accepted.** Dry run exit 0
  and its stamp, then `run_coder.sh`, chained with `&&`.
- **Brief:** the board as a captioned table of the 22 departments, highest share first (ties by name), with the rate
  to two decimals, the households with someone abroad and the status word; the national line under it; a generic
  loader with loading, ready, empty (404) and error states and a retry.
- **Tests:** `site/tests/board.test.tsx` (every row against `tablero.json`, 8 above, 6 near, 8 below) and
  `site/tests/json-file.test.tsx` (every state, retry, a late answer for an old path). Planted, all caught: ascending
  sort, no tie-break, one decimal, swapped status words, a wrong row delay, total households in the count column, 404
  as an error, retry without going back to loading, no stale-answer guard (it first survived a test that unmounted;
  replaced by a path change), no retry dependency.
- **Found on the way:** `site/tests/map-legend.test.tsx` failed in shuffled order (two legends rendered); it now
  cleans up after each test, 8 shuffled runs pass.
- **Comparison:** byte-identical to the reference. **Tool log:** 5 calls, 0 findings.

## B-095: the departures board on the page, with its states (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, two new files (`site/src/board/Departures.tsx`,
  `site/src/board/board.css`) and two edits (`site/src/App.tsx`, `site/src/styles.css`), 56.5 s in the tool log;
  exit 0. **First attempt: accepted.** Dry run exit 0 and its stamp, then `run_coder.sh`.
- **Brief:** the board section before the scroll map, with a blank 22-row board while loading, "No departures
  loaded" with a repository link when the file is missing, one sentence and Retry on a failure, the national line and
  the ecological sentence; off-white on near-black from the tokens, a one-time row flip (none under reduced motion),
  the count column hidden under 600 px; the storyline as the lede under the title.
- **Tests:** `site/tests/departures.test.tsx` (every state, retry), `site/tests/app.test.tsx` (section order,
  storyline), `site/tests/board-css.test.ts` (source checks), `site/e2e/board.spec.ts` (22 rows at 1440 and 375 px,
  no overflow, the longest name on one line, the count column only on wide screens, no animation under reduced motion,
  axe on the settled board). Planted, all 14 caught: wrong path, 21 blank rows, no status role, wrong empty text, a
  dead Retry, no ecological sentence, no national line, map before board, no lede, a reduced-motion rule that still
  animates, no phone rule, the caption left off-white on the light page, the small data size, no lede measure.
- **Found on the way:** axe failed on rows still mid-flip (part-faded letters). The e2e specs now wait for the page's
  animations to finish before axe reads it; the settled board passes. The judge also raised the board type from the
  13 px data size to the 18 px lede size, after a look in the browser, before the brief.
- **Comparison:** byte-identical to the reference. **Tool log:** 11 calls, 0 findings.

## B-096: site data for the manifest and the information desk (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to `src/site_export.py`, 35.2 s in the tool log;
  exit 0. **First attempt: accepted.**
- **Brief:** `manifest` (the 10 groups of sex by age at leaving with their counts in 2008-2012, 2013-2018 and no
  declared year, 18 development departments, and the household-size odds ratios with and without the add-back to
  three significant digits) and `desk` (the 12 recorded answers in index order, refusing an answer file whose qid
  differs); `main` writes `manifiesto.json` and `mesa.json`.
- **Tests:** `tests/test_site_export.py` (synthetic tables, 21 tests). Judge-written: `site/schemas/manifiesto` and
  `mesa` schemas (every group count at least 10), and `check_manifest` and `check_desk` in
  `scripts/check_site_data.py`, which recompute the groups with the csv module, hold each odds ratio within half a
  percent of its report and compare every answer with its recorded file. Planted in the export, all 9 caught (two
  significant digits, no de-duplication, every term kept, a hidden count as 0, no qid check, sorted answers, no
  `mesa.json`, swapped interval ends, `round` for significant digits); in the check, 6 plants on the real files, all
  fail it. The gate rebuilds both files and compares them byte for byte.
- **The guard fired.** The first dry run failed on its "Reference ran" line (no "N of N"), and the coder command,
  joined after a pipe into `tail`, started anyway; `run_coder.sh` refused it for want of a stamp, and nothing ran.
  Since then the dry run and the run are written to log files, never piped, and chained with `&&`.
- **Comparison:** byte-identical to the reference; the export on the real tables equals the committed files.
  **Tool log:** 7 calls, 0 findings.

## B-097: the manifest table and the household-size warning (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, one new file (`site/src/manifest/ManifestTable.tsx`)
  and the new types in `site/src/data/types.ts`, 47.9 s in the tool log; exit 0. **First attempt: accepted.**
- **Brief:** the manifest as a captioned table of the 10 groups (sex by age at leaving) with the people still abroad
  in 2018 by period, naming its 18 development departments and the 4 left-out test departments; a hidden count in
  words; the largest-group sentence over the declared years; the household-size warning with both counts side by
  side for each size band (95% intervals) and the sentence that the study does not read household size.
- **Tests:** `site/tests/manifest-table.test.tsx` (8 tests on `manifiesto.json`). Planted, all 9 caught: an unknown
  age code dropped, the undeclared column counted in the largest group, the smallest group named, a hidden count as
  0, the two counts swapped, "7+" left as a code, a hyphen for "to" in intervals, a typed department count, raw
  period codes in the header.
- **Comparison:** byte-identical to the reference. **Tool log:** 7 calls, 0 findings.

## B-098: the manifest on the page, with its states (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, two new files (`site/src/manifest/Manifest.tsx`,
  `site/src/manifest/manifest.css`) and an edit to `site/src/App.tsx`, 52.4 s in the tool log; exit 0. **First
  attempt: accepted.**
- **Brief:** the manifest section after the scroll map: the largest-group sentence, the manifest and the size
  warning; ten blank rows while loading; a message linking the suppression code when the file is missing; one
  sentence and Retry on a failure; the ecological sentence in every state. CSS: ruled rows, a 2 px accent rule on the
  row the reader is on (hover and focus) and a one-time sweep on load (none under reduced motion), the size warning
  marked with the warning colour, the label column at half the width on phones.
- **Tests:** `site/tests/manifest.test.tsx`, `app.test.tsx`, `manifest-css.test.ts` and `site/e2e/manifest.spec.ts`
  (10 groups and 3 bands at 1440 and 375 px, no overflow, every label on at most two lines, axe on the settled
  section). Planted, all 13 caught. **Changed before the brief, after a look in the browser:** a grid layout for phone
  rows misaligned the counts with their headers and was dropped; labels wrapped to three lines at 375 px until the
  label column took half the width (the UI plan asks for two).
- **Comparison:** byte-identical to the reference. **Tool log:** 9 calls, 0 findings.

## B-099: the information desk's tickets and recorded answers (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, one new file (`site/src/desk/DeskTickets.tsx`) and the
  desk types in `site/src/data/types.ts`, 42.6 s in the tool log; exit 0. **First attempt: accepted.**
- **Brief:** the 12 recorded questions as tickets (one open at a time, under its own ticket); each answer with the
  AI-inferred and Recorded badges and its run, its claims with source ids or the refusal reason in words and the
  closest honest answer, and its sources (page and check for a printed cell, the query or section otherwise); the
  line over the tickets reads the missed bars from the run's note and says the answers were chosen from those that
  passed every check.
- **Tests:** `site/tests/desk-tickets.test.tsx` (9 tests on `mesa.json`). Planted, all 10 caught.
- **Comparison:** byte-identical to the reference. **Tool log:** 4 calls, 0 findings.

## B-100: the information desk on the page, with its states (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, two new files (`site/src/desk/Desk.tsx`,
  `site/src/desk/desk.css`) and an edit to `site/src/App.tsx`, 42.5 s in the tool log; exit 0. **First attempt:
  accepted.**
- **Brief:** "Ask the study" after the manifest: the lead line (12 answers from the one sealed run, which missed 4 of
  its 7 bars, chosen from those that passed every check) with a link to the agent results, and the 12 tickets; 12
  outlines while loading; a message and link when the file is missing; one sentence and Retry on a failure. CSS:
  tickets in columns that fall to one on phones, 44 px targets, the accent rule only on the open ticket and its
  answer, an open ticket across the full row, outlined word badges, long queries broken anywhere.
- **Tests:** `site/tests/desk.test.tsx`, `app.test.tsx`, `desk-css.test.ts` and `site/e2e/desk.spec.ts` (a ticket
  opened with Enter at 1440 and 375 px, its two badges, no overflow, axe with the answer open; the longest question
  in at most four lines at 375 px). Planted, all 13 caught. **Changed before the brief, after a look in the browser:**
  an answer opened in a third of the width was hard to read, so the open ticket spans the row; the two longest
  questions (150 characters) take four lines at 375 px even with tighter padding, against the UI plan's three
  (recorded in BUILD-LOG; the test pins four).
- **Found on the way:** a scroll-map test failed once in five runs: it read the fake observer before the effect that
  creates it had run. Both such tests now wait for the observer; 6 shuffled runs pass.
- **Comparison:** byte-identical to the reference. **Tool log:** 7 calls, 0 findings.

## B-101: the short findings' site data (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, one new file (`src/site_findings.py`), 60.0 s in the tool
  log; exit 0. **First attempt: accepted.**
- **Brief:** `hallazgos.json` from the results' report files: the two municipal types (unstable by the rule) with
  their development shares and the three inputs that differ most; the four stable Part 2 rows with odds ratio,
  interval, Holm-adjusted p across the 12 theme-model coefficients, z with the spatial term and the reading-error
  count; the best prediction gain over baseline (b); the Part 4 counts; the remittance counts; the two 2002 readers'
  error counts. Holm and the spatial z reproduce the Part 2 results doc's table (0.0005, 0.005, 0.11, 0.14).
- **Tests:** `tests/test_site_findings.py` (8, synthetic tables for the rules, the committed reports for the file).
  Planted, all 13 caught, one after a test was added: "any model beat (b)" read from the best row survived on the real
  data, where both say no; a synthetic comparison file now tells them apart. The judge's
  `scripts/check_site_data.py` rechecks every number by another path (csv module, `statistics.NormalDist`, a
  different Holm loop); 8 planted data errors caught, plus 3 new checker tests (31 in all). The gate rebuilds the
  file and compares it byte for byte.
- **Tool log:** 6 calls, 0 findings; 1 error, an edit whose old and new text were identical (no change).
- **Comparison:** byte-identical to the reference.

## B-101a: the odds-ratio interval in the findings data (M8, fix brief)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code fix brief, one edit to `src/site_findings.py`, 23.0 s in the tool
  log; exit 0. **First attempt: accepted.**
- **Why:** found by the judge while writing the page's tests, after B-101 was accepted. The page turned the rounded
  log-odds bounds into an odds-ratio interval: earlier emigration's upper bound read 3.03, where the unrounded bound
  gives 3.05. The same cause made the prediction interval read −0.14 where the results doc says −0.13. Root cause: a
  number rounded once in the export was rounded or transformed again on the page. Fix: the exporter writes
  `razon_odds_ic` from the unrounded bounds, and the page shows every exported number at its stored precision.
- **Tests:** the committed-file test pins [1.38, 3.05]; the checker compares each bound with exp of the full bound;
  a plant that exponentiates the rounded bound is caught. The first dry run refused twice, correctly: once on a dirty
  tree (the judge's unfinished site files), once on a reference line that named two test files instead of the suite.
- **Comparison:** byte-identical to the reference. **Tool log:** 5 calls, 0 findings.

## B-102: the short findings as sentences and a table (M8): refused by the dry run, split

- **Not run.** The dry run refused the brief: 240 changed TypeScript lines, over the 150 per brief of `coder-brief`
  section 6. The brief and its test file are removed; the work is split into B-103 (types, labels, number words and
  "What holds"), B-104 (the sentence of each finding) and B-105 (the component), each with its own test file, so no
  brief's typecheck sees a later brief's tests (F-016). The guard worked as designed; the brief writer sized it wrong.

## B-103: the findings' number words and what holds (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, one new file (`site/src/findings/words.ts`) and the
  findings types in `site/src/data/types.ts`, 49.1 s in the tool log; exit 0. **First attempt: accepted.**
- **Brief:** the types for `hallazgos.json`, the labels, a rate from counts rounded once (`pct`), a stored number shown
  with its own digits (`storedPct`, `signed`), the odds ratio with its stored interval, and the "What holds" verdicts
  (Holm below 0.05 and a spatial z at or past 1.96) with the line naming what holds under every check.
- **Tests:** `site/tests/findings-words.test.tsx`. Planted, all caught: 15 on the unsplit reference (one after a
  boundary test was added: a reader with a low error but an upper bound past the bar), 7 again on the accepted code
  with the split test file.
- **Comparison:** byte-identical to the reference. **Tool log:** 6 calls, 0 findings.

## B-104: the sentence of each finding (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, one edit to `site/src/findings/words.ts`, 35.4 s in the
  tool log; exit 0. **First attempt: accepted.**
- **Brief:** one function per finding: the types (shares by type, the three inputs that differ most, the grade from
  the stable flag), the prediction verdict from the "any model beat (b)" flag with the best gain at its stored
  digits, the Part 4 yearly rate with the wording rule, the remittance share over the households that answered, the
  two readers' error and whether either meets the bar on its own.
- **Tests:** `site/tests/findings-lines.test.tsx`. Planted on the accepted code, all 6 caught (see the judge's log).
- **Comparison:** byte-identical to the reference. **Tool log:** 4 calls, 0 findings.

## B-105: the six findings and the What holds table (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, one new file (`site/src/findings/FindingsList.tsx`),
  36.9 s in the tool log; exit 0. **First attempt: accepted.**
- **Brief:** six findings in story order, each an article with its title, sentences and a link to its results
  document; the "What holds" table with row headers, a verdict per later check and the reading-error count, then the
  line naming what holds under every check; the test-departments sentence under the prediction finding.
- **Tests:** `site/tests/findings-list.test.tsx`. Planted, all 8 caught.
- **Comparison:** byte-identical to the reference. **Tool log:** 6 calls (2 file globs), 0 findings.

## B-106: the short findings on the page, with their states (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, two new files (`site/src/findings/Findings.tsx`,
  `site/src/findings/findings.css`) and an edit to `site/src/App.tsx`, 53.8 s in the tool log; exit 0. **First
  attempt: accepted.**
- **Brief:** "What else the study found" after the desk: a lead and the six findings; six outlines while loading; a
  message linking the study's documents when the file is missing; one sentence and Retry on a failure; the
  ecological sentence in every state. CSS: ruled findings at reading width, the table finding at 60rem with its
  sentences still at the measure, the odds ratio on one line on wide screens.
- **Tests:** `site/tests/findings.test.tsx`, `app.test.tsx`, `findings-css.test.ts` and `site/e2e/findings.spec.ts`
  (six findings and four table rows at 1440 and 375 px, no overflow, the table inside the width, axe). Planted, all
  13 caught. **Changed before the brief, after a look in the browser:** at 375 px the first version scrolled the
  whole finding sideways, hiding two columns; the phone block now uses the label size and lets the odds ratio wrap,
  so the table fits the screen.
- **Comparison:** byte-identical to the reference. **Tool log:** 11 calls, 0 findings.

## B-107: Limits and method, closing the page (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, two new files (`site/src/limits/Limits.tsx`,
  `site/src/limits/limits.css`) and an edit to `site/src/App.tsx`, 44.2 s in the tool log; exit 0. **First attempt:
  accepted.**
- **Brief:** six plain sentences on what the study cannot say (municipal patterns only, association not cause, a
  lower bound, small places hidden, the test departments, what the reading-error simulation leaves out), a line on
  how rules and amendments were kept, and eleven links to the method documents on the base branch.
- **Tests:** `site/tests/limits.test.tsx` (every linked file exists in the repo), `app.test.tsx`,
  `limits-css.test.ts` and `site/e2e/limits.spec.ts` (each link at least 24 px tall at 1440 and 375 px, axe).
  Planted, all 9 caught. **Changed before the brief, after a look in the browser:** 44 px link blocks with a margin
  left the list sparse; padding alone gives 33 px, past the 24 px target of WCAG 2.2. Two sentences were reworded to
  match their documents: the rules line now says later changes are dated amendments (Part 4's after-results
  amendment exists), and the simulation line names all three things it does not cover.
- **Comparison:** byte-identical to the reference. **Tool log:** 9 calls, 0 findings.

## B-108: skip link, section row, plain buttons and link targets from the UI audit (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, three edits (`site/src/App.tsx`, `site/src/styles.css`,
  `site/src/findings/findings.css`), 27.7 s in the tool log; exit 0. **First attempt: accepted.**
- **Brief:** from the ui-audit run of 2026-12-20 (`a11y_check.mjs`, `token_drift.mjs`): the first Tab stop was the
  first section link, not a skip link; the section links, the figures-table button and the six source links were
  17 to 21 px tall, under the 24 px of WCAG 2.2 (2.5.8); Retry and the figures button were in the browser's default
  colours (black on #efefef, off-token). The fix: a skip link to `main#content`; the section list as one row of
  labels; `:where(button)` (zero specificity, so the desk's ticket rule still wins) with a 44 px target from the
  tokens; padding on section and source links (27 and 30 px).
- **Tests:** `site/tests/app.test.tsx` (skip link first), `site/tests/styles-css.test.ts`, `site/e2e/targets.spec.ts`
  (first Tab stop, 13 targets at 375 px). Planted, all 8 caught. The e2e first counted 12 targets: the figures
  button appears only after the map data loads, so the test now waits for it (the third time this class of race
  showed up in M8 e2e; see BUILD-LOG).
- **Comparison:** byte-identical to the reference. **Tool log:** 8 calls, 0 findings.

## B-109: copy fixes from the cold read (M8)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, four edits inside existing strings
  (`DepartureBoard.tsx`, `FindingsList.tsx`, `words.ts`, `Limits.tsx`), 49.8 s in the tool log; exit 0. **First
  attempt: accepted.**
- **Brief:** a fresh subagent read only the page's text (2026-12-20) and flagged wording that said more than its
  numbers. Fixed: "predicts as well as any model" (a tie was never shown) becomes "No model beat earlier emigration";
  "cut the mean absolute error by +0.316" (interval −0.135 to +0.716) becomes "had an estimated gain ... of"; "the
  readers help" (no number) is dropped; "rates by trait" points to the linked document; "every share is a lower
  bound" is limited to shares of households with someone abroad; "development" and "test" departments are defined;
  the national base says it counts published municipalities (3,213,140 households in 314 municipalities, against
  the 3,275,931 households of the remittance base, which the reader took for a contradiction). Not changed, left for
  Hugo: "Men, 18 to 29 are the largest group" over age bands of unequal width; the jargon list (Holm, spatial term,
  "(e)", bake-off).
- **Tests:** five test files pin the new sentences; 7 plants of the old wording, all caught.
- **Judge slip, caught by the dry run:** the first commit of this brief carried an empty diff, because zsh did not
  split a `$F` list of paths; the dry run refused the dirty tree it left, and the brief was recommitted with its
  72-line diff before any coder run. Lists of paths now go in zsh arrays.
- **Comparison:** byte-identical to the reference. **Tool log:** 13 calls, 0 findings.

## B-110: heading sizes and the footer trail (M8 finishing)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, two edits (`site/src/App.tsx`, `site/src/styles.css`),
  25.3 s wall in the tool log; exit 0. **First attempt: accepted.**
- **Brief:** from the UI audit: `h3` rendered at the browser's 18.7 px (not a token) and no link carried
  `aria-current="page"`. h2 and h3 now take the heading tokens (h3 at the lede size); the footer becomes a trail,
  Portfolio then this study, the study marked as the current page.
- **Tests:** `site/tests/app.test.tsx` (the trail, exactly one current mark, its href the base path),
  `site/tests/styles-css.test.ts` (the two heading rules, the separator screen readers skip, the current underline);
  `site/e2e/targets.spec.ts` counts 15 targets (2 trail links added). Red on the old code (3 tests). Planted, 5 of 5
  caught. Reference: 195 of 195 tests, build, e2e 29 of 29 (1 skipped by design) three runs.
- **Dry run caught:** the first version of the brief lacked the newline, final-run and "Reference ran" lines, and
  running the full e2e on the reference found the target count (13 became 15) before the coder saw the brief.
- **Comparison:** byte-identical to the reference. **Tool log:** 6 calls, 0 findings. Judge: 195 of 195 in random
  and fixed order, typecheck, lint, build, e2e 29 of 29.

## B-111: self-hosted fonts (M8 finishing)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, one new file (`site/src/fonts.css`) and two edits
  (`site/src/main.tsx`, `site/index.html`), 31.9 s wall in the tool log; exit 0. **First attempt: accepted.**
- **Brief:** from the UI audit: the tokens named Epilogue, Inter and IBM Plex Mono but nothing loaded them. The judge
  committed the three WOFF2 files (latin subsets from Google Fonts, unchanged, with `SHA256SUMS`) and their OFL
  licences; the brief declares the faces, imports them before the tokens and preloads the heading face.
- **Tests:** `site/tests/fonts.test.ts` (the three faces exactly, no remote URL, file hashes, every token family
  covered, import order, the preload, the licences); `site/e2e/fonts.spec.ts` (the three families load, no request
  leaves the site, the preloaded file is served as WOFF2). Red on the old code (5 tests). Planted, 5 of 5 caught
  (remote URL, wrong weight, changed bytes, no preload, a face dropped). Reference: 201 of 201 tests, build, e2e 31
  passed (1 skipped by design).
- **Comparison:** byte-identical to the reference. **Tool log:** 6 calls, 0 findings. Judge: 201 of 201 in random
  order; Lighthouse median LCP 1,111 ms, CLS 0.000; sweep, poster frame, layout at 375 and token drift pass.

## B-112: the departures board fits a 320 px screen (M8 finishing)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, one edit (`site/src/board/board.css`), 14.1 s wall in the
  tool log; exit 0. **First attempt: accepted.**
- **Brief:** from the UI audit: at 320 px the board needed 310 px of the page's 288, so the page scrolled 6 px
  sideways (WCAG 1.4.10), before and after the fonts. Up to 360 px the cells take the smallest inline padding and the
  text the small type token.
- **Tests:** `site/tests/board-css.test.ts` (the rule exactly, after the 600 px block); `site/e2e/reflow.spec.ts` (at
  320 px: no sideways scroll, the board inside the page margins, all 22 rows). Red on the old code (2 tests).
  Planted, 4 of 4 caught (breakpoint 300 px, type only, padding only, a raw size). Reference: 202 of 202 tests,
  build, e2e 32 passed (1 skipped by design).
- **Comparison:** byte-identical to the reference. **Tool log:** 4 calls, 0 findings. Judge: 202 of 202 in random
  order; layout at 320, 375 and 1280, sweep, poster frame and token drift pass.

## B-113: type annotations in the municipal data modules (M9, type debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 7 files, 201.3 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** geo2018, gap_map, gmm_types, residual_checks, rlog, summaries, themes.
- **Tests:** `tests/test_type_clean.py` (no mypy finding and no `type: ignore` in each cleared module) and the tightened
  ratchet baseline, both red on the old code; the modules' own tests. **Mypy findings left in `src`:** 69.
- **Comparison:** byte-identical to the reference. **Tool log:** 28 calls (19 edits), 0 findings.

## B-114: type annotations in the municipal model modules (M9, type debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 6 files, 109.2 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** dagchecks, mde, part2, spatial, spatial_refits, spatial_stability. One code change: `spatial_refits.py` wraps the themes path in `Path(...)`, as the other callers do.
- **Tests:** `tests/test_type_clean.py` (no mypy finding and no `type: ignore` in each cleared module) and the tightened
  ratchet baseline, both red on the old code; the modules' own tests. **Mypy findings left in `src`:** 59.
- **Comparison:** byte-identical to the reference. **Tool log:** 20 calls (13 edits), 0 findings.

## B-115: type annotations in the prediction modules (M9, type debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 7 files, 147.6 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** compare, gmm_full_check, predict_base, predict_ml, predict_ml_posthoc, seed_check, step9.
- **Tests:** `tests/test_type_clean.py` (no mypy finding and no `type: ignore` in each cleared module) and the tightened
  ratchet baseline, both red on the old code; the modules' own tests. **Mypy findings left in `src`:** 44.
- **Comparison:** byte-identical to the reference. **Tool log:** 28 calls (19 edits), 0 findings.

## B-116: type annotations in the household modules (M9, type debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 6 files, 127.4 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** household_assets, household_types, household_types_run, lca, lookalikes_run, person_years. Code changes: `lca.fit` with zero starts raises an error instead of returning `None` (new test); two one-row
  queries use `fetchall()[0]`.
- **Tests:** `tests/test_type_clean.py` (no mypy finding and no `type: ignore` in each cleared module) and the tightened
  ratchet baseline, both red on the old code; the modules' own tests. **Mypy findings left in `src`:** 25.
- **Comparison:** byte-identical to the reference. **Tool log:** 25 calls (18 edits), 0 findings.

## B-117: type annotations in the Part 4 fitting modules (M9, type debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 6 files, 84.5 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** part4_data, part4_final, part4_folds, part4_ml, part4_score, part4_tables.
- **Tests:** `tests/test_type_clean.py` (no mypy finding and no `type: ignore` in each cleared module) and the tightened
  ratchet baseline, both red on the old code; the modules' own tests. **Mypy findings left in `src`:** 15.
- **Comparison:** byte-identical to the reference. **Tool log:** 20 calls (13 edits), 0 findings.

## B-118: type annotations in the Part 4 run modules (M9, type debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 3 files, 99.2 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** part4_bakeoff, part4_outputs, part4_robust. Code changes: `part4_bakeoff.py` wraps two flags in `bool(...)`; `part4_robust.py` passes its four input paths as
  a tuple.
- **Tests:** `tests/test_type_clean.py` (no mypy finding and no `type: ignore` in each cleared module) and the tightened
  ratchet baseline, both red on the old code; the modules' own tests. **Mypy findings left in `src`:** 0.
- **Comparison:** byte-identical to the reference. **Tool log:** 13 calls (8 edits), 0 findings.

## B-119: style findings in the prediction, diagram and municipal check modules (M9, style debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 6 files, 198.3 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** compare, seed_check, dagchecks, gap_map, gmm_full_check, knn_graph. The calibration limits (slope 0.8 to 1.2, coverage 0.80 to 0.97) are now defined once, in `compare.py`.
- **Tests:** `tests/test_style_clean.py` and the tightened ratchet baseline, both red on the old code; the modules' own
  tests. **Ruff findings left in the project:** 433.
- **Comparison:** byte-identical to the reference. **Tool log:** 27 calls (19 edits), 0 findings.

## B-120: style findings in the Part 2 and spatial modules (M9, style debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 6 files, 137.6 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** part2, spatial, spatial_refits, spatial_stability, residual_checks, rlog. The 0.8 sign-agreement limit is now defined once, in `part2.py`; `rlog.py` says `check=False` (it checks the exit
  code itself).
- **Tests:** `tests/test_style_clean.py` and the tightened ratchet baseline, both red on the old code; the modules' own
  tests. **Ruff findings left in the project:** 413.
- **Comparison:** byte-identical to the reference. **Tool log:** 30 calls (23 edits), 0 findings.

## B-121: style findings in the household modules (M9, style debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 5 files, 152.7 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** rebuild, person_years, household_assets, household_types_run, lca. Exemptions only: no code line changes.
- **Tests:** `tests/test_style_clean.py` and the tightened ratchet baseline, both red on the old code; the modules' own
  tests. **Ruff findings left in the project:** 396.
- **Comparison:** byte-identical to the reference. **Tool log:** 24 calls (17 edits), 0 findings.

## B-122: style findings in the look-alike, emigrant and remittance modules (M9, style debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 4 files, 115.0 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** lookalikes, lookalikes_run, emigrant_tables, remittances. Years and answer codes get names; two list additions are unpacked instead.
- **Tests:** `tests/test_style_clean.py` and the tightened ratchet baseline, both red on the old code; the modules' own
  tests. **Ruff findings left in the project:** 384.
- **Comparison:** byte-identical to the reference. **Tool log:** 20 calls (14 edits), 0 findings.

## B-123: style findings in the Part 4 run modules (M9, style debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 3 files, 248.4 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** part4_bakeoff, part4_outputs, part4_robust. In `part4_robust.py`, the run (b) loops leave `main` and become `write_b`; in `part4_bakeoff.py`, the recalibrated
  models are read from the rows' version instead of by counting rows.
- **Tests:** `tests/test_style_clean.py` and the tightened ratchet baseline, both red on the old code; the modules' own
  tests. **Ruff findings left in the project:** 374.
- **Comparison:** byte-identical to the reference. **Tool log:** 19 calls (12 edits), 0 findings.

## B-124: style findings in six command modules (M9, style debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 6 files, 43.9 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** dataset, geo2018, mde, predict_ml_posthoc, step9, summaries. One exemption per file: no code line changes.
- **Tests:** `tests/test_style_clean.py` and the tightened ratchet baseline, both red on the old code; the modules' own
  tests. **Ruff findings left in the project:** 368.
- **Comparison:** byte-identical to the reference. **Tool log:** 8 calls (6 edits), 0 findings.

## B-125: style findings in five command and Part 4 modules (M9, style debt)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 5 files, 41.7 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** target2018, types_muni, part4_final, part4_locked, part4_tables. Exemptions only: no code line changes.
- **Tests:** `tests/test_style_clean.py` and the tightened ratchet baseline, both red on the old code; the modules' own
  tests. **Ruff findings left in the project:** 360.
- **Comparison:** byte-identical to the reference. **Tool log:** 9 calls (8 edits), 0 findings.

## B-126: the numbers the corrected site sentences need (M9, final review PR A)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 2 files, 179 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** src/site_findings.py, src/site_export.py. New: `spatial_z`, `urban_holm`; the type ratio, the detectable gain, the missed bars and the editor's note reach the site data.
- **Tests:** `tests/test_site_findings.py`, `tests/test_site_export.py`, `tests/test_check_site_data.py`, `tests/test_type_ratio.py`; 38 failed on the old code.
- **Comparison:** byte-identical to the reference. **Tool log:** 12 calls (9 edits), 0 findings.

## B-127: findings say no more than their numbers (M9, final review PR A)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 3 files, 219 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** types.ts, findings/words.ts, findings/FindingsList.tsx.
- **Tests:** `site/tests/findings*.test.tsx`.
- **Comparison:** byte-identical to the reference. **Tool log:** 15 calls (11 edits), 0 findings.

## B-128: the desk names the bars it missed and shows an editor's note (M9, final review PR A)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 2 files, 31 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** types.ts, desk/DeskTickets.tsx.
- **Tests:** `site/tests/desk*.test.tsx`.
- **Comparison:** byte-identical to the reference. **Tool log:** 10 calls (7 edits), 0 findings.

## B-129: the map says who the figures count (M9, final review PR A)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 4 files, 61 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** map/steps.ts, MapLegend.tsx, MapStage.tsx, ScrollMap.tsx.
- **Tests:** `site/tests/map-legend.test.tsx`, `site/tests/map-stage.test.tsx`.
- **Comparison:** byte-identical to the reference. **Tool log:** 15 calls (10 edits), 0 findings.

## B-130: board, manifest and limits say who the figures count; footer credits (M9, final review PR A)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 4 files, 50 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** DepartureBoard.tsx, ManifestTable.tsx, Limits.tsx, App.tsx.
- **Tests:** `site/tests/{board,manifest,manifest-table,limits,app}.test.tsx`.
- **Comparison:** byte-identical to the reference. **Tool log:** 14 calls (7 edits), 0 findings.

## B-131: findings sentences a cold reader could misread (M9, final review PR A)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 3 files, 41 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** findings/words.ts, findings/FindingsList.tsx, findings/Findings.tsx.
- **Tests:** `site/tests/findings-{lines,list}.test.tsx`, `site/tests/findings.test.tsx`; the units against the data in `tests/test_review_claims.py`.
- **Comparison:** byte-identical to the reference. **Tool log:** 11 calls (7 edits), 0 findings.

## B-132: wording left over from the old claims (M9, final review PR A)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 6 files, 29 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** map/steps.ts, MapLegend.tsx, ScrollMap.tsx, ManifestTable.tsx, Limits.tsx, DeskTickets.tsx.
- **Tests:** `site/tests/{map-legend,scroll-map,manifest-table,limits,desk,desk-tickets}.test.tsx`.
- **Comparison:** byte-identical to the reference. **Tool log:** 8 calls (7 edits), 0 findings.

## B-133: the map marks the step most in view (M9, final review PR A)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, edits to 1 file, 22 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Why:** a bug older than this branch. The observer lists only the steps that changed, and the page picked among
  those, so with step 2 fully in view it settled on step 3 (40 of 40 loads at 1440 px). The browser test passed about
  70% of the time because it could catch step 2 in passing; the gate failed on it by chance.
- **Files:** map/ScrollMap.tsx.
- **Tests:** `site/tests/scroll-map.test.tsx` (new case) and `site/e2e/map.spec.ts`, which now checks the marked step
  after scrolling settles. Old code: 30 of 30 repeats fail at 1440 px. With the fix: 300 of 300 pass.
- **Comparison:** byte-identical to the reference. **Tool log:** 4 calls (2 edits), 0 findings.

## B-134: the three promised sensitivity runs (M9, final review PR C)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 1 new file, 55 s wall in the tool log; exit 0.
  **First attempt: accepted.**
- **Files:** src/sensitivity.py.
- **Tests:** `tests/test_sensitivity.py` (24, run twice).
- **Comparison:** byte-identical to the reference. **Tool log:** 3 calls (1 write), 0 findings.

## B-135: refuse a stale partial run (M9, final review PR D)

- **Model:** lmstudio/qwen/qwen4-35b-a3b; exact-code brief, 1 new file and 12 small edits in 7 files, 321 s wall in the
  tool log; exit 0. **First attempt: accepted.**
- **Files:** src/run_inputs.py, src/part4_bakeoff.py, src/part4_final.py, src/part4_outputs.py, src/part4_robust.py,
  src/spatial_refits.py, src/agent_loop.py, src/summaries.py.
- **Tests:** the eight test files of the brief (82, run twice).
- **Comparison:** all eight byte-identical to the reference. **Tool log:** 24 calls (1 write, 12 edits), 0 findings.

## Note, 2026-12-26: three briefs without the heavy-job rule

The rules audit found that briefs B-068, B-075 and B-134 do not state the rule of `docs/rule-compute.md`, which asks every
brief for a heavy job to state it. No result is affected.
