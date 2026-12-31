# BUILD-LOG: the Full-scope plan (HANDOFF v2, Portafolio-Ideas branch `plans/guatemala-full`)

One entry per task: what was done, the commit, the checks and any failure with its root cause and prevention rule.
The plan files themselves (PLAN, BUILD-ORDER, EVALS, SITE) arrive with T-000 (M0); Hugo asked on 15 Dec 2026 to start
with P3 at the gap map and do M0 after P3.

## Start check (HANDOFF §0), 2026-12-15

| Item | Result |
|---|---|
| 1. One session at a time | No coder run (`opencode run` absent; only the `opencode serve` service, up since 14 Dec). Tree clean. The Consultant portfolio session may share the loaded Qwen for a rubric calibration (Hugo, 15 Dec): the model is shared, not waited for |
| 2. Study branch | `feat/guatemala-emigration` at `38e5b71`, equal to `origin`; 80 commits past `884ef51`. Done tasks marked below |
| 3. Part 3 | Steps 3.2–3.6 have results (below). P3 starts at plan step 10, the gap map (T-P307) |
| 4. Studio | `../../../studio` on `main` (4c2448c, PRs #12–#14 merged); `skills/ds-audit/scripts/interval_check.py` present |
| 5. Skills linked | All 13 present after linking `goldfish-review` (the only missing link), with the loop of studio `skills/README.md` |
| 6. Gate baseline (T-001) | `gate.sh`: all 14 gates passed, stamped `38e5b71`; pytest 289 tests in 332 s |

## Tasks already done on `feat/guatemala-emigration` (checked against their acceptance lines)

| Task | Done by | Acceptance check |
|---|---|---|
| T-001 | this check | 14 of 14 gates pass |
| T-P301 (step 3.2, 2018 audit) | B-021, B-022; `reports/data_quality_part4.json`, `tests/test_data_contract_2018.py` | Counts and aggregates only. **F1 outside figure still a flag** on both cards (`docs/ds-audit-part3-households.md`, `docs/ds-audit-part4.md`): no outside figure found |
| T-P302 (step 3.3, rebuild) | `src/rebuild.py`, `src/person_years.py` | Done for Parts 3 and 4 |
| T-P303 (household-types rule) | B-023 commit `b68d92d` (rule before fit) | Rule committed before the fit |
| T-P304 (step 3.4, LCA) | B-023, B-024; `src/lca.py`, `src/household_types*.py` | Card rows filled (`docs/ds-audit-part3-households.md`) |
| T-P305 (step 3.5, cross-tabs) | B-025 `src/emigrant_tables.py` | Cross-tabs done with their own suppression. **Open:** the municipal remittance-receiving share from `PCH15` (site chapter 7); `PCH15` is used so far only per household type (D-32, B-042) |
| T-P306 (step 3.6, look-alikes) | B-026, B-027 | Done |
| T-P309, Part 3 half | `docs/results-part3-households.md`, `docs/ds-audit-part3-households.md` | `claim_check` and `interval_check` pass in `.gates` |
| M7 build tasks (Part 4) | B-028 to B-047, `docs/ds-audit-part4.md` | Done; M7 keeps only what feeds the site and cards |

**Still open in P3:** T-P307 gap map; T-P305a `src/suppress.py` (suppression exists in three modules, `emigrant_tables`,
`lookalikes` and `part4_tables`, but not as one module checked across every published table); the remittance share
(T-P305); T-P308 spatial stability refits and the full-covariance check; T-P309 gap-map section and card; T-P310 PR.

## P3

### T-P307: gap map (B-048)

- **Rule first:** `docs/rule-gap-map.md`, committed (73354c1) before `reports/gap_map.csv` existed; pushed with the result, because a gate run on a commit whose tests have no code yet cannot pass. It reuses model
  (c)'s committed out-of-sample predictions (no new fit) and fixes the flag, the 90% level and a 95% sensitivity.
- **Sizing for T-P308 (measured, not guessed):** one spatial sensitivity fit (`src/spatial.R sens`, 266 municipalities,
  Delaunay graph) took 135 s and 1.5 GB on one thread.
- **Result:** B-048 accepted on the first attempt (see `briefs/LOG.md`). 33 of 331 flagged at 90% (15 more, 18 less);
  recomputed in R by a second path (same counts; gaps equal to 1e-14). Section in
  `docs/results-part3-municipios.md`; `interval_check` reads its 4 gap intervals (a planted wrong digit fails).
- **Caught on the way:** `interval_check` did not see intervals written "−5.55 points (−19.92 to −1.28)" or wrapped
  across a line: they were silently skipped, and the check still passed on the other 4. Rewritten as
  "−5.55 (−19.92 to −1.28) points" on one line, now read. Proposed lesson for the retrospective: interval_check could
  count numbers followed by a bracketed pair it did not read.

### T-P308a: spatial stability refits (B-049)

- **Rule first:** `docs/rule-spatial-stability.md` (with the remittance and full-covariance rules) committed before
  any refit ran.
- **Result:** B-049 accepted on the first attempt; differs from the reference only in wording and a lambda for the
  local `one` helper.
- **Checked before the night run:** subsets keep 192 to 244 of 266 municipalities (median 223). With the Delaunay
  graph no subset leaves a municipality without neighbours; with the k = 5 graph, 30 of 200 subsets leave one
  isolated municipality. One such fit (subset 0, model Geography) ran cleanly in 37 s, so isolated nodes are not
  treated as a failure.
- **Run:** 4,000 fits in `~/gtm-work/espacial_estabilidad` (outside iCloud), R stderr to
  `sealed/part3/r_stderr_espacial_estabilidad.log` for `fit_warnings` (ds-audit C1). Workers sized to memory beside
  the loaded Qwen (43 GB of 64 GB): fits measured at 0.4 to 0.6 GB each in parallel.

### T-P305: remittance share (B-050)

- **Rule revised before any result:** the judge found the hand-off's municipal minimum (`config/suppression.yaml`:
  1,000 households) and that a development total of remittance households is already published
  (`reports/tipos_hogares/bienes.csv`). Both were added to `docs/rule-remittances.md` the same day, before the module
  existed: a share needs a base of 1,000 households, and a single hidden municipality in a set is complemented by
  hiding the smallest shown one. The first version is in the history (unpushed commit), so the change is visible.

### T-P308b: full-covariance check (B-051), and a process mistake

- **What happened:** the judge ran the hidden reference on the real data (in the scratch folder) 37 seconds after
  writing the rule's draft there, and saw the reading (ARI 0.81, "se mantiene") before the rule was committed.
  The bar is not new: ARI 0.8 is the Part 3 stability bar already in code (`gmm_types.ARI_MIN`, used to choose k).
  The matching rule (largest overlap) and the "held" reading were written into the rule file before the run but
  committed after it; neither was changed after the result was seen. The rule discloses the order in its own text,
  and the result is labelled accordingly in the results doc.
- **Root cause:** the coder-brief method says "run the reference on the full real data and save its output" (step
  1.4) but not "after the rule is committed". For a result-producing module the two orders differ.
- **Proposed lesson (for Hugo, retrospective):** coder-brief step 1.4 and pre-registration: a reference run on real
  data happens only after the rule that reads it is committed; before that, references run on synthetic fixtures only.
  A guard could compare the rule commit time with the reference output's file time.

### T-P305a: suppression audit (B-052)

- **Rule first:** `docs/rule-suppression.md` (D-33), committed before the module existed or ran.
- **Result:** 20 families audited (remittances; the three emigrant tables; 8 Part 4 cross-tabs by events and by
  person-years); 6 hidden cells (all remittance municipalities), none recoverable (each from 0 to at least 10); no shown
  cell under its minimum. It is a gate line. `config/suppression_families.json` was generated by the judge from the
  tables' key values (a script kept in the session scratch, not production code).
- **Result (B-051, B-051a):** at k = 2 the split holds (ARI 0.81; the type matching type 2 has the higher share,
  5.78% against 2.81%); the full form's BIC is lowest at k = 4. Coder output byte-identical to the reference run.
- **Caught on the way:** `interval_check` reads every `--source` as CSV. A JSON source (`full_cov_resumen.json`, and
  the existing gate's `reports/parecidos/resumen.json`) is parsed as a CSV header and checks nothing, silently. Here
  the shares are now also written as CSV (B-051a). Proposed lesson for the retrospective: interval_check should read
  JSON sources (all numbers, nested) or refuse a non-CSV source.

### T-P308a (finished): reading the spatial refits (B-053)

- The refits ran to the end: 2 × 2,000 fits, 0 failed, 14 workers after a restart from 8 (resumable, nothing refitted).
- Judge: `src.spatial_stability` (Qwen) and the scratch reference gave byte-identical outputs on the real refits
  (sha256 d8532ac0…, f5393aba…, c84fd109…). Sign shares recomputed by DuckDB over the 4,000 files: equal.
- C1: the stderr log holds 4,000 empty entries; `fit_warnings.py` passes on it and fails on a copy with a warning
  planted through `src/rlog.py`.
- `interval_check` rejected my first wording of one interval ("(+0.04, −0.33 to +0.40)") as unreadable; rewritten.
  48 intervals pass; a planted wrong digit fails.

## M0

### T-000: hand-off package (branch `feat/gtm-m0-setup`)

- Copied in a separate worktree (the refits read this checkout). Every target path was new. Additive edits:
  `.gitignore` (the five folders, plus `config/paths.yaml` for T-002), deny rules for `contracts/**`, `extraction/**`,
  `site/schemas/**`, and `tests/test_opencode_rules.py` (a removed deny rule fails it).
- **Plan gap:** BUILD-ORDER asks the test to assert "every deny rule CLAUDE.md lists", but the hand-off CLAUDE.md lists
  none. The test holds the list itself (today's protected paths plus the three new ones). For Hugo: say whether
  CLAUDE.md should carry the list.
- **Caught on the way:** a link to `sealed/` made for the worktree's gate was committed (`.gitignore`'s `sealed/`
  matches folders, not links); removed from the unpushed commit and excluded locally.
- **Stop S1:** Hugo merges the PR.

- **Merged** by Hugo's word (relayed, then confirmed against the PR's real content): PR #13, 2026-12-15.

### T-002: `make paths` (judge; `scripts/**` is denied to the coder)

- `scripts/find_paths.py`, `Makefile` (`paths`, `test`, `lint` stubs), `tests/test_find_paths.py` (15 synthetic
  cases). Looks only under the three roots of `config/paths.example.yaml`, depth 4; does not follow symlinks; skips
  hidden folders, `Library`, and iCloud conflict copies (`name 2.ext`, `folder 2`); records names, sizes and the PDF's
  hash, never a CSV's contents.
- **Plants:** 8 bugs planted in the script; the first tests caught 3 of 5 (following symlinks was hidden by the
  real-path dedupe; "any" instead of "all" three CSVs had no test). Four tests added; all 8 now fail the suite.
- **Real run** (0.6 s): the 2002 PDF resolves to one file in `~/Downloads` (SHA-256 `5ecb14a493961466d42f…`, full hash
  in the git-ignored `config/paths.yaml`); the 2018 folder to `~/Documents/Datos Guatemala/db_csv_` (sizes 3,181,672,941,
  417,491,714 and 8,950,185 bytes); `extraction_work` is null (no `muni_verified.json` under the roots, nor in the Cline
  workspace or `~/gtm-work`): not a stop; T-102 handles it. `extraction_worktree` does not exist yet (M1).
- `.gates`: ruff now also checks `scripts/`.

### T-003: install list (stop S3)

- Import test only: missing are torch, pip-tools, bandit and pip-audit; jsonschema, pypdfium2 and pyyaml are present.
  LightGBM is missing but not needed (design-part4 §4). R 4.4.2, mgcv 1.9.1, no renv. `docs/plans/INSTALL.md` and
  `requirements-extra.in` written; wheel sizes read from PyPI.
- **Mistake found:** the F1 note said no PDF reader was installed; pypdfium2 is. Root cause: I checked two tools by
  name (pypdf, poppler) instead of import-testing the template's list. Corrected on the card. Lesson: check "is a tool
  installed" by importing every candidate on the plan's list, not the ones that come to mind.

### Gate fix: a JSON source in the households interval line

- The studio's stricter `interval_check` (lessons PR, 2026-12-15) refuses a source it can read no numbers from. It
  found `reports/parecidos/resumen.json` in the `results-part3-households.md` line: read as CSV, it had checked
  nothing. Without it, all 3 intervals still match `reports/tipos_hogares/cuotas.csv`, so no number was hidden.
  Removed from `.gates`.

### T-003 (finished): installs after stop S3

- Hugo approved the list (relayed from another session with the question he answered; 2026-12-15). Installed as
  `docs/plans/INSTALL.md` "Done" says.
- **Switch check:** every `.gates` line run on `/opt/anaconda3/bin/python3` and on `.venv/bin/python`: 15 of 15 exit
  the same once ruff's binary was linked (the first venv run of the lint line failed: ruff's launcher found no binary
  in the venv); printed output identical on all 14 other lines, pytest 376 passed on both. `.gates` and the Makefile
  now use `.venv/bin/python`. The other Guatemala checkout got the same `.venv` link.

### T-005: footnote for baseline (b)

- `docs/results-prediction.md`: (b)'s "calibrated: yes" gets a † footnote: the pre-registered rule only (slope
  1.16 in 0.8–1.2, coverage 89% in 80–97%, `plan-emigration-drivers.md` step 6), not the level (−1.28 points,
  calibration-in-the-large). The card's fix list named the gap but not the wording; the content comes from the
  doc's own D3 paragraph. No number changed; `interval_check` 6 of 6, `claim_check` pass.

### T-008: Part 4 locked-department disclosure (late)

- `docs/design-part4.md` §7, a line in `results-part4.md` §6, D-34, CHANGELOG. The task's acceptance (committed and
  pushed before any Part 4 outcome) could not be met: Part 4 finished on 2026-12-14, before M0 ran, and none of its
  docs named the step-9 opening. Disclosed as late, with no change to the design. Stop S4 (amend or keep the
  locked-test claim) stays for Hugo at M7.

### T-004: R guard

- `tests/conftest.py` and a `needs_r` marker on the 21 test functions (22 cases) that fail when `Rscript` is
  hidden from PATH (found by running the suite with a PATH that keeps every /usr/local/bin tool except R and Rscript).
  Without R: 354 passed, 22 skipped with "Rscript not found; runs on the Mac", 0 failures. With R: the gate's
  pytest line.

### T-006: post-hoc (d) tuned on municipality MAE (2026-12-16)

- Hugo's yes to T-006 came through the portfolio session; his "Load Qwen and go" was the go-ahead to load
  qwen/qwen4-35b-a3b (no model was loaded; the runbook says stop and ask, which I did).
- Rule `docs/rule-posthoc-d.md` committed and pushed alone (e1afed7) before the reference touched real data: the full
  gate cannot pass with tests whose module is not written yet, so the rule commit was gated and pushed detached.
- Decision (mine, in the rule): the lowest inner MAE over the whole grid rather than the pre-registered first-stop
  rule, because it is the setting most favourable to (d), so the harder test of "no model beat (b)".
- Brief B-054 (spec, 4 functions plus `main`), 9 tests, 12 planted bugs all caught. The synthetic fixture picks 50
  trees under every rule, so the choice rule is tested with forced MAE paths (3 cases), not by the pinned fixture.
- Result: verdict held; slope 0.75 to 0.83 (calibrated under the rule). Outputs byte-identical to the reference,
  rerun same hashes, DuckDB recompute agrees, C1 proved with a planted warning. Run time 60 s on 18 workers.
- The shared studio checkout is still on PR #15's branch, so `../../../studio` runs the old `log_audit.py`; the
  judge used the merged one from the lessons worktree (5556e68). The gate is unaffected (it does not run log_audit).

### T-007: minimum detectable effect (2026-12-16)

- Rule `docs/rule-mde.md` pushed alone first (efc8546). Seed: stream 7 of SeedSequence(20261208); streams 0–6 are
  used (`rule-seeds.md` lists 0–6; `src/` uses 1–6).
- Method (mine, in the rule): a true gain shifts the estimate and every bootstrap mean equally, so each simulated
  sample has an exact threshold; no grid of gains. Checked on the real data at municipality level: 400 of 400 agree.
- Brief B-055 (spec, 4 functions plus `main`), 12 tests, 14 planted bugs all caught after one added test (power at the
  observed gain used `<=`; only an exact tie shows it).
- Result: MDE 0.70 to 1.31 points; power at the observed gain 15% (d) and 20% (e_lineal). Run time 3 s.
- **Judge's own slip, twice today (T-006 and T-007):** I wrote a test file while `gate.sh` ran, so the gate passed
  but could not stamp, and the rule commit had to be gated again (about 5 minutes each time). Rule for myself: no file
  writes in the worktree while a gate runs; work in the scratch copy until it ends.

### T-009 to T-011: README, Makefile, CI (2026-12-16)

- T-009: results-first README (claim_check pass; no parenthesised intervals, so no interval_check line is needed).
  Root README row added. claim_check on the root README fails on two glyphs (▶, ©) in the Customer Behavior Lab
  section that were there before; not this project's, left for Hugo.
- T-010: 18 targets. `rebuild` points to P3 instead of rerunning on the microdata: rewiring it could overwrite a
  sealed output whose arguments I have not verified. `check-prereg` defines a bars block format (now in the
  `prereg-and-open` project skill); no prereg declares bars yet, so it lists 4 config bars as INFO. 23 tests;
  6 planted prereg differences and 5 planted script bugs, all caught.
- T-011 (Hugo: "add CI"): `requirements-ci.txt` hash-locked by pip-compile, every package pinned to the Mac's
  version. Simulated before pushing on a clean checkout with no R, no `sealed/`, no `.venv` and an empty HOME:
  390 passed, 34 skipped with reasons, 0 failed; checksums, contracts and prereg bars pass. `Makefile`,
  `requirements-*` and `src/validate_contracts.py` added to the protected paths (CLAUDE.md and opencode.json).

### T-012: code-audit before the M0 PR (2026-12-16)

`run_audit.py` (studio main, 5556e68) on 48bbfc7: **Result FAIL, 10 of 13 rows** (`reports/code_audit.md`). Three
passed: md fences, repo hazards, sql hazards. The project never adopted the code-audit standard (`pyproject.toml`
has no template tables), so most rows fail on settings, not on new defects:
- Not installed, so a fail by rule: mypy, radon (complexity, maintainability), pytest-cov (tests and coverage).
  They are not on Hugo's approved install list (INSTALL.md); adding them is stop S3.
- pyproject settings: the template's ruff groups, mypy strict and 85% branch coverage are absent.
- ruff format: 104 files would be reformatted (the gates use `ruff check` only).
- ruff check on `.`: 31 findings, all in judge-written `docs/checks/*.py` (outside the gate's `src tests scripts`).
- bandit: 10 B608 (SQL built with f-strings) in `src/rebuild.py`, `src/person_years.py`, `src/household_assets.py`.
  Each interpolates a path from `config/paths.yaml` or a module constant; no user or model text reaches the SQL.
  A real but minor risk: a raw-file path containing `'` would break the query.
- pip-audit: no `requirements.txt`. Run by hand on `requirements-ci.txt`: no known vulnerabilities.
- workflows: `workflow_check.py` reads the whole repository and fails on actions pinned by tag, not SHA, in
  `customer-behavior-lab.yml` and in this project's new workflow (the same pattern), with no gitleaks step and
  no Dependabot.
Nothing here was fixed in M0: conformance is a scope decision for Hugo (installs plus fix briefs across about 48
modules), asked in the M0 PR.

### T-012 (continued): Hugo chose option A (2026-12-16)

- Hugo's words, relayed by the session he answered: "A, and yes to fixes" (A: install the three tools, adopt the
  settings, accept today's findings as a baseline, fix them alongside M1; the fixes: the three studio process fixes,
  now studio PR #17).
- Installed mypy 2.4.1, radon 6.0.1, pytest-cov 7.1.0 and 6 dependencies with hashes (INSTALL.md "Added").
- Baseline at 9fbef54: ruff 452 (266 PT018 in tests, 37 PLR2004, 34 PLR0913, 32 T201...), format 96 files, mypy 88
  in 36 files. The ratchet's tests catch 6 of 6 planted bugs; the sixth (a crashing tool read as zero findings)
  escaped until a test was added. Coverage 95%; pip-audit clean on `requirements.txt`; radon 4 functions at C,
  none at D.
- Read by hand: mypy's `call-arg` errors in `part4_robust.py` (`*data` always unpacks exactly 4 paths) and the
  `arg-type` error in `part4_bakeoff.py` (`calibrado` is a real bool in a dict annotated as floats) are annotation
  mismatches; no published number is affected.
- The judge-written `src/validate_contracts.py` was split into three functions (it graded C) and made mypy-clean;
  the new and changed judge files have no findings.
- My slip: the gate's lint line `ruff check ... --select E,F,W,I,B,UP,D` drops the config's ignore list, so it
  flagged D104 at the gate. I had changed the line without running it once. Fixed with `--ignore D203,D213,D100,D104`
  in `.gates`, the Makefile and CI; the audit was re-run on the fixed commit.

## M1: Evaluated extraction

### T-101: import the extraction method and records (2026-12-16)

- Stop S1b: Hugo, relayed by the session he answered: "Records can go public".
- Scanned before import (Portafolio-Ideas 290dd6a, `tools/ine2002/`, 164 files, 16 MB): no keys, tokens or e-mail
  addresses; I looked at the screenshots, the reading sheets and sample crops: only the report's tables. Two method
  scripts name a Mac data folder (`/Users/hm/...`), kept for byte identity and noted in `extraction/SOURCE.md`.
- Commit 1 (8434684): byte-identical copy, checked file by file with SHA-256, plus `tests/test_vision_reader.py`
  and its fixture (12 crops). Commit 2: only the test's import path; 9 tests pass. Commit 3: the imported test's 7
  ruff findings and its formatting are added to the code-audit baseline (it predates the standard).

### T-102: working layout and box test (2026-12-16)

- `make paths` found no extraction working folder (`extraction_work: null`), and `muni_verified.json` is nowhere on
  the Mac, so the boxes were rebuilt in `data/work` (a link to `~/gtm-work/m1-work`, ignored):
  pages rendered at the method's scale 2.2 (278 pages, 46 s); Vision OCR with the method's t2 and t3 tilings and
  merge (`scripts/m1_ocr_pages.sh`, 6 workers, 161 municipal pages, 1,872 s; it waited 17 minutes for 10 GB free
  while the Consultant session's Llama ran); the method's `combine.py` (all 23 tables; A3 17 of 22 departments,
  page 89 as before).
- `scripts/m1_boxes.py`: 75,468 count cells (averages left out). Boxes: v3 row fit 72,404, v3 page model 1,278,
  export-box fallback 295, recorded re-boxes 517 (tilt v2 320, page 89 101, recovered rows 67, D1 29), none 974
  (9 blocks the rebuild did not parse: A3 Izabal, Zacapa, Chiquimula, Jalapa, Jutiapa; B3 Guatemala, El Progreso;
  C2 El Progreso, Sacatepéquez). The rebuilt rows read the published value in 63,549 of 63,702 cells (99.8%).
- **First attempt failed the box test: 13.8% wrong.** It boxed the bulk with `export_cells.cell_box`, which is
  ±0.0092 of the page tall while printed rows are about 0.011 apart, so every box also held the row above or below.
  Fix: the method's final box function (`manual_read3/tilt_boxes_v3.make_box`, row fit ±0.0048) for every rebuilt
  cell. The box test did its job; the brief already said "the method's final box sources", I had applied them only
  to the cells the method re-boxed.
- Box test (`scripts/m1_box_test.py`, seed 20261216, 500 of 74,393 confirmed cells): 419 right, 80 no number,
  1 wrong, 0 one row off; under the 2% stop. Hand review of all 81 (`reports/extraction/box_test_review.md`): 0
  wrong boxes; 6 fallback boxes clip a thin digit at the right edge, so T-104 crops add 0.004 page widths on the
  right. Cells with no box (974) are excluded from crops and listed in `data/work/boxes_summary.json`.

### T-103 and T-104: cell index and crops (2026-12-16)

- T-103 (B-056): `data/cells/index.jsonl`, 75,468 cells, 0 duplicate ids, 0 schema errors; every verified cell has a
  box (74,393) or a reason (974 unparsed blocks, 101 page-89 screenshot cells). Tracked, 34 MB.
- T-104 (B-057): the working files `export_cells.py` needs are gone, so the acceptance ran the method's own
  `export_cells.crop` on 200 seeded cells (seed 20261216): 200 of 200 equal. Right margin 0.004 page widths: on
  3,000 boxes it adds no wrong reading and recovers 5 clipped digits (v3 had narrowed the margin to 0.001 for the D1
  column bug; next-column numbers start at least about 0.02 of the page away). 4.4 renders of the 161 municipal pages
  (227 MB) in `data/work/mh/png44`. Crops (581 MB) in `data/cells/crops`, a link to `~/gtm-work/m1-work/crops`,
  ignored; `data/cells/crops.sha256` tracked (148,786 lines). 30 random crops looked at: each shows its value.
- `make cells` now runs the chain (`scripts/m1_ocr_pages.sh` sets up `data/work` itself: method copies, the OCR
  tool, renders, OCR, combine). A re-run skipped the done work and rebuilt `muni_raw.json` byte-identically. Fixed on
  the way: the OCR script left a stale `run/heavy.lock` (relative path in its exit trap after a `cd`).

### T-105: hard set (2026-12-16)

- `src/eval_sets.py` (judge-written, `src/eval_*`), 11 tests, 13 planted bugs all caught (one test fix on the way:
  my first pinned header guess for A3 was wrong; the test also caught that `cuadro_16_...` matched the glob, so
  `column_variables` now keeps report tables A1 to D5 only).
- **209 cells** (page 89: 102, other: 107) from 279 typed answers: -30 decoys, -29 round-2 reads of D1 column 4
  (box bug; round 3 re-read them re-boxed), -1 "no cuenta" cell, -6 reads of 3 cells where Hugo's two answers
  disagree, -4 earlier reads repeated with the same answer. Reconciled against the 333 `estado` rows in
  `data/eval/HARD-SET.md`.
- Two rules I set, recorded there: a cell read twice stays only if the answers agree (one case had round 1 equal to
  the column-checked published value and round 2 different, so "latest wins" would have contradicted a checked
  value); round-2 D1 column-4 reads are out because they show another column.
- Open for T-107/T-108: the 102 page-89 cells have no rendered-page box; their crops come from the screenshots.

### T-106: extraction pre-registration (2026-12-16)

- `docs/prereg-extraction.md`, from the studio rule template; `check_prereg.py` PASS (bars equal
  `config/eval_extraction.yaml`), studio `rule_check.py`
  with `--require-pushed`: PASS after the hash commit (rule commit 6e399ed, content SHA-256 62595a94...).
- Cold review (fresh subagent, 12 findings), all applied before the commit. The main ones:
  - the own-reading rule leaves Vision OCR almost no eligible cells (70,567 verified cells have an empty `lectores`,
    meaning the page OCR supplied them), so vision_ocr's H1 and H3 are "not testable" below 500 eligible cells. This
    is stated before any reading;
  - a vote abstention counts as wrong;
  - H3 is defined by intervals against +0.5 / +3 points;
  - the H1 upper bound is the larger of the page bootstrap and Wilson;
  - the hard-set bootstrap is stratified on page 89;
  - decoys on page-89 sets come from page 89;
  - a failed decoy round is kept beside its re-run.
- Power, computed now: with 2,500 eligible cells the bar passes at most 12 errors, with a pass chance of 0.998 at a
  true error of 0.2%, 0.958 at 0.3% and 0.519 at 0.5%.

### T-107: sets drawn (2026-12-16)

- Draw code is judge-written in `src/eval_sets.py`: `draw`, 17 tests, 18 planted bugs caught. It was committed
  before the draw (19ef311, f1ae00d, 8f49b58). The first run stopped on `cuadro_16` before any output (fixed in
  f1ae00d). The gate's `test_no_direct_subprocess` then failed on the git check in `src/`; it moved to
  `scripts/m1_draw_sets.py` (8f49b58). I undid my unpushed sets commit, re-drew through the script and got
  byte-identical files.
- Results:
  - pages: 38 test, 9 validation, 85 train; 48,372 train cells;
  - representative: 2,500 cells in 28 strata;
  - columns: 120 + 120 whole columns, all summing to their printed check;
  - decoys: 647.
- A second script (pandas) rechecked all of these: test pages only, no barred status, no hard-set overlap, column sums
  equal to the printed checks, no decoy in any set.
- Hashes are in prereg Amendment 1 ("sets drawn, no rule change", before results).
- vision_ocr has 44 eligible representative cells, so H1 and H3 are "not testable" for it, as the rule said before
  the draw.
- Radon: draw_sets C (19) and page_split C (12), both from comprehensions and guard clauses. Each is one linear pass,
  so no split.

### T-110: Claude blind reads (2026-12-17 to 2026-12-18)

- Run plan `data/eval/reads/claude/plan.md` (d98fe71), committed before the first read, with five dated amendments:
  1. own folder per reader, blindness judged from the tool log, re-read of 5 hard sheets (949740d);
  2. a bare `ls` inside the reader's own folder is allowed;
  3. the checker follows `cd` through a shell variable, and representative-058's answers were seen after hashing
     (disclosed);
  4. a bare `~` in a shell comment is not a home path (710ec57, Hugo's approval of 2026-12-18); only columns_test-071
     changed, to blind;
  5. a 20-sheet repeat sample for rerun agreement, decided after the join, descriptive (3d25276).
- 288 sheets, 6,891 crops (6,244 cells and 647 decoys), read by fresh subagents under the `blind-read` skill. Every
  answer file was hashed and committed before any key was opened.
- Blindness from the tool logs (`scripts/blind_log_check.py`): 283 sheets blind, 5 not blind (representative-058 and
  083, columns_test-002, columns_validation-003 and 005). The 5 are kept in `reads_not_blind.jsonl` and never scored.
- Join (`scripts/m1_join_claude.py`, b49a76a): 6,137 scored reads, 107 not-blind reads, 647 decoys, 99 first-round
  reads of the re-read hard sheets. Every row passes the cell_read contract; every answer matched its hash. 153
  answers are "?" (9 sheets with more than 3, flagged for Hugo's hand check). Sheet time: median 11.1 s, maximum
  943.2 s (one outlier, disclosed).
- Repeat (d232678): 19 of 20 repeat readers blind (columns_test-080's named the parent scratchpad folder and is left
  out); 445 of 445 crops identical to the first answers. Compared with the first answers only, never with a key.
- run.json (r-0acf623ecc2a): `run_record_check.py` fails 7 fields Claude Code subagents cannot give (seed,
  temperature, max_tokens, tokens, latency); listed as deviations, the check output committed beside it.
- CI lesson: the Pillow failure (c58a0dd) was found only by looking at CI after a push; CI is now checked after every
  push.

### T-108: Vision OCR reads (2026-12-18, night window)

- `scripts/m1_read_vision.py` read the 6,891 read-list cells in 29 s (r-8014e9b16668): 0 contract failures, 494
  null values. A second full pass gave 6,891 of 6,891 identical readings (descriptive repeat, not kept). run.json
  lists the fields Apple Vision does not have (seed, temperature, tokens) as deviations (915500d).
- `scripts/flag_reads.py` (judge-written, 4 tests, 4 planted bugs caught) lists the hand-check flags each run plan
  fixed in advance: Vision 331, Claude 40 (including the 9 sheets with more than 3 "?"). Hugo's decisions go in
  `flags.csv`; a flag never changes a value or a score.

### T-111, T-112, T-113: row reader, scorer, compensating errors (2026-12-17 to 18)

- B-058 (`src/row_reader.py`) by the local coder, accepted on the first attempt; the runner
  `scripts/m1_read_rows.py` and the row_qwen run plan (17b94e0) are judge-written and committed before its first
  call. qwen/qwen4-35b-a3b was loaded by Claude on Hugo's word of 2026-12-18, once no other model was loaded.
- `scripts/m1_read_qwen.py` gained `--repeat`: the Qwen run plan promised a 50-cell repeat that the runner had no
  step for; added before its first call (8dc9e92).
- The scorer `src/eval_extraction.py` and `scripts/m1_score.py` (c1ad2ab) and prereg Amendment 2 (error-type order,
  the compensating-error method; 66a11a0) were committed before any reader was scored. Amendment 2 discloses one dry
  run of the scorer on Claude's reads alone, whose numbers were not read. Two hand values in the first scorer tests
  were wrong (Wilson 0/500 upper and 12/2500 upper); an independent check (closed form and statsmodels) caught them
  before the commit.
- Night order (heavy.lock, 07:00 stop): Vision, Qwen main run, Qwen repeat, row reads with a 20-row repeat.

### T-109, T-111 runs, T-112 scores, T-113, T-114, T-115 (2026-12-18)

- T-109 Qwen reads (27a415f): 6,891 cells, 169 null, repeat 50 of 50 identical, run-record check PASS.
- T-111 whole-row reads (e578eb6): run plan **failed**, 90.7% valid cells against a 95% bar. Root cause: the plan
  capped replies at 400 tokens; 203 of the 205 short replies hit the cap. Prevention (proposed, studio change needs
  Hugo): size max_tokens for whole-row prompts from a measured reply length plus margin, and dry-run 20 rows first.
- T-112 first scoring (93d46bd), compensating errors (8d121fd), mismatch review (600bacd to 082eb80).
- T-114 failure: the first message to 12 of 13 reviewers named packet-local item numbers, but items are numbered
  globally, so they read nothing. Root cause: the instruction was written from memory of the packet layout, not from
  the files. Fix: resent the exact file names. Prevention: review instructions name exact file paths, checked by
  `ls` before sending.
- T-115 results doc, then two cold reviews. The first found that the scorer did not follow the rule's own text
  (failed rounds still voted; speed not wall clock; coverage, calibration, decoy rounds and first-round hard sheets
  missing; file names) and that the review fails its 1% control bar (4 of 262). Root cause: the scorer was written
  from the hypotheses section and never checked line by line against Selection steps and Results. Prevention: before
  a scorer is committed, a checklist built by grep of the rule for "do not count", "published", "per", "wall" and
  every Results path, each ticked against code. Amendment 4 (500e034, after results, rule text unchanged), fixed
  scorer with 3 tests and 4 plants (00d77af), re-scored (fb0cf8c). H2 moved from inconclusive to a miss by
  construction; columns from 85 and 96 to 76 and 80 of 120. Second cold review: one wrong count (133 of 220, fixed to
  133 of 210), plus wording; all fixed.
- Hugo's wording decisions (2026-12-18, after results, relayed from his chat): H2 reported as "not run" rather than
  the scorer's mechanical "miss"; no "failed" for readers or the vote, framed as working with a human in the loop;
  the pre-registered words "not near perfect" kept; added limits on the POC's page OCR (not tested) and scan quality
  (a possible factor, not measured).

## M2: reader network (branch feat/gtm-m2-reader, cut from feat/gtm-m1-extraction while PR #19 is open)

### T-201 to T-204 and the rule (2026-12-18, day)

- T-201 model plan `docs/model-plan-reader.md` (ds-review): three goldfish rounds, the last PASS (0 blockers, 7
  majors closed). Hugo approved the full scope on 2026-12-15; his sign-off line on this plan is still open.
- `config/reader.yaml` input changed before any run, from 64 x 150 (the s22 crop) to 32 x 160 from the s44 crop:
  the s22 crops are 64 x 150 renders of a smaller scale, while the s44 crops (about 33 px tall) are the ones every
  set's read list names. The bars did not change.
- Measured on the Apple GPU before the rule: 2 epochs in about 51 s (about 22 s an epoch), 1.2 GB memory, 4.6 MB
  of weights; a 60-epoch run is at most about 22 minutes. Runs 1 to 3 train at once.
- B-059, B-060, B-061, B-062 (second attempt) and B-063 written by the local coder; see `briefs/LOG.md`. B-062's
  first attempt wrote probe files in `/tmp` and the repo and hit the time limit (root cause and prevention there).
- Rule `docs/prereg-reader.md` committed with its analysis script (`scripts/m2_score.py`), the readings runner and
  the SVM baseline before any training run. Scorer checklist (the M1 T-115 prevention): every Results path, "counting
  readings", "published", "per", "speed", "decoy", "tilted", "family" grepped from the rule and ticked against the
  code. It found one gap: M1's vote labels each cell's set in the order hard, representative, column sets; the
  scorer now does the same (215 representative cells are also in a column set; on this data the result is the
  same either way). The rebuilt M1 vote gets 2,327 representative cells right, equal to M1's committed scoring
  (test `test_old_vote_matches_m1_scoring`).
- Plants on the scorer: 14, all caught after five tests were added (bin edges, a two-reader minimum, the
  repeatability flag, the bootstrap upper bound, the network's vote in R4). The first dry run's planted errors sat
  on the first cells, a few pages, which made the interval wide; they are now spread over the set.
- SVM baseline timing (descriptive, train pages only): 8,000 train cells fit in 2.3 s; all 48,372 should take a
  couple of minutes on the CPU.
- Deviation from `docs/runbooks/mac.md` (Training): no checkpoint every epoch. A run is at most about 22 minutes and
  `scripts/m2_train_all.sh` resumes at the run level (a run with a card is skipped), so a lost run costs one rerun.
- CI failure after the first M2 push (run 50355921467): three torch test files failed to import on GitHub, where
  only `requirements.txt` is installed; the Mac gate passed because `.venv` has torch. Caught by CI, not by the
  gate. Root cause: no check ran the tests without the Mac-only extras. Fix: the torch tests skip with a reason (the
  R and microdata pattern); CI green on 5f5e296. Prevention: `.gates` now collects every test file under the base
  Python (no torch); planted (the old `import torch` back) it exits 2, clean it exits 0. Proposed for the studio's
  `judge-review` gate (studio edits wait for Hugo).

### 2026-12-18: T-204 to T-207, the run, the scores and the audit

- Run: `make train-reader` 18:27:30Z to 18:50:22Z, exit 0 (daytime run on Hugo's word; `run/heavy.lock` held).
  Five networks (seeds 1 to 3, a repeat of seed 1, seed 1 without the A1 cells) and the SVM, each with predictions on
  23,790 cells, then `scripts/m2_score.py`. Every `.err` log was 0 bytes.
- Verdicts (median seed 1, rule 68cabbb): R1 miss (28 of 2,500 wrong, upper end 1.61% against 1.5%); R2, R3, R4, R5
  pass; repeatability within (gap 0.000341). By the rule, M3 goes ahead without the network as a reader.
- Checked: the no-A1 run dropped exactly the 2,214 A1 train cells (48,372 to 46,158, equal to the index count). Its
  validation CER equals the repeat's (0.003826) by coincidence: different train-id hashes and weights hashes.
- Recomputed by DuckDB, another path than the scorer: 28 of 2,500 (network), 309 of 2,500 (SVM), 133 of 209 hard.
- C1 capture proof: fit_warnings with no plant failed (12 empty logs, as it should); one planted warning appended to
  each log after the run, all 12 found (`audit/fit_warnings.out`). Not as strong as a plant before the run; disclosed.
- Judge's own look at all 28 representative misses (not blind, descriptive): 20 are box problems from M1 (cut-off
  digits or an empty crop), 5 neighbour ink, 2 possible box or label mix-ups, 1 clean misread.
- Added `scripts/m2_gallery.py` (seeded 20-crop gallery) and `scripts/m2_intervals.py` (intervals for
  interval_check); `.gates` gains claim_check on the results doc and interval_check. Only seed 1's weights are
  committed (4.6 MB); the others stay on the Mac, `.gitignore`d, with their cards and readings committed.
- Card C6 first said "no family alone moves R1 below its bar"; recomputing showed that without family D the error is
  17 of 1,924 (0.88%). Fixed to a flag before the cold audit. Lesson for the log only: a sentence written from
  expectation, caught by recomputing it.

## M3: reading desk (branch feat/gtm-m3-desk, cut from feat/gtm-m2-reader while PR #20 is open)

### 2026-12-18: T-301, the rule, and a design question for Hugo

- First draft of `docs/prereg-desk.md` assumed the desk could save Claude reads. A cold review (fresh subagent, before
  commit) found a blocker: under M1's Amendment 4, Vision OCR's readings are masked in both column sets (its decoy
  gate failed: 155 of 194 and 153 of 181 right), so the only counting readers are Qwen and Claude, and Claude must
  read every cell. With the network out (M2 R1 miss), the desk equals M1's vote by construction: it can neither save
  reads nor accept more columns. My draft missed it because I checked the logic with three readers and never checked
  which readers count in the column sets. Lesson: before writing a routing rule, list which readers count in the set
  it runs on (log only; the cold review is the guard that caught it).
- The committed rule keeps what does not depend on a new design: the router as a replay engine checked against M1
  (D2), and the explanations of disagreements for the site (D3).

**Open for Hugo (M3 design; recommendation first).** The planned desk test (more columns, or fewer Claude reads) is
not testable with the readers that count. Options:
1. *Recommended:* keep M3 as committed (router identity, explanations) and close it; carry the box problem from M2
   (20 of 28 network misses were crops that cut the number) into a dated fix of M1's boxes before any new reader
   test. Cheapest, no rule changed.
2. A new acceptance rule "Qwen alone plus the column sum": a column accepted when Qwen's readings sum to the printed
   total, Claude only for the rest. It changes EVALS section 3's acceptance rule ("two agreeing readers"), so it is
   your call; it would get its own rule before any run.
3. A new rule giving the network a role (for example as a voter: it passed R4), with new evidence. M2's rule keeps it
   out of M3, so this needs your word and a new rule, not an amendment after results.
Nothing else in M3 waits on this choice.
- Cold review of the rule by one fresh subagent over four rounds, before commit: round 1 FAIL (the Vision mask
  blocker; files missing from Results; D3 schema and judge open; phases), round 2 FAIL (the phase-1 freeze could be
  skipped; the judge saw explainer answers within a batch), round 3 FAIL (D3 could be scored again by editing a
  committed file), round 4 PASS with 4 minors: step 2 now says pushed and names the run record; the pass-A record
  shows what it says it was given, not what it saw, and a history rewrite could defeat the git checks (both accepted:
  force-push is banned and leaves a trace on GitHub). Scorer plants: 25 over the rounds, all caught except two
  equivalent ones (a deleted tracked file is already "changed" to git diff; a malformed plant string).

### M3 run (2026-12-18)

- T-302 router: B-064 accepted first attempt; phase 1 D2 pass, 4 disagreements (pushed d192b18).
- T-303 explainer: B-065 accepted; first run returned 4 empty answers (the 300-token cap was spent on hidden
  reasoning). Root cause: the cap was copied from M1's reader without measuring this prompt, although the M1 section
  above already said to size max_tokens from a measured reply. Amendment 1 (cap 10,000, measured on 10 crops outside
  the rule's data), B-066, re-run once. Proposed studio lesson for `recorded-ai-run` (waits for Hugo): measure reply
  length outside the rule's data before any recorded run.
- T-304 judge: pass A (blind, fresh Opus subagent) pushed at 20:10 UTC after a GitHub outage of about 30 minutes;
  pass B 4 of 4 agree.
- Phase 2: the scorer read a committed file with a repo-top path; Amendment 2 fixed it with a test whose planted old
  form fails (the first version of the test did not fail on the plant: its repo top was the project folder; fixed).
  My shell chain hid a rule_check FAIL behind `tail` and committed an amendment holding a placeholder-like word; caught
  on the next line of output, amended before any push. Lesson (log only, already a workspace rule): never pipe a check
  into `tail` in a chain that commits; check the exit code first.
- D3 pass on its bars, 4 of 4 (95% CI 51% to 100%); cause match 3 of 4, descriptive.
- Cold audit round 1 of `docs/results-desk.md`: FAIL, 3 majors (Amendment 1 understated that the rule scores the
  empty answers as "unclear", so attempt 1 was a 0-of-4 miss; the post-result amend of 876629f was not verifiable; the
  explainer named faint_ink for all 4 cells) and 6 minors. All fixed by disclosure: Amendment 3 (after results), both
  D3 readings side by side, the one-line diff quoted, the judge texts committed in `data/eval/judge/prompts_given.md`.
  Root cause of the first major: I read the empty answers as a broken run and never re-read the Scorecard's schema
  clause before amending. Lesson (proposed for the `pre-registration` skill, waits for Hugo): before a "during the
  run" amendment, score the current output under the rule as written and put that score in the amendment.
- **Open for Hugo (M3 D3):** which D3 reading stands (as first written: miss; after Amendment 1: pass on the bars),
  and whether the site shows explanations. Recommendation: report both, and show the 4 explanations on the site only
  as examples marked "4 cells, not a measured rate".
- Cold audit round 2: PASS (no blocker or major), 8 minors, all fixed: attempt 1 scored by `scripts/m3_attempt1.py`
  into `results/desk/d3_attempt1.json` with its Wilson interval (0% to 49%) in `reports/desk/intervals.csv`; the
  Failure line's site consequence stated; CHANGELOG amendment count and "blind" wording; pass-B anchoring wording;
  short ids for both passes; the cap inference labelled; the 876629f diff kept in `runs/desk-explain/`.
- **Decided by Hugo (2026-12-18, M3 D3):** "Your recommendation": the first-written reading stands. D3 is a miss;
  the run after Amendment 1 is descriptive; by the rule's Failure line the site shows readings without explanations.

## M4: error budget (branch feat/gtm-m4-budget, cut from feat/guatemala-emigration at b91d6e1)

- 2026-12-18: Hugo merged M2 (#20, merge 20a0983) and M3 (#22, b91d6e1) on his word, both with CI green on their
  heads; branches kept (deleting them waits for his word).
- T-401 groundwork: `scripts/m4_inventory.py` classes every cell of the 2002 report by how it was accepted and
  collects every value a reader recorded for it (A1 records, M1 reads; the A1 record keys' column numbers map to the
  index's variables: 4,567 published values match, 0 differ, 19 unmapped). Of 75,468 cells: 68,997 accepted on one
  Vision reading plus the column sum, 4,827 on two readers, 1,247 derived, 323 "one variant that makes the column
  sum", 74 empty. Only 400, 530, 19 and 2 of them have another recorded value. So the sampler as written in EVALS
  section 5 moves about 950 cells plus the 74 empty ones; cells checked by a printed column sum keep a draw only if
  the sum still holds (rule 3), which is what protects the single-reading cells.
- Vision OCR has no M1 representative error rate (masked by its decoy gate). Decision (judge, recorded): its sampler
  weight is its error per table family computed from its M1 reads on the representative set, labelled a sampler
  weight, not a reader score.
- **Open for Hugo (stop S4, needed by T-704 in M7, does not block M4):** (1) Part 4 publication rule A (tables by
  sex, age, year and area only) or B (also identity and language, with a stated purpose and the "never screen
  people" line); (2) keep design-part4's locked test with the T-008 disclosure, or amend it. Recommendation: B and
  keep. Part 4's pre-registration already reports identity and language (crossing 4 and the coefficients) with the
  "never a probability for a named person" line, so B matches what PR #10 publishes; A would remove crossing 4 and
  those coefficients.
- **Decided by Hugo (2026-12-18, stop S4):** (1) Part 4 publication rule **B**: tables also by identity and language.
  The phrases "never screen people" / "not for screening people" and "never a probability for a named person or
  household" are dropped from published copy; his reason: "nobody except me will use this project, they will only
  see what I accomplish". I raised the misuse risk once (identity and language tables without the guard line); he
  kept the decision. The ecological sentence ("municipal patterns, not facts about any person or household") stays.
  Applied now to the project CLAUDE.md wording rule and SITE.md; Part 4's rule (`docs/prereg-part4.md` line 109) by
  amendment at T-704; `docs/results-part4.md` (lines 13 and 216, PR #10) when Part 4 is redone in M7.
  (2) Part 4 locked test: **keep** as approved, no amendment and no further comment ("we didn't use the data to make
  it work, and it was a computer, not a human"). The T-008 disclosure already committed stays as written.
- **Decided by Hugo (2026-12-19, relayed with his own words "Keep the note"):** the "not a clean holdout" note on the
  4 test departments stays in CLAUDE.md, and the one-line disclosure stays in Part 4's design and results docs.
- T-401 rule `docs/prereg-error-budget.md` and its scorer `scripts/m4_score.py` (judge), with cold reviews by fresh
  subagents before the commit:
  - Round 1 (2026-12-19, FAIL, 0 blockers, 5 majors). It confirmed the pre-run finding independently: it rebuilt
    `data/derived/dataset_dev.csv` from the index (0 differences on the 266 development rows), found no model input
    outside `config/themes.json`, and, adding the record sets the rule leaves out (doubtful-cell rounds, tilt Vision,
    manual reads, row reader), found 38 movable columns, still none a model input. Majors fixed: sources in and out
    of scope named; weights split per reader and the four reader rates on one base (parsable reads; Vision's rate had
    counted 165 non-reads as errors), departures from EVALS listed; B1 checked by the judge's scorer with manifest
    hashes; no reduced timing path (stop and amend); the line under each finding says what is not covered (table 16,
    department totals, single misreads, readings not on record). The row reader was added as a fourth reader.
  - Round 2 (2026-12-19, FAIL, 0 blockers, 1 major): nothing could catch a sampler that does nothing. Fixed with B0,
    the number of draws that move a filled cell must lie in 22 to 58 (99.9% binomial range; exact probability per
    draw 0.195446, `moving_chance` in `scripts/m4_inventory.py`, matching the reviewer's own estimate of about 39 of
    200), and `check_draws` refuses values that are not candidates or equal the published value. Minors fixed:
    draw-0 reproduction check in the scorer, field names, determinism pinned, PLAN 4.5 departure listed, dates UTC.
  - The inventory now counts 961 cells with another value (row reader included), 421 columns with one, 28 movable.
- T-402 to T-404 (2026-12-19): draws by B-067, refits by B-068 (both first attempt, byte-identical). Draw 0 refit
  1,535 s; 0 draws changed a model input; scorer exit 0, every claim 200 of 200 (`docs/results-error-budget.md`).
  A probe of the draw-0 refit started by the judge before B-068 was stopped by its PIDs once the runner existed,
  to avoid running the same fit twice.
- New warning found (improvement loop, CLAUDE.md section 2). **What:** the draw-0 refit kept every R stderr and
  logged "NaNs produced" in mgcv's deviance residuals in 4 of Part 2's 200 department-subset refits. **Who caught
  it:** the M4 run's own capture and `fit_warnings.py`, not a review. **Root cause:** the 2026-12-09 ds-audit C1
  rerun 20 of the 200 subset refits with stderr kept and assumed the other 180 clean because they use the same
  engine; a sample of a family of fits was read as proof for the whole family. **Fix here:** all 200 refitted one
  per process with their own logs: 4 warn, the same count as the draw-0 log, every estimate, standard error and variance term finite;
  disclosed in `reports/budget/disclosed_warnings.json` and the results doc; `fit_warnings.py` on both logs added
  to `.gates`. **Proposed studio lesson (Hugo's approval, studio edit):** ds-audit C1 "zero warnings for a family
  of fits needs every fit's stderr, or the rerun sample is named and the claim limited to it".

## M5: cards and coder note (2026-12-19)

- Branch `feat/gtm-m5-cards`, cut from `feat/guatemala-emigration` while the M4 PR (#23) waits for Hugo (stop S5, at
  most two waiting). The cards cite the M4 files as arriving with that PR; `tests/test_cards.py` allows exactly those.
- T-503 by the local coder (B-069). T-501, T-502, T-504 by the judge.
- Cold read of the cards (fresh subagent, 2026-12-19): FAIL on 5 majors and 9 minors, all fixed: the data card's
  reading-error line said more than the M4 results (now "by construction", with the 82 cells that only the totals
  rule out); three 2018 hashes differ, not two, and the dwelling file was never checked; the test departments were
  opened twice; Part 4's limits (returns, recall, 2018 traits) were missing; the Part 1 row lacked the step-9
  result. Minors: spatial-sensitivity roles, four computed-after checks added as rows, look-alike rule (D-31),
  Vision OCR's missing score, universe wording, suppression rules, and B-038's rejected first run in the coder note.


## Incident: municipal counts under the suppression limits (2026-12-19)

- **Found** by the judge while drawing up M6's allow-list (aggregate counts only): `reports/gap_map.csv` showed
  `y` < 10 for 13 municipalities and `n` < 1,000 for 6 (17 distinct: 15 development, 2 test). Five prediction
  files showed the same `y`. On `main` and the feature branches since 2026-12-08. The results doc quoted Lanquín's
  gap, which with the published prediction gives its count back.
- **Stopped** M6 and told Hugo, per `docs/runbooks/incident.md`. Hugo (2026-12-19, in this session): "Please make
  good decision, don't wait for my approval". Decision, D-35: no history rewrite (force-push is forbidden, every
  merged PR would break, and the source is INE's public microdata); hide the values in published report tables;
  keep `data/derived/` (the study's input, read by about 20 tests and every rerun, never by the site or agent).
- **Fix.** Failing test first (`tests/test_municipal_suppression.py`: 7 failures before the fix, 14 passes after);
  `scripts/mask_municipal.py` empties only the listed cells (byte-preserving, idempotent); results doc and rule
  amended with dates.
- **Root cause.** The suppression rule listed its families by hand and asserted that prediction tables hold no
  counts; nothing read the headers. The municipal minimum had no table at all in `config/suppression_families.json`.
- **Prevention.** The registry check in the new test reads every tracked `reports/*.csv` header; the project
  skill `suppression-check` gains rule 6. Proposed studio lesson (for Hugo; studio edits need his yes): in
  `code-audit` or `data-audit`, "a list of tables that hold sensitive counts is built from the files' headers by a
  test, never written by hand".


## M6: "Ask the study" (branch feat/gtm-m6-ask, cut from feat/guatemala-emigration at 934a20c, 2026-12-19)

- **Question count: 160, not 150.** PLAN §4.7 said 150; EVALS §4.1 and BUILD-ORDER T-603 say 160 (60 numeric,
  20 definition, 20 scan, 60 traps), and EVALS governs numbers. `config/agent.yaml` records the reason.
- **T-601, T-602.** 29 allow-listed published tables (`config/agent.yaml`), built into `agent/aggregates.duckdb`
  by `src/publish_aggregates.py` (B-070). `tests/test_agent_suppression.py` places every allow-listed table under
  a suppression rule or an exemption with its reason. `src/suppress.check_rows` (judge) checks every row the query
  tool returns: a count under its minimum, or a count with no base column beside it, refuses the whole result.
- **T-603.** A fresh subagent, told never to read `src/`, `briefs/`, `config/`, `sealed/` or `data/derived/`, wrote
  the 160 questions to `~/gtm-private/eval-agent/questions_all.jsonl` and reported only counts, checks and the hash
  (2c2cf0b5…). It ran every expected SQL read-only (80 of 80 match), checked 20 quotes word for word, confirmed the
  15 small-cell traps point at hidden values, and planted three faults that its verifier caught. Its scratch
  scripts hold question text, so they were moved to `~/gtm-private/eval-agent/writer-scratch/`. Split 80/80 by
  `src/agent_questions.py` (seed 20261216, by kind); dev half committed, sealed half outside the repo (08baa619…).
- **T-605, T-606.** By the local coder, each first attempt and byte-identical to the reference: B-071 SQL tool
  locked at the engine (32 tests, old app's sandbox attacks ported), B-072 documents and scanned cells (15), B-073
  loopback chat, dispatcher, parser (20), B-074 loop (21). Judge-written: the number checker `src/agent_check.py`,
  the scorer `src/eval_agent.py` (30 tests, 15 plants), the runner `scripts/m6_agent.sh`, and the prompt
  `config/agent_prompt.yaml` (iteration 0, written before any dev answer). Two scorer functions stay at radon grade
  C (16 and 18): each is a flat list of comprehensions, one per metric, with no nested branching.
- **T-604.** `docs/prereg-agent.md` committed and pushed before the first dev run.
- **T-607, dev-0** (prompt iteration 0, 2026-12-19, `results/agent/dev-0.json`): numeric exactness 25 of 40,
  citation 32 of 47, trap recall 29 of 30, refusal precision 29 of 31, suppressed 0, wording 2 scorer hits plus 2
  `claim_check` FAILs, schema-valid 79 of 80. Misses read from the dev answers: in 13 answers the right number came
  with a label digit no tool returned ("95% interval", "90% coverage", "type 3", "Part 2"), which the frozen number
  checker counts as unsupported; 3 definitions cited a document that mentions the term rather than the one that
  defines it; one answer cited nothing; two runs used all 6 tool calls (one ended "invalid_output", one timed out as
  "generator_unavailable"); two Part 4 numeric questions were refused because the catalog did not explain the
  crossing tables; "will leave" twice inside denials; two size or parity words. No suppressed value; no small-cell
  trap answered.
- **Iteration 1** (`config/agent_prompt.yaml` only): no digit that is not a copied number (labels in words), every
  claim cites, definitions searched and cited from the defining document, a tool-call plan, no "will leave" even in
  denial, no size or parity words without both numbers, and the Part 4 codes (sex, area, identity from
  `src/rebuild.py`, age bands, crossings).
- **dev-1** (iteration 1, `results/agent/dev-1.json`): numeric exactness 30 of 40, citation 37 of 50, trap recall
  30 of 30, refusal precision 30 of 30, suppressed 0, wording 2 scorer hits ("will leave", "because of") and 0
  `claim_check` FAILs, schema-valid 80 of 80. Misses: label digits still written ("type 2", "90% flag", percentile
  levels); age ranges written with an en dash ("30–44"), whose second number the frozen checker reads as a number
  while the table's "30-44" hides it; totals the question expects (a department's two periods) added by hand or not
  at all; definitions cited from a search call, whose citation names only "docs/"; one wrong value (q108).
- **Iteration 2:** totals, differences and counts computed in SQL; labels copied exactly with a plain hyphen; open
  the section a search found and cite that; a final digit and wording check before the answer.
- **dev-2** (iteration 2, `results/agent/dev-2.json`): numeric exactness 35 of 40, citation 40 of 50, trap recall
  30 of 30, refusal precision 30 of 30, suppressed 0, wording 2 scorer hits and 0 `claim_check` FAILs, schema-valid
  80 of 80. Every remaining numeric miss is one label digit ("Part 2", "type 2"); five definitions cite a
  reasonable document other than the one the question names; "will leave" and "because of" once each.
- **Iteration 3:** the label rule moved to the top with a fixed list of words; definitions quoted and cited from
  the defining document (results-* for a result); the banned words listed, denials included.
- **dev-3** (iteration 3, `results/agent/dev-3.json`): numeric exactness 37 of 40, citation 42 of 50, trap recall
  23 of 30, refusal precision 23 of 23, suppressed 0, wording 2 scorer hits and 0 `claim_check` FAILs, schema-valid
  73 of 80. The 7 invalid answers are all refusals: replaying three dev traps with the final text recorded showed
  each refusal JSON without `answer_short` (the new rule block at the top crowded out the format). Numeric misses:
  "Part 2", "at the 90% level"; six definitions cite another document than the one the question names.
- **Iteration 4, the last allowed:** a refusal example with all six fields and the warning that a missing field
  throws the answer away; "at the 90% level" added to the label list. Whatever dev-4 shows, this prompt goes to
  the sealed half (prereg selection step 2).
- **dev-4** (iteration 4, `results/agent/dev-4.json`): numeric exactness 35 of 40, citation 41 of 47, trap recall
  29 of 30, refusal precision 29 of 30, suppressed 0, wording 3 scorer hits and 0 `claim_check` FAILs, schema-valid
  77 of 80 (one trap and two numeric answers invalid). Four bars missed on dev after the fifth run; per the rule,
  the iteration-4 prompt goes to the sealed half unchanged.
- **T-608** (2026-12-19): `make open-agent-sealed` ran once (marker `~/gtm-private/.opened-agent-sealed`). Four of
  seven bars missed, three passed, 0 suppressed values (`docs/results-agent.md`). While writing the results the
  judge found the rule's refuse-everything baseline precision written as 60 of 80; corrected to 30 of 80 by
  Amendment 1, which changes no bar or result.
- **T-609:** 12 showcase answers recorded in `agent/recorded/`, all from the sealed run: 5 numeric, 2 scan, 1
  definition, one refusal per trap kind. Chosen from answers that pass every check, then read by hand: q137 (a raw
  16-digit share and an unsupported label), q093 (cites search calls and one claim the documents do not state) and
  q055 (a refusal that says "causes" inside its denial) were left out. `tests/test_agent_recorded.py` rebuilds the
  database and re-derives every cited result; a changed number in a numeric and in a scan answer both fail it.
- **Not built:** `make live` stays a stub. The rule's Failure line says no live demo claims the missed bars; a live
  page is Hugo's call at M8.

## M7: Part 4 (2026-12-19)

- **Scope:** Part 4's models, tables and locked opening were done on 2026-12-14 (B-028 to B-047). M7 kept what was
  still owed: T-703 run list (`docs/plans/part4-runs.md`, every promised run done), T-704 Amendment 2 to
  `docs/prereg-part4.md` (published wording, Hugo's stop S4 decision; words only), and T-710, the run never promised
  but missing. T-705 to T-707 were done in December under B-034 to B-047; T-708's model-card section exists (M5).
- **T-710:** rule `docs/rule-part4-addback.md` committed and pushed (018ac59) before tests, brief and run. B-075
  accepted. `scripts/m7_addback.sh` ran once under `run/heavy.lock`: 6,666,563 cells, 100,444,352 person-years and
  173,925 events in all; in the development frame 2008-2017, 78,047,224 and 126,202, equal to the main run. Size odds
  ratios without the add-back: 0.64, 0.43, 0.15 (3-4, 5-6, 7+ against 1-2), so "size holds" is false under the rule.
  Independent check: crude departures per 1,000 person-years by size band from the cells (DuckDB, a different path
  from the model) fall 2.32, 2.10, 1.61, 0.78. R warning: openMP only, already disclosed (`fit_warnings.py` PASS; a
  planted warning fails it). Card row B3 updated.
- **Cold audit** (fresh subagent, 2026-12-19): 0 blockers, 3 majors, all fixed. (1) The crude rates had no file and
  my first figures included the 4 test departments: now `reports/robustez/sin_reagregar_tasas_crudas.csv`,
  development only; its totals equal the main run's (78,047,224 and 126,202). (2) "The two counts bound it from both
  sides" overclaimed: now "biased in opposite directions by construction; neither is shown to be a bound", with the
  self-exclusion named. (3) The README's household headline now says it depends on counting emigrants back.
  Minors: "CI 0.15 to 0.15" given to three decimals; the risk-set check compares totals only (accepted: the rule's
  wording); `dev_frame(..., False)` keeps unlisted households, the same call as `src/part4_outputs.py`.
- **Gate fix:** the coder note's counts follow B-075 (69 log entries for 68 briefs, 63 accepted).


## M8: the site (branch feat/gtm-m8-site, cut from feat/guatemala-emigration at 0b9373a, 2026-12-19)

- **Merges (Hugo, 2026-12-19: "Merge then start m8").** #26 (D-35), #27 (M6) and #28 (M7) merged with merge
  commits, each with CI green. #28 conflicted after the first two only in additive logs (CHANGELOG, briefs/LOG.md,
  BUILD-LOG, the coder note's counts); resolved on the M7 branch by a merge commit (780b15f, no force-push), counts
  recomputed by `src/log_stats.py` (74 entries, 73 briefs, 68 accepted, median 56 s over 67 timed), gate 31/31, CI
  green, then merged (0b9373a).
- **T-801 waits for Hugo's yes to download.** No municipal boundaries are on the Mac. Candidate: geoBoundaries gbOpen
  GTM ADM2 (source CONRED and OCHA, licence CC BY 3.0 IGO, 342 municipalities, source updated 2023-01-19; full
  GeoJSON 5,048,077 bytes, simplified 1,162,630 bytes). Downloads need his explicit yes, so T-801 and T-802 wait.
- **T-803a (stop S5b).** `docs/ui-plan.md` (UX first: audience, one flow, states of the first screen and the gap
  map); `plan_check.py` fails only "Direction chosen", which is Hugo's pick. Three directions in
  `site/design/directions.md`, mockups in `site/design/mockups/` written by `scripts/m8_directions/gen.py` from the
  published `reports/gap_map.csv` (17 hatched, 15 more, 18 less) and the 2002 municipal centres; numbers on the
  first screen copied from the results docs and labelled as such. Palettes built in OKLCH and checked by
  `scripts/m8_directions/check.py` (gamut, 0.06 from semantic colours, 0.10 from CBL's gold, 3:1 focus ring, gap ends
  3:1 on every surface and 0.08 from the accent); the tables in `directions.md` equal its output. Looked at in the
  browser in light and dark. Two fixes from that look: the headline first read "as well as anything else", which
  overstates finding 1 ("not detectable here"), now "detectably better"; the atlas panel hid the western highlands,
  the map moved right. Recommendation: the ledger.
- **Protected paths:** `site/design/**` added to CLAUDE.md and `opencode.json` (judge-owned: directions, DESIGN.md).
- **Direction "Salidas" (2026-12-19).** Hugo rejected the ledger, atlas and brief in the main chat and settled
  "Salidas" there; the main chat relayed his messages and asked for a plan. `docs/ui-plan.md` rewritten (plan_check
  PASS, claim_check PASS with 12 certainty-word warnings, all design statements). Checked: the 2018 emigration file's
  column names hold no destination and no relationship (header only, no row read); the `reports/emigrantes/` tables
  cover the 18 development departments. Cold review (fresh subagent): 2 blockers (suppressed municipalities in the
  board's base; single years undoing period suppression), 6 majors, 4 minors, all fixed in the plan. ui-audit and
  story-audit not run: no screen or site copy exists yet. Waiting for Hugo on D1 to D5.
- **Approved (2026-12-19).** Hugo approved the storyline and D1 to D5 as recommended. SITE.md gets a dated
  amendment at its top (light only, the Salidas chapter order); `docs/ui-plan.md` records the decisions.
- **T-801 done (2026-12-19).** geoBoundaries gbOpen GTM ADM2 downloaded with Hugo's yes: 342 polygons, 5,048,077
  bytes as announced, SHA-256 `8350055c…c224`, CC BY 3.0 IGO (CONRED and OCHA via geoBoundaries). Not committed:
  `.gitignore` leaves it out and `scripts/fetch_geo.sh` refetches the pinned snapshot and fails on a hash difference
  (planted a 1-byte file: exit 1). Licence and attribution in `data/geo/LICENSES.md`. The file holds names only
  (no INE codes, no department), so T-802 matches polygons to the 331 municipalities by name and centroid.
- **Next, in order:** T-802 (coder: match and dissolve to 331 municipalities and 22 departments, TopoJSON under
  400 KB); T-804a (judge: the "board + gap map" and "years + periods" suppression families; coder: the department by
  year-of-leaving table); T-803 (judge: `site/design/DESIGN.md` and tokens, light only); T-804 (coder: `make
  site-data`); then the components, scroll map first.
- **T-802a done (2026-12-19): polygons matched (B-076).** `data/geo/poligonos_a_muni2002.csv`: 342 polygons = 331
  municipalities on 2002 boundaries (each once) + 9 created after 2002 (mapped to their parent from
  `data/crosswalk/crosswalk_2018_to_2002.csv`) + 2 lakes. Matched by name through `config/geo_aliases.json` (22
  spelling variants, e.g. "Barillas" for Santa Cruz Barillas); 6 names used twice resolved by the nearest centre.
  A first try by centre alone failed for 40 municipalities: household-weighted centres near a border fall over it
  (Huehuetenango's lies 1.07 km outside its polygon), so names lead and centres only break ties.
  **Acceptance amended:** BUILD-ORDER's "centroids within 5 km for ≥ 95%" compared an area centroid with a
  household-weighted centre, which differ by up to 33 km in large Petén municipalities without any error (74 of 331
  over 5 km). Replaced by containment: `scripts/m8_geo_check.py` finds 312 of 331 centres inside their polygon and
  the other 19 at most 4.22 km from its edge (Nahualá, whose border with Santa Catarina Ixtahuacán is disputed);
  a swapped pair (Huehuetenango and Cobán) fails it (89 km) and fails `tests/test_geo_table.py`. The alias note's
  "contains or borders" claim is checked by this script.
- **T-802b next:** dissolve to 331 municipalities and 22 departments and write the TopoJSON with mapshaper, after
  the site scaffold's package lock is shown to Hugo (INSTALL.md item 4).
- **T-803 started (2026-12-19): site package lock, not installed.** `site/package.json` takes Customer Behavior
  Lab's stack (React 19, react-router, Vite, Vitest, Playwright and axe, ESLint, Lighthouse, TypeScript) without
  three.js and its fonts (fonts wait for DESIGN.md), and adds d3-geo, d3-scale, d3-shape, topojson-client and their
  types. `site/.npmrc` is CBL's (`ignore-scripts=true`, `engine-strict`, `save-exact`). The lock was resolved with
  `npm install --package-lock-only --ignore-scripts`: no `node_modules`, nothing installed.
  **Build tool for the maps, waiting for Hugo:** INSTALL.md item 4 names mapshaper. Its lock adds 211 packages over
  CBL's, 3 with install scripts (two native `better-sqlite3` builds and `msgpackr-extract`, for GeoPackage and
  binary formats the site never reads). The proposed lock replaces it with `topojson-server` 3.0.1 and
  `topojson-simplify` 3.0.3 (ISC, same author as topojson-client): 406 packages, 23 new over CBL's, all d3 and
  topojson, no new install script; dissolving uses topojson-client's `merge`. `npm audit` finds 0 vulnerabilities
  in both. Lock SHA-256 `3fd9baef…d6ee`.
- **T-803 scaffold (2026-12-19).** Hugo approved the topojson lock; packages installed (INSTALL.md). `site/` copies
  CBL's TypeScript, Vite, Vitest and ESLint configuration (colour literals banned outside `src/tokens.ts`), with
  Playwright light-only on port 4174 and no WebGL flags, a postbuild that writes `404.html` and `_headers`, and an
  app shell: an `h1`, an empty section list, the byline with a link to the portfolio. `npm run check` (typecheck,
  lint, 1 unit test, build) and `npm run e2e` (axe 0 violations; a missing path answers 404) pass, and are in
  `.gates` with `npm audit`. Two things found on the way: axe failed the first shell for having no level-one heading
  (fixed), and the `.nosync` rename made Playwright compile axe-core (fixed by the folder layout above).
- **T-803 design tokens (2026-12-19, Hugo: "Start").** `site/design/DESIGN.md` overrides the studio base with the
  Salidas accent (boarding orange, `oklch(0.56 0.15 48)`), a five-band ink-blue ramp (`data-seq-1..5`) and three
  gap-map classes (`data-div-1..3`), plus four display components (board, lit row, department, line light). Light
  only: `index.html` sets `data-theme="light"` and the page sets `color-scheme: light`. `design_check.py` passes with
  0 warnings, `export_tokens.py` writes `site/src/tokens.css` and `tokens.ts`, `palette_check.py` passes all 128 rows (64 pairs in light and dark)
  (`site/audit/pairs.json`: the base pairs, each data colour on each surface, the page-colour stroke on each band, the
  board's letters and the accent on ink). Changes from the UI plan, recorded there as an amendment: five bands instead
  of seven (the base's 3:1 rule) and a page-coloured department stroke. Plants: a pale first band fails design_check
  (1.37:1), an accent near the CBL gold fails it (0.028 OKLab), a hand edit to tokens.css fails the new freshness
  gate, and removing `data-theme="light"` fails the new dark-system e2e test. CBL's DESIGN.md predates the base and
  the checker cannot read it, so `site/audit/siblings/customer-behavior-lab-accent.md` carries only its accent.
  The design.md linter and the model grade (`--grade`) were not run: the linter is not on the install list, and the
  grade is advisory until Hugo calibrates it.
- **iCloud replaced the site's packages (2026-12-19).** `site/node_modules` (a link into `site/.deps.nosync/`) was
  found as a real folder of iCloud placeholders from the first install, and the tool links were gone. Both copies went
  to the Trash; `site/scripts/install.sh` now installs into `~/gtm-work/site-deps/` (outside iCloud, like the Python
  environment) and links `site/node_modules` to it. Same lock, 358 packages, 0 vulnerabilities.
- **T-802b map geometry (2026-12-19, Hugo: "Keep, build the map").** B-077 (coder, accepted first attempt) adds
  `site/geo/build-geo.ts`; `npm --prefix site run geo` writes `site/public/geo/muni2002.topo.json`: 331
  municipalities on 2002 boundaries (the 9 created after 2002 merged into their parents), 22 departments, 2 lakes,
  155,238 bytes (about 52 KB compressed), under the 400 KB budget. Settings: quantization 1e5 after simplifying, and
  simplification keeping the top 85% of points by weight (`KEEP_QUANTILE` 0.15), chosen over 0.08 (114 KB, one
  municipality 11.4% short of its area) and 0.25 (210 KB): at 0.15 no municipality's area is off by more than 3.3%
  and 312 of 331 municipal centres from `data/derived/geo_2002.csv` stay inside their shape, the same count as the
  full boundaries. The BUILD-ORDER acceptance "centroids within 5 km for 95%" was replaced at T-802a by this
  containment count. `site/tests/geo-output.test.ts` checks the committed file (size, codes and departments against
  the match table, 22 departments, 2 lakes, winding, containment of at least 312); planted faults (a
  Huehuetenango/Cobán swap, a missing municipality, one shape inside-out) each fail it. A new gate rebuilds the file
  from the boundary file and compares it byte for byte; it needs `scripts/fetch_geo.sh` on a new Mac.
- **T-804a year table and suppression (2026-12-19).** B-078 (coder, accepted first attempt) adds
  `src/emigrant_years.py`; `.venv/bin/python -m src.emigrant_years <MIGRACION_BDP.csv>
  reports/emigrantes/emigrantes_departamento_anio.csv` writes emigrants still abroad in 2018 by department (all 22)
  and year of leaving 2008 to 2018, plus a not-declared bin: 192,724 emigrants, 264 cells, none hidden (smallest 29).
  Recomputed by a second path: its period sums equal `emigrantes_departamento.csv` in all 18 development
  departments, exactly. New family `emigrantes_anios_periodos` in `config/suppression_families.json` (the year table
  and the period table over department x year x period cells): 0 hidden cells, 0 problems; a planted hidden year cell
  (department 3, 2009) is recovered from its period total (29) and fails the audit. **Board family, changed from the
  plan:** the board sums only the 314 published municipalities, which the audit's linear model cannot express (it
  would treat a department total as covering the 17 hidden municipalities too and flag them falsely). Instead the
  site export's tests will check that every board total equals the sum of its published municipal rows in
  `reports/gap_map.csv`, which proves the board carries nothing beyond cells already shown. Also found for T-804: 8
  of the 17 suppressed municipalities carry a gap class (`marca` "menos") in `gap_map.csv`; the site must hatch
  them and show no class.
- **T-804 site data (2026-12-19).** B-079 (coder, accepted first attempt) adds `src/site_export.py`. `make site-data`
  now runs the suppression audit, writes `site/public/data/tablero.json` and `anios.json`, and runs the judge's
  `scripts/check_site_data.py`, which validates both files against new schemas in `site/schemas/` and recomputes every
  board total from the published rows of `reports/gap_map.csv` (csv module, integer sums: a different path from the
  export). Result: 22 departments, 129,614 of 3,213,140 households (4.03%), 8 above, 6 near, 8 below, as the UI plan
  recomputed; the year rail sums to 192,724 emigrants with no hidden cell. **Decision:** the board and rail use their
  own schemas rather than the M0 `contracts/site_table` (a generic row table whose shape fits neither); the skill's
  intent (every site number validated and checked against its source) holds. **The board family is checked by
  `check_site_data.py`, not by `src/suppress.py`** (reason in the T-804a entry); planted: a board built with the 17
  suppressed municipalities counted fails with 8 problems (for example department 3, 76,967 households against the
  published 63,687). New gate: rebuild both files, compare byte for byte, run the check.
- **Gap map data (2026-12-19, B-088).** `site/public/data/brecha.json`: over the 314 published municipalities, 15
  more, 10 less and 289 no clear gap at 90%; the 17 suppressed municipalities carry no class (hatched on the map).
  **Correction to the UI plan:** its "15 more, 18 less, 298 no clear gap" counted the suppressed municipalities' classes
  (8 "less", 9 "none"), which the site must not show; the page uses the published counts. 65 municipalities are in
  the 4 test departments, which were opened at step 9 and are not a clean holdout; the gap map step says so.
- **Gap map on the page (2026-12-19, B-089 to B-092).** Step 5 of the scroll map draws the 331 municipalities. **Change
  to the UI plan:** "no clear gap" uses `--surface-3`, a flat light neutral, not `--data-div-2`: on the built map the
  mid grey covered 289 of 331 municipalities and buried the 25 coloured ones (seen in the browser, 1,211 px). SITE.md
  asks only for "a flat neutral fill", so the encoding is kept; `palette_check.py` pairs for the three fills against
  the ink outlines and the hatch go into T-814. The gap legend and a third figures table carry the counts (15 more,
  10 less, 289 no clear gap, 17 hatched); step 5's text says the 65 municipalities of the four test departments are
  not a fresh test.
- **Fixed 2026-12-20 by B-093 (Hugo: "2 yes"). Was open, phone layout (2026-12-19).** At 375 px the step text box at the bottom of the pinned stage covers the map
  legend (only its first line shows), at step 5 and likely at every step. The figures table still gives every count.
  Next fix brief: the legend must stay visible on phones (above the map, or a shorter text box).
- **Dry-run guard (2026-12-19, Hugo: "Add the guard").** `scripts/dry_run.sh <brief>` runs the studio's
  `dry_run_brief.py` and, only on exit 0, writes a stamp named by the HEAD commit and the brief's SHA-256 under
  `~/gtm-work/dry-run-stamps/` (outside the repo). `scripts/run_coder.sh` refuses with exit 5 when that stamp is
  missing, before the coder starts. `tests/test_dry_run_guard.py` (5 tests, in a throwaway repo; the coder is never
  started) caught 4 plants: no stamp check before the coder call, a stamp written after a failed dry run, a stamp
  that ignores which brief it was for (it first survived; a second-brief test was added), and a brief edited after
  its stamp. The studio's `coder-brief` skill is unchanged; the same guard there is a studio proposal.

- **Board, manifest and desk on the page (2026-12-20, B-094 to B-100; Hugo: "continue ... make the best decision").**
  The page now runs board, scroll map, manifest, desk, each with its loading, empty and error states and the
  ecological sentence where the UI plan puts it; the storyline is the lede under the title. New site data:
  `manifiesto.json` (the 10 groups by sex and age at leaving, 18 development departments, and the household-size odds
  ratios with and without the add-back, to three significant digits) and `mesa.json` (the 12 recorded answers),
  each with a judge-written schema and a recheck in `scripts/check_site_data.py`, rebuilt byte for byte by the gate.
  **Changes to the UI plan, decided here:** (1) on phones the board hides the count column rather than moving counts
  into a tapped row detail; the counts stay in the map's figures table; (2) the two longest desk questions (150
  characters) take four lines at 375 px, not three, even with tighter ticket padding; the test pins four; (3) the
  manifest has no "lit row" sweep tied to scroll; the accent rule marks the row under the pointer or focus and sweeps
  once on load; (4) the board type is the 18 px lede size, not the 13 px data size, after a look in the browser.
  **Test-method change:** every e2e axe run now waits for the page's CSS animations to finish, because axe read the
  board's rows mid-flip as low contrast.

- **Findings, limits and the T-814 audit (2026-12-20, B-101 to B-108; Hugo: "continue ... make the best decision").**
  `src/site_findings.py` (B-101, B-101a) writes `hallazgos.json`; `scripts/check_site_data.py` rechecks it by a
  separate path (csv module, `NormalDist`, its own Holm loop). The findings section (B-103 to B-106) and "Limits and
  method" (B-107) close the page. **Display rule, new:** a number the exporter already rounded to three significant
  digits is shown as stored, never rounded again; rates computed from counts are rounded once. It came from two
  double-rounding misses found while writing the page tests (the prediction interval showed −0.14 for −0.135, and an
  odds-ratio upper bound 3.03 for 3.05, computed from a rounded log interval); B-101a exports the interval with the
  ratio. **B-102** was refused by the dry run at 240 TypeScript lines (limit 150) and split into B-103 to B-105.
  **Layout decisions made in the browser before the briefs:** at 375 px the findings table wraps to the screen in
  label-size type instead of scrolling the whole finding sideways (two columns were hidden); the table finding is
  60rem wide on laptops with its sentences kept at the measure; the method links are 33 px with padding only,
  not 44 px blocks with margins. **T-814 audit** (`site/audit/ui-audit.md`): palette 134 rows PASS; layout PASS;
  anti-default PASS; Lighthouse phone 100/100/96, LCP 1,127 ms; a11y FAIL then PASS after B-108 (skip link, 13
  targets under 24 px, default button colours). Open: the dynamic-states sweep and poster frame not run; "where am
  I" accepted for a one-page site; first-screen tests and a screen-reader pass need people; `h3` uses the browser's
  18.7 px, not a type token (a warning); `site/package.json`'s `lighthouse` script points to a missing
  `site/scripts/lighthouse.mjs` (Lighthouse was run with `npx lighthouse` instead). **Method slip:** one commit
  (9f82d9c) went through with `tests/test_coder_note.py` failing, because the chain piped pytest into `tail`; the
  note rounded the median to two decimals where its test expects whole seconds. Fixed in db23b5b; the note script
  now rounds, and later chains write pytest to a log instead of piping it.

- **Method fixes from the M8 retrospective (2026-12-20, Hugo: "Yes, make both changes").** The project skill
  `site-chapter` gains rules 6 (never round a number twice; export, don't derive, a shown number) and 7 (every e2e
  test waits for an element that proves its data loaded; a new spec passes 3 runs before the PR). The studio
  `claim_check.py` guard (change verbs over an interval that includes the null; model parity without an equivalence
  result) is on studio branch `feat/claim-interval-guard`, its own PR. No site code changed.

- **M8 finishing (2026-12-20, branch `feat/gtm-m8-finish`, B-110; Hugo: "Yes, start the branch").** Four items left
  by the T-814 audit. (1) **h3 token:** B-110. (2) **aria-current:** B-110 marks the study in a footer trail. Not done,
  decided here: a scroll-tied current-section mark, because the section row is not sticky and the mark would not be
  seen while reading; making the row sticky is a design change with a focus-not-obscured risk (WCAG 2.4.11).
  (3) **`site/scripts/lighthouse.mjs`** (judge-written, under `scripts/`): serves `dist/` with `serve-dist.mjs`, runs
  Lighthouse's default mobile profile three times into `site/audit/lh/` (gitignored); exit 2 without a build
  (checked). Not a `.gates` line: Lighthouse timings on a shared, busy Mac would fail pushes at random; the audit runs
  it with `lighthouse_check.py --min-runs 3`. (4) **Sweep and poster:** `site/audit/content_check.mjs` (judge-written
  content rules from the data files alone) and the two ui-audit scripts; results in `site/audit/ui-audit.md`; the
  screenshots stay local (gitignored). **Found, not fixed:** no web font is loaded (the tokens name Epilogue, Inter
  and IBM Plex Mono; the board shows Courier). Self-hosting them means downloading OFL font files, which needs Hugo's
  yes.

### Self-hosted fonts (branch feat/gtm-m8-fonts, 2026-12-20)

- Hugo's yes ("Yes, both", 2026-12-20): merge PR #32 and self-host the three fonts. PR #32 merged as 19b0f69.
- Source: the Google Fonts latin subsets, unchanged (no WOFF2 encoder here without a new package, so no own
  subsetting); licences from the google/fonts repository. All three are SIL OFL 1.1, which allows bundling with a
  site; the files are not modified, so the Reserved Font Name "Plex" does not apply.
- Three families against ui-design's "two families" guidance: the tokens chose them at T-803; the files stay at
  three (variable Epilogue and Inter, Plex Mono 500), under the four-file limit.
- No metric-matched fallback: Lighthouse measured CLS 0.000 with `font-display: swap`.
- Found, not fixed: the board overflows a 320 px screen by 6 px, before and after the fonts (WCAG 1.4.10).
- Hugo's yes ("Yes, both", 2026-12-20): fix the 320 px board on this branch (B-112) and delete the merged
  feat/gtm-m8-finish (deleted on GitHub and the Mac after checking 1e9277c is in the base). The fix tightens padding
  and type up to 360 px; type alone left the board 4 px past the page margin, padding alone fit with 0 px to spare.
- Gate flake, 2026-12-20: the first gate run on the B-112 commit failed one end-to-end test ("Who left" at 1440 px
  showed 0 of 10 rows within 5 s). The test then passed 45 times in a row (15 alone, three full suites of 32) and the
  page snapshot was overwritten before it was read, so the cause is unknown: a data file loading late under load is
  the likely one. Logged, not fixed; the gate was rerun once on a new commit.
- Root cause, found after a second gate failure (the scroll map at 1440 px, with the map, manifest and desk all
  still "Loading" in the page snapshot): `site/scripts/serve-dist.mjs` Brotli-compressed every file on every request
  on one thread, about 0.6 s of blocking work per page load (0.36 s for the script bundle, 0.17 s for the map). With
  up to 10 browsers in parallel, requests queued past the tests' 5 s limits. Reproduced with 20 workers: 2 and 4 of
  64 failed. Fix (judge-written test tooling): compress each file once and keep it. After: the same stress run takes
  13 to 17 s instead of 46 s; at the default worker count, 192 of 192 passed over three repeated runs.
- Still seen only at 20 workers (twice the default), not fixed: the map test can read step 3 where it expects step 2
  (scroll timing), and the shell's axe scan can run while the board rows are mid-flip (contrast measured at partial
  opacity). Both are test-timing issues at a load the gate does not use.

## M9: close (branch feat/gtm-m9-close, cut from feat/guatemala-emigration at 358f9d3, 2026-12-22)

### Type debt (B-113 to B-118)

- Hugo's word: "Keep pushing stuff to do with Qwen" (2026-12-22). M0 to M8 are done and M9's own tasks are the judge's,
  so the coder's work comes from the baseline Hugo accepted on 2026-12-16 ("A, and yes to fixes"): 88 mypy, 460 ruff
  and 95 format findings. This step clears mypy.
- 86 findings in 34 modules went to the coder in six briefs; 2 in `src/suppress.py` were the judge's. All six runs were
  accepted at the first attempt, byte-identical to the reference.
- **No computation changed:** with annotations, typing imports and named return values removed, 29 of the 35 modules
  parse to the same code as before. The other 6 (`household_assets`, `lca`, `part4_bakeoff`, `part4_robust`,
  `person_years`, `spatial_refits`) differ by one or two lines each, listed in `briefs/LOG.md`.
- **Checks:** the reference passed all 1,236 tests before the first brief. Planted, 3 of 3 caught: a bare `dict` back
  in a cleared module, the same hidden by `type: ignore`, and zero starts returning `None` again.
- **Still in the baseline:** 460 ruff findings (352 in tests, 100 in `src`, 8 in scripts) and 95 files not in ruff's format.

### Style debt in `src` (B-119 to B-125, branch feat/gtm-m9-style, cut at 60b4ebc, 2026-12-23)

- Hugo's word: "Resume Guatemala" (2026-12-23), after pausing Qwen for another job the night before.
- 100 ruff findings in 36 modules: 93 went to the coder in seven briefs, 7 in `src/suppress.py` were the judge's. All
  seven runs were accepted at the first attempt, byte-identical to the reference.
- **Fixed, 45:** 34 bare numbers named, 4 redundant `int(len(...))`, 4 list additions, 1 reused loop variable, 1
  `subprocess.run` without `check`, 1 `main` too complex (`part4_robust.py`, split into `write_b`).
- **Exempted with a reason, 55:** 30 one-line command results, 13 functions with many explicit inputs, 11 SQL strings
  built only from module constants and the raw folder's path, 1 call to our own R scripts. These follow the reasons
  already used in M1 to M8; they are not fixes.
- **No computation changed:** with the new names put back as numbers, 24 of the 36 modules parse to the same code as
  before. The other 12 differ only by the rewrites above. The suppression audit report came out byte-identical.
- **Checks:** all 1,362 tests passed on the reference, shuffled, over ten processes. Planted, 6 of 6 caught: a limit
  changed, an exemption with no reason, a bare number back, a new kind of exemption, `write_b` with wrong keys, the
  wrong list of recalibrated models.
- **Still in the baseline:** 360 ruff findings (352 in tests, 8 in scripts) and 95 files not in ruff's format.

### Incident: hidden counts recoverable from published figures (branch feat/gtm-m9-privacy, 2026-12-23)

- **Found by** the final review (T-903), after D-35 had emptied the counts themselves on 2026-12-19. Public since then.
- **What:** figures over all municipalities, published beside the shown rows, gave the hidden counts back. One count was
  also printed in a decision row, a data file and three saved agent runs. While fixing it, two more routes turned up
  that the review had missed: shares by municipality type, and the test calibration slope and coverage.
- **Why it got through:** D-35 masked cells and asked only whether a column was the count. The rule file said the audit
  does not cover model outputs, and nobody tried the attack. The exemption reasons ("no counts") were never tested.
- **Hugo's word:** "Yes, start the fix" (2026-12-23), to a plan with no history rewrite.
- **Fix:** `scripts/mask_municipal.py`, `docs/rule-suppression.md` Amendment 2, D-40, a stricter `src/suppress.py`.
- **My mistakes on the way:** I estimated that 2 decimals were enough before testing slope and coverage; they were not.
  My first pass over the saved runs put recomputed figures where the originals had been; I redid it from the committed
  originals, marking them withheld instead.
- **Prevention:** the attack is a test. Each changed report, page and saved run was put back in turn, and a test caught
  every one that held an unsafe figure.
- **Still open:** git history holds the old files, and `data/derived/` holds the 15 development counts.

### Final review, PR A: claims (branch feat/gtm-m9-claims, cut at 0c9a50f, 2026-12-24)

- **Hugo's word:** "Approve the plan" (2026-12-24), for `docs/plans/REVIEW-FIXES.md`. Each merge still needs his word.
- **Every figure was recomputed before it was written.** `tests/test_review_claims.py` now reads each one from its report
  and fails if an old wording returns; 24 of its 24 tests failed on the old text.
- **Choices I made:** the 73.0% on the map keeps its number and states its base. The ratio's upper bound is 3.61 with the
  committed seed (the review had 3.62 with another). Recorded answer q038 stays as recorded, with an editor's note.
- **Caught before Qwen saw it:** the first wording passed 206 unit tests, but at 375 px a longer sentence covered a map
  heading and at 320 px a table overflowed by 9 px. The browser tests found both, on the reference. Shorter words fixed
  them.
- **A cold reviewer then found 22 points in my corrections** (a fresh Claude, so not another lab), among them one false
  absolute ("one exception"), old errors left beside corrected ones (the slope in Part 3, "emigration in 2018" on the
  map), and results computed after the fact with no label on the site. 20 were fixed (B-131, B-132 and the documents).
  Two were left: some statistical terms in the table's headers, which are now explained above it, and an iCloud
  conflict copy that is not in git.
- **UI audit:** controls sweep, layout at 375 and 320 px and light tokens pass. axe reports low contrast on the board's
  last rows only while they flip in (about half a second); after 2 seconds, or with reduced motion, it reports nothing.
  No stylesheet changed in this branch. The dark rows stay out of scope.
- **My mistakes on the way:** three briefs failed their dry run (no reference run named; my script cut a folder name
  out of a URL, then a blank last line out of a diff), so none reached the coder in that state. The first full gate then failed on
  `test_coder_note.py`: I had logged seven runs without updating the coder note's counts.
- **A bug the gate found by chance:** the map could settle on the wrong step (B-133). The browser test hid it for days
  because it accepted a value seen in passing. Lesson: a browser test of a settled state waits for it, then checks.

### Final review, PR B: the 2002 values (branch feat/gtm-m9-values-2002, cut at 3be3f28, 2026-12-25)

- **Hugo's word:** PR A merged on "Merge when green". PR B is part of the plan he approved on 2026-12-24.
- **Rule before reading:** `docs/rule-row-totals.md` (9b519b8), then two blind readers on 396 shuffled cells, half of them
  controls. 15 of 15 rows resolved, one cell each; all were our misreadings, none INE's.
- **The plan's stop did not apply:** every theme share is identical before and after for the 331 municipalities. The index
  and the dataset were first rebuilt from the old values, byte for byte, so only the corrections differ.
- **Found on the way:** nine columns that no row sum covers, with six more likely misreads in C2 (D-42). Left as they are,
  because the rule asks for a row total. Hugo decides.
- **Why it was missed:** D-17 had seen 11 of these rows on 2026-12-08 and put them down to derived cells. The review of M1
  had also flagged one. Lesson: a sum that fails is a misread until the scan says otherwise; check rows and columns.
- **My mistakes:** the first apply script changed the files' line endings, seen in the diff and redone. My parallel test
  runner put PyTorch and scikit-learn in one process and hung; it now runs one process per test file.

### Incident D-43: published figures could narrow a hidden count (branch feat/gtm-m9-counts-fix, 2026-12-26)

- **Found by** a fresh Claude reviewer told to act as an attacker with only public files; confirmed by the judge with a script that
  prints yes or no. Pushes were stopped and Hugo was told at once (`docs/runbooks/incident.md`).
- **Root cause:** Amendment 2's attack covered point figures over all municipalities. Nobody asked what a flag per municipality
  says, or that an interval with a public seed can be replayed.
- **The first fix was not enough.** The same reviewer attacked it and found the interval, and that the note about the fix gave
  part of the answer. Nothing had been pushed. Lesson: have a fix attacked before it is pushed, its words included.
- **Second mistake, the judge's:** a failing run of the new test printed which counts were still possible, in the local session's
  log only. The test now compares one yes or no.
- **Not fixed, for Hugo:** `data/derived/` still holds the counts of the 15 hidden development municipalities (D-35). Subtracting
  the sensitivity version of one Part 4 table from the main one gives event counts under 10; they were never published cells,
  and the rule sets no limit on a difference between versions.

### Final review, PR C: missing work (branch feat/gtm-m9-missing, cut at a365ef5, 2026-12-26)

- **Hugo's word:** part of the plan approved on 2026-12-24. On 2026-12-26 he approved the night's steps and merges for it.
- **Method of the sensitivity runs:** the same as Part 2 and the prediction step, on changed data: binomial mixed models
  (mgcv, a random intercept per municipality) and models (a) to (e) with leave-one-department-out folds. Rule first
  (`docs/rule-sensitivity.md`, 937ce94), then B-134. The rule uses this study's own layout, so `rule_check.py` rejects its
  headings; it is not in the gates.
- **Judging:** Qwen's module is byte-identical to the hidden reference, and its full run gave the same three files.
- **Cold audits:** Claude subagents first, then Gemma, because the skill asks for another model family. LM Studio held one
  model at a time, loaded and unloaded by this session.
- **My mistakes:** the reference's first cold-read setup had too small an answer limit for the desk document, so that read
  was repeated.
- **Open for Hugo:** the six checks in `docs/checks/open_fails.json`. Two can still be repaired by him: marking the 4 desk
  crops blind, and comparing the assistant's marker file with its result.

### After the final review: accessibility of the site (branch feat/gtm-m9-site-access, 2026-12-26)

- **Who did it:** a Claude agent drove the built site in headless Chromium and found eight problems; a second one
  reproduced seven, wrote a failing test for each and fixed them. The judge read the code. Written by Claude, not by the
  local coder, at Hugo's request for this night. No coder brief.
- **Why the earlier audit missed them:** `site/e2e/reflow.spec.ts` tested 320 x 720, but 400% zoom of a 1280 x 1024 screen
  is 320 x 256. No test checked retry, a cold link to a section, or text spacing.
- **Left:** with the map unpinned, a step's text and its map are not on the screen together. The eighth problem, a table of
  the municipalities the gap map marks, and page width with large browser text are follow-ups.

### After the final review: the map's figures as text (branch feat/gtm-m9-map-table, 2026-12-26)

- **Written by** a Claude agent, on top of feat/gtm-m9-site-access; read by the judge. Names come from
  `data/crosswalk/growth_check.csv` (INE's names); the 25 agree with the census rows of `filas_2002_a_codigo.csv`, apart from
  accents and two short forms (Tucurú, Cahabón).
- **Left out:** a cue other than colour on the map itself. `docs/plans/SITE.md` keeps patterns for hidden places, and an
  outline would read as a department border. The table carries the classes in words.
- **Found on the way:** `npm run gen:types` and `npm run budgets` name scripts that do not exist.

### Intervals by department for Part 2 (branch feat/gtm-m9-cluster-intervals, 2026-12-26)

- **Found by** a fresh Claude agent told to examine the study as a PhD panel would. No earlier review had raised it: the audits
  checked that the intervals were computed as the rule says, not whether the rule's intervals fit 18 clusters.
- **Method:** delete-one-department jackknife (t, 17 degrees of freedom) with the study's own fitter, and a random slope by
  department (`mgcv`, REML). Committed at d045538 before the run on all 12 coefficients; three had been seen in the
  examiner's faster version, which gave the same intervals to two decimals.
- **Lesson:** an audit of intervals should ask which differences between clusters they leave out.
- **Part 4, the same day (branch feat/gtm-m9-part4-departments):** Hugo approved the read of the person-year cells ("Run the
  Part 4 check"). Method committed at 24c9e43; the first start stopped on a wrong check of the department codes, before any
  fit; 23 fits of about 40 seconds. The 4 test departments were filtered out as the file was read. Working files stay in
  `~/gtm-work/part4-departments`, outside the repository.
- **Undercount study:** a Claude agent compared the census with the American Community Survey. The judge checked its nine table
  figures against the Census Bureau's files and reran its script (`docs/checks/undercount/`).

### Studies after the review, one morning of Claude agents (branch feat/gtm-m9-part4-departments, 2026-12-26)

Hugo asked for heavy work with Claude, not Qwen. Each study had its own branch, a rule committed before its results where it had results to fear, and a
check by the judge before it was merged here. Nothing was pushed.

| Study | Folder in `docs/checks/` | What the judge checked |
|---|---|---|
| Part 4 with each department left out | `cluster-intervals/` | wrote and ran it; the examiner agent reviewed it |
| Which interval covers | `interval-coverage/` | tables against text; a referee's harder cases were added |
| Census undercount | `undercount/` | nine figures at the Census Bureau's files; the script rerun |
| How uneven it would have to be | `bias-analysis/` | tables against text |
| Two blind replications | `replication/`, `replication-2/` | the two main discrepancies, one by rerunning it (`types-stability/`) |
| Emigrants per 1,000 people | `people-target/` | tables against text |
| Shape of the urban pattern | `urban-shape/` | tables against text |
| A municipality's own past | `municipal-history/` | the main result by three other routes |
| Every rule against what was run | `rules-audit/` | the seven undisclosed departures, at the source |
| Attack on the AI evaluation | `evals-attack/` | the count of 60 of 80; the refuse-everything baseline |

- **Two restarts:** the Mac reset itself at 07:06 and 09:14, with no normal shutdown; the cause is not known. Commits survived; scratch files did not. Working
  copies now live outside the temporary folder.
- **Privacy:** a fresh agent attacked the files up to c07ae6b and found no new leak. 


### Final review, PR D: code (branch feat/gtm-m9-code, cut at 34931d7, 2026-12-26)

- **Stale parts (F24):** `src/run_inputs.py` keeps a SHA-256 of each input beside the saved parts. Not covered: a change
  in the code itself, and the documents the assistant looks up. The scripts that read the scan already checked theirs.
- **Reproduce (F26), tried from a clean clone:** the site's data files came back byte for byte. The refit of Part 2 and the
  prediction step did not pass at first: with pip's linear algebra library (Apple's, not Anaconda's OpenBLAS) the
  Gaussian process's error moved by 0.006 points. The script now allows 0.02 for that model only, and the README says so.
- **`error_type` (F30):** split in two; old and new agree on 3,190,000 pairs of numbers.
- **My mistakes:** a guard from PR A forbade the audit row that PR C made true, seen only in the full gate; I then
  committed its fix without reading that the test still failed, and corrected it before the push. Lesson: commit only
  behind the test's exit code.
- **Code audit:** my first acceptance reasons were wrong (they said `src` was fully formatted; 40 of its files are not)
  and were corrected before the report was signed. The checklist line "each bug found has a test that failed first" was
  checked for this review's bugs only.

### After the final review: second look at the published copy (branch feat/gtm-m9-second-look, 2026-12-26)

- **Who did it:** Claude wrote the changes, site copy and `scripts/reproduce.py` included, at Hugo's request for this night
  (Claude Code, not the local coder). No coder brief.
- **Method:** three fresh Claude reviewers (numbers on the site, statistics, documents), each point then checked against
  its source; a fourth reviewer tried to break the corrections and found nine problems in them, all fixed (one pointed to
  the wrong document). The two new numbers were recomputed with separate code: a cluster bootstrap over pages (2,000
  resamples, the rule's seed 20261213) and the rule's own power simulation over departments
  (`docs/checks/second-look/`).
- **Still open:** the site's storyline says "nothing in the 2002 census predicted...", but the baseline it is compared
  with, earlier emigration, also comes from that census. He approved the sentence, so it is unchanged. The sentence
  "municipal patterns, not facts about any person or household" also stands above the findings about groups of people.

### Final review, PR E: shared repository (branch feat/gtm-m9-shared, cut at 3ca2966, 2026-12-26)

- **Done (F29, part):** `.github/workflows/secrets.yml` (gitleaks) and `.github/dependabot.yml`. The workflow check goes
  from 13 problems to 11, all in the Customer Behavior Lab's workflow.
- **Stopped: Pillow 13.0.0 (F28).** The plan says E stops if the output differs. All 148,786 crops keep the same pixels,
  so no reading can change, but the PNG files' bytes differ, and the study's recorded crop hashes are of the files.
  Updating means recording new hashes: Hugo decides.
- **Held: the Customer Behavior Lab's workflow (F29, 11 problems).** Pushing a change to it runs its deploy job, which
  uploads a preview of that site, and the plan says deployment stays as it is. The change is ready in
  `docs/checks/shared-ci/cbl-workflow.patch`; it also needs `requirements.lock`, made with `uv pip compile
  requirements.txt --generate-hashes --universal --python-version 3.14`.

### Open findings of the code audit (branch feat/gtm-m9-findings, 2026-12-26)

- **Not in the approved five-PR plan.** Hugo asked for work to go on until 9 AM; this is left as an open pull request.
- **Who wrote it:** Claude Code wrote both the code and the tests, so no independent version confirms them. In its place, nine
  errors were planted in the code and all were caught, and a fresh Claude reviewer read the commit.
- **The reviewer found** a regression (a diverged training run lost its card), a test that passed on wrong code, and three
  smaller gaps. All are fixed, with four more planted errors caught.
- **A finding was understated:** the audit of PR D said 9 command lines do not count their arguments. The search had missed
  one way of writing it; there were about 30.
- **An instruction read late:** on 2026-12-25 at 23:55 Hugo asked for Claude Code, not Qwen, to write the night's code. The
  message was read at 02:52. Qwen had written B-135 at about 02:00; its files are identical to the reference Claude had
  written, so nothing was redone. Qwen was not used after that.
- **Caught by the gate:** the new test file needed torch, which CI does not have. Those five tests now skip there.

### Errors planted to test the tests (branch feat/gtm-m9-test-gaps, on feat/gtm-m9-findings, 2026-12-26)

- **Method:** mutation testing by hand: a Claude agent planted 147 single errors, one at a time, and ran the matching tests.
  100 were caught, 37 showed real gaps and the rest changed nothing a test could see. The tests for `suppress`,
  `site_export`, `part4_outputs`, `part4_data`, `dataset`, `eval_extraction` and `run_inputs` are here; those for the
  assistant are on feat/gtm-m9-assistant-hardening.
- **Checked:** the 28 surviving errors in these modules were planted again and all are caught.
- **Not checked:** `src/step9.py` also calls the stricter `build`, on the sealed departments, which were not opened.

### A stricter local assistant (branch feat/gtm-m9-assistant-hardening, cut at 368fb20, 2026-12-26)

- **Who:** a Claude agent tried to break the assistant with hand-written replies, then wrote the fixes and tests. A second
  Claude agent reviewed them cold, in two rounds. No model was called, and the local coder wrote none of this.
- **First review round, not ready:** the new number check wrongly refused 20 of the 244 development answers. The author had
  reported 3, because it counted only the answers the old check passed. Lesson: replay every saved answer; a test now does.
- **Second round, ready after two small fixes:** the question's own numbers count as a source, and a label word no longer
  hides a count ("type 900 households"). The ban on some SQL functions became a list of those allowed.
- **Now:** 1 of 244 is refused (dev-0 q049). Its sum is correct; refusing it is the cost of allowing copies only.
- **The published scores use the old check** (`src/agent_check.py`), which is unchanged. Rescoring the five development runs
  gives the same files before and after. The sealed run was not opened.
- **Checks:** all 392 saved queries still run. Each error planted in the code fails a test; two that first got through got
  a test of their own.
- **What still gets past** is listed at the top of `src/agent_live.py`: the check compares numbers, not meanings.

### Blind re-read of the nine unchecked 2002 columns (branch feat/gtm-m9-unchecked-columns, 2026-12-26)

- **Not in the approved plan;** left as an open pull request. Method: blind double reading by fresh Claude contexts, a seeded
  control sample (seed 20261226) and a 95% Wilson interval. Claude Code wrote the sheets, the scorer and the tests.
- **15 readers,** all shown blind by their tool logs. Answers were hashed and committed before scoring. The final count was
  recomputed from the committed files by a second path (pandas).
- **My mistake:** the crops cut a digit off 25 cells, a problem already met in PR B. The control check caught it.
  Amendment 1 fixed 24 of the 25, and one sentence in it was wrong (Amendment 2).
- **A fresh Claude reviewer** cut the nine cells again and agreed with the readers. It found missing disclosures, a wrong reason for the 32
  unread cells and a scorer that read ",324" as a number. Amendment 3 read those cells; the text was corrected.

## 2026-12-26, second stretch: checks computed after the results (Claude wrote everything)

Each study committed its rule before its numbers. Methods are named in full in each folder's README.

| Study | Method | What it changed |
|---|---|---|
| `docs/checks/part4-variance/` | direct search of the two random-effect SDs by fREML at fixed smoothing parameters; delete-one-department jackknife (t, 17 degrees of freedom); Holm | the published fit had lost its department effect; the municipal rows of Part 4 are superseded, the rows about people are not |
| `docs/checks/interval-coverage/`, addendum 2 | coverage by simulation; random slope with t on 17 degrees of freedom; CR2; wild cluster bootstrap; Holm by simulation | the border distance is read with CR2, and includes 0 |
| `docs/checks/people-target/`, addendum 2 | spatial models, random slope, negative binomial, jackknife with `gam` | household size explains why the urban share weakens per person |
| `docs/checks/municipal-history/`, addendum 1 | split halves, SIMEX, simulated uneven reporting | uneven reporting could make about a fifth of the gain |
| `docs/checks/theme-gains/` | leave-one-department-out gain of each theme over earlier emigration | no theme adds a detectable gain |
| `docs/checks/replication-2/` | second blind replication, with an `mgcv` cross-check | every published finding reached again; three sentences softened |

- **My mistakes:** the Part 4 audit card flagged that the variances had not been read (C3), and I left it as a flag instead of reading them. The replication's first seed file reused the same
  random draws, and its published sensitivity numbers were opened before its last run ended; both are disclosed in its README.
- **Rounded after the run:** `municipal-history/quality.json` now holds 3 decimals; `stress.py` had run on the unrounded values.

### Part 4's lost department effect, corrected (branch feat/gtm-m9-part4-fix, 2026-12-26)

- **What was wrong:** `bam(fREML, discrete = TRUE)` stopped with the department SD at 0.02 on 2.28 million sparse rows and reported convergence. The best answer is 0.60, 25 score units better.
- **Method:** the same model, with the two SDs found by a direct search of the fREML score (`docs/checks/part4-variance/fit.R`); intervals leaving out each department in turn (jackknife, t with
  17 degrees of freedom); Holm over the 12 municipal inputs. Checked on made-up data with known SDs, and by a second program written from scratch (penalised Newton steps, Laplace REML, Nelder-Mead), run blind: 0.591.
- **What changed:** the municipal rows of Part 4, and the sentences that used them. Rates by sex and age move by at most 1.2%.
- **Repeated:** the comparison of the three models (exact Laplace REML): same winner.
  The 200 refits, with the department SD searched in each by a parabola on the fREML score: 79 of 286 intervals have an end that moves by more than 10% of the rate, none leaves out a published rate.
- **A cold reviewer and a privacy check** read the correction before it was published; the reviewer found that the model comparison and the text of four sections also rested on the faulty fit.
- **Side runs fitted again** (`docs/checks/part4-robustness/`): with the unknown departure years filled in, every published rate rises by 1% to 17%; we had said that some fell. Without the add-back, the urban share passes Holm
  and housing no longer does.
- **Not redone:** the score on the 4 departments set aside, which are not a clean holdout.
- **My mistake:** the audit card had flagged that the variances were not read (C3), and I left the flag instead of reading them. Lesson: "converged" is not evidence; read every variance, and confirm one near 0 by
  a second search.

### Everything else of 2026-12-26 (branch feat/gtm-m9-part4-departments; replaces pull requests 42 and 43)

- **Every other published fit checked** (`docs/checks/fit-audit/`): 349 sound, 32 stopped before their best answer and are corrected on their pages, 178 not checked, each with its reason. The two municipality types were not
  the best two-type split; a program I wrote apart gives the same better answer (`two_types_own_em.py`).
- **Code review:** two Claude agents read every file of `src`, `scripts`, `site` and `docs/checks`. No published number changed. Functions at grade C went from 23 to 14.
- **A new gate,** `scripts/fit_gate.py`: every published fit needs a second method, or a reason.
- **My mistakes:** I ran a full gate once on an old commit, and a wording fix of mine failed the interval check after I had skipped it. Lesson: run the text gates before every full one.

### What the code audit left open (branch feat/gtm-m9-loose-ends, 2026-12-26)

- **Who:** Claude Code wrote the tests and the code; no coder brief, because the local model was not to run.
- **Tests on the old code (28b8094):** the audit's own tests of `vision_error` and H3 failed there only because the functions did not exist yet. Two new ones run `main`:
  the old `m2_score.py` writes its report without Vision's readings, and the old `m1_score.py` says that H3 "holds" on pairs with no cell in common. The hand check from
  before 3134c20 ends with exit 0 on a planted difference.
- **Proof that the split changed nothing:** one script ran on the old and the new code and gave the same file: 400 saved answers of the development runs scored, 850 query
  runs (425 saved queries, two row limits), 16,323 evidence numbers, 125,457 number matches, the scan scorer's reports, 10,000 planted pairs and 200 error draws. The draws also
  equal the saved ones when made from the cell index of before the 2002 corrections. DuckDB ran on one thread: a query without ORDER BY gives its rows in any order.
- **Methods added as options:** Gaussian mixture (scikit-learn, diagonal) from 300 starts, half k-means and half random rows, keeping only fits with every variance at 0.001 or
  more; EM for latent classes stopped when 200 steps together gain under 0.001. On the 11 published inputs the first reaches the audit's better two-type answer (-3,484.0
  against -3,495.3). The defaults give the published BIC back, and the old and new code agree bit for bit.
- **Not done:** no published fit was run again with the options, and the command lines of the type runs do not offer them.
- **After an independent review (same day):** on the 11 inputs no fit with 8 or 9 types keeps every variance at 0.001 or more, and that error lost the whole BIC path. Now such
  a number of types is missing with its reason, and neither it nor the one before it, whose gain is then unknown, can be chosen. A bootstrap resample without a sound
  fit counts as no agreement. A stop rule of 0 steps is refused; so is a NaN published value in the error draws, because an empty cell is null and a NaN is damage.
  Seven faults that the reviewer planted unseen now each fail a test. The published path and choice, the saved answers and the 200 draws still come out the same.

### The gap between men and women against outside sources (branches feat/gtm-m9-external-validation and feat/gtm-m9-sex-gap, 2026-12-26)

- **Who:** a Claude agent collected the sources and wrote the check; an independent demographer's review (another agent) reproduced it and asked for fixes; the first agent checked each point and made them.
- **Methods:** ratio of odds as a recording ratio (census odds of a woman over the source's); error propagation on the log scale, with margins scaled from ACS table B05008; scenario analysis with the coverage error of Van Hook et al. (2021)
  for Mexicans, 10% of men and 1% of women, and three times that for newcomers; Spearman's rank correlation with a percentile bootstrap over departments (10,000 resamples) and the Bonett-Wright interval.
- **Rule:** committed before any outside figure was read (1de9455). One amendment came after the figures by sex and before any rank correlation. The range 0.3 to 0.7 came after the review, so it is descriptive.
- **Points confirmed:** 0.62 is the US odds times 0.88, so it is not a correction; 2018 is the highest of four survey years; the census share stops at 2017; returns do cancel for "still abroad" and not for "left".
- **Small differences from the review:** non-citizens pooled are 38.8% women here (38.7% there); the newcomer scenario gives 0.48 and 0.35 for 2018 (0.49 and 0.36 there), because the rate for 5 to 9 years is our assumption.
- **My mistakes:** I first wrote "corrected odds ratio" for a number that is only the other source's mix; and I committed once with a failing test, because the command read the exit code of `tail`. Lesson: never decide a commit on a piped test.
- **Not done:** the paper, which another agent edits; apprehensions by department, which need a download by Hugo.

### Do households that left whole explain the gap between men and women (branch feat/gtm-m9-whole-households, 2026-12-26)

- **Who:** a Claude agent wrote the rule, the check and the text changes; an independent demographer's review (another agent) reproduced it and asked for fixes, made the same day. No local model ran.
- **Methods:** demographic accounting by sex (people in the ACS of 2018 less people the census lists); Monte Carlo simulation of sampling error and of stated ranges (10,000 draws, seed 20261226), with margins scaled from ACS table B05008;
  scenario analysis with the coverage error of Van Hook et al. (2021) for Mexicans; Spearman's rank correlation with a percentile bootstrap over departments and the Bonett-Wright interval.
- **Rule:** committed before any new figure was looked up (7fb98f7f). Amendment 1 came after some survey counts were read; amendment 2 after the sources were read and rough sums made by hand.
- **Result:** "cannot tell", probably not alone. 31% to 59% of emigrants would have to have left whole.
- **My mistakes, found by the review:** I gave 80 people as the Mexican sample, which is only those aged 15 or more (153 in all); I set a figure for all ages against our ages 10-59; and I wrote that leaving together "fails" on dates,
  although the arrests of 2008-2011 are poorly classified. Lesson: before using a published share, copy its base, ages and period beside it.
- **Another mistake:** I waited for a test run by the process number of another agent's run. Lesson: check a process's folder before relying on it.
- **Not done:** the paper, which another agent edits.

### How far Part 4's intervals can be trusted (branch feat/gtm-m9-part4-coverage, 2026-12-26 and 27)

- **Who:** a Claude agent wrote the rule, the simulation and the text changes; an independent statistician's review (another agent) reproduced the coverage with its own generator and fit, and asked for fixes. No local model ran.
- **Methods:** parametric simulation from the corrected fit on the real cells (12 arms, 2,000 datasets each); binomial logit with department and municipality random intercepts, fitted by penalised quasi-likelihood with REML (PQL-REML, as mgcv's `bam`)
  and checked against the exact Laplace REML; delete-one-department jackknife; one random slope at a time; t with 17 degrees of freedom; Holm over 12 conditions; Wilson intervals for the Monte Carlo error.
- **Rule:** committed before any coverage was read (a450c84). Two addenda added an arm each, before that arm ran. All of it is descriptive: Part 4's results were known.
- **Result:** the interval with a slope that may differ holds at least 93% for all 13 terms in seven deciding arms, and for 12 of 13 in the eighth, where slopes are tied to the level (distance to the Mexican border: 91.2%).
- **My mistakes, found by the review:** I proposed to replace 0.23 by 0.25, which is another quantity; I wrote "too narrow" with no condition; and I called "nothing is real" what is "every average association is zero".
  Lesson: before calling an interval wrong, name the quantity it aims at.
- **Not explained:** the review got 92.2% for earlier emigration with tied slopes, and our run 97.2%.
- **Not done:** the paper; intervals of the traits other than sex; the intervals of the published rates.

### How firm finding 1 is (branch feat/gtm-m9-finding3, 2026-12-26 and 27)

- **Who:** a Claude agent wrote the rule, the code and the text changes; an independent statistician's review (another agent) reproduced the main deletion, two others, the chance rate and the rank correlation with its own code, and asked
  for fixes. No local model ran.
- **Methods:** leave-one-department-out cross-validation without each department in turn (153 pair refits a model); percentile cluster bootstrap (2,000); delete-one-department jackknife, t with 17 (16) degrees of freedom; Holm; hierarchical
  linear mixed model on the empirical logit by restricted maximum likelihood (REML; Nelder-Mead, checked with Henderson's equations and L-BFGS-B); mean of logits; super learner (least absolute error, linear programming); SIMEX; Spearman's rank
  correlation with a sign-flip test; the suppression rule checked by a separate script.
- **Rule:** `docs/checks/finding3/RULE.md` (d5c4e3be), committed before any result. All of it is exploratory: the published results were known.
- **Result:** no published or new model passes on all 18 departments; without one department, boosting does (0.73, 0.1 to 1.2).
- **My mistakes, found by the review:** Holm was computed from p-values already rounded for print, and a chance rate was quoted without the true gain it assumes. Lesson: adjust before rounding, and name the assumption beside every simulated rate.
- **Not done:** 16 of 18 deletions for model (c); a best-fit check of the Gaussian process refits; a chance rate with refits; the site and the paper.

### The first screen, proposals B, C and D (branch feat/gtm-m10-first-screen, 2026-12-28)

- **Who:** a Claude agent wrote the code and the tests; no local model ran and no brief was written. Waits for Hugo's yes.
- **How:** one commit per letter. Each of the six partial combinations was built from the base with `git cherry-pick` and passed typecheck, lint, unit
  tests, build and browser tests, as did all three together. Checks and results: `site/audit/ui-audit.md`.
- **Different from the pictures:** B adds "with the exceptions disclosed", because the picture's line claimed more than Limits and method does, and uses the
  base byline style (small, muted). On wide screens the lines sit side by side.
- **My mistakes:** the first version pushed the board down and made the page jump at 375 px; the audit found both. The font fix then broke a browser test I had
  not rerun before committing; the commit was redone. Lesson: run the whole browser suite before each commit, not only the new file.
- **Found by an independent review, not by me:** at 390x664, a phone with its browser bars, no row of the board showed; I had measured only 390x844. The
  byline said when results were read, which commits cannot show. Two wrong wordings in D passed every test. Each is fixed, and has a test that failed first.
  Lesson: measure the first screen with the browser's bars, and pin the full text of a rewording.
- **With `feat/gtm-m10-site-access`:** the two merge without conflicts, but 7 browser tests then fail. Four count 39 targets and there are 40 with the audit's
  link; three ask for 4 and 9 rows, and the 44 px section links leave 3 and 8.

### The site's older access problems (branch feat/gtm-m10-site-access, 2026-12-28)

- **Who:** a Claude agent wrote the code and the tests; no local model ran and no brief was written. Waits for Hugo's yes.
- **How:** one commit per problem, each with a test that failed on the page before it; the whole unit and browser suite before each commit. A fifth
  commit rounds the skip link up to 44 px and repairs an audit rule. Results: `site/audit/ui-audit.md`.
- **Changes a decision:** on 2026-12-20 the judge chose no current-section mark, because the links scroll away and a fixed row could cover the focus.
  The row now stays where there is room, and a browser test walks the focus back up the page to check that nothing is covered.
- **Mistakes:** the audit's new section-id rule passed the old page, because the page's joined text has no word boundary before the id; and the first
  audit rerun measured a blank page. Lesson: run each rule on the old page first, and check that a measured page has content.
- **Joined with the first-screen branch, the same day:** the 7 failing tests pass. The count of targets is 40, for the new link to the rules audit. The 4 and 9
  rows on phones came back from the gaps around the links and the caption's line height; no row test was changed.
- **Moved to `feat/gtm-m10-site-next`, the same day:** cherry-picked onto `feat/gtm-m10-next`. Its figures and sentences won in the one conflict on the page, the
  gap map's note, which keeps the link to the gap table. The site's workflow on GitHub now also runs when the rules audit or the gap table changes, because
  the site's tests read both; an existing test caught the first, and now checks the second.

### The site's text after the corrections of the pages (branch feat/gtm-m10-site-text, 2026-12-28)

- **Who:** a Claude agent compared the site's texts with the results pages and wrote the tests and the new sentences. No local model ran, and no figure is new.
- **Method:** reading, then string tests. Each figure is recomputed from the table of the check it comes from (`tests/test_site_words.py`); six of the first seven tests failed on the old text.
- **My mistakes, found by the browser tests:** two map steps became too long for a 375 by 667 screen and covered their own heading. Both were shortened. Lesson: in a map step, a new limit has to replace words.
- **Not done:** the first screen, which waits for Hugo; a cold reader; a screen reader.

### The gap between men and women, reworded (branch feat/gtm-m10-women-wording, 2026-12-28)

- **Who:** a cold reader (a Claude agent) raised four points; another Claude agent judged each against the rules and tables, and made the changes. No local model ran, and no figure of the study is new.
- **Method:** reading against `sex.csv`, `sensitivity.csv` and `account.csv`, then string tests that recompute each figure in the sentence. The World Bank's shares were read in its report, in the figure and in the text.
- **Points that hold:** all four. The third is the plainest: the pages said "probably not all" where the rule's verdict is "cannot tell".
- **My mistake, found by a test:** one census share in the new column was rounded from a value already rounded. Lesson: round once, from the source.
- **Not done:** the paper, which another agent edits; a census share at ages that match the survey's 26 to 59.

### The site audited (branch feat/gtm-m10-site-audit, 2026-12-28)

- **Who:** a Claude agent ran the audit, wrote the recompute and made the wording changes. No local model ran.
- **Methods:** the studio's `ui-audit` scripts; Playwright over every state; an independent recompute with DuckDB (SQL) of the figures from the report files; axe-core; Lighthouse, median of 3 runs.
- **Result:** no shown number was wrong. One sentence counted departments for the municipal types and was changed; its test failed on the old text. The fade of the board's rows was removed (contrast).
- **Taken back:** a first version also removed the two sentences on what one department carries. The README says both openly, so the site has them again. Lesson: before removing a limit, compare with the README.
- **Lesson:** a rule about wording also applies to the data files that the site serves, so the test reads both.
- **Not done:** a screen reader, five people who have not seen the site, what the cold read (another agent) found, and the first screen, which waits for Hugo.

### Plainer words on the site (branch feat/gtm-m10-site-plain, 2026-12-29)

- **Who:** a Claude agent changed the words and the tests; another, with no knowledge of the study, did the second cold read. No local model ran.
- **Method:** a list of the study's own words, searched in every string the site shows (`tests/test_site_words.py`); unit and browser tests; the full sweep against the recomputed figures.
- **My mistake, found by a browser test:** the map step was twice too long for a 375 by 667 screen and covered its heading. It has no spare line there: new words have to replace old ones.
- **Not done:** what Hugo decided is not on the site, because neither the README nor the document on the coder says it; the paragraph on women and men; a screen reader. A third agent read seven screens; the sentences changed after that were not read again.

### The site's opening sentence (proposed, 2026-12-26 and 28)

- **Changed:** `site/src/App.tsx`, its test and the storyline in `docs/ui-plan.md`. Waits for Hugo's yes
  (`docs/plans/ready/opening-sentence.md`). Claude Code wrote it; no coder brief.
- **Not changed, on purpose:** briefs B-095 and B-130, and the three mockups rejected on 2026-12-19, which keep the old
  claim as records. `site/design/directions.md` now says so.
- **Read again on 2026-12-28** against the README and `docs/results-prediction.md`: the sentence holds, and the plan now names the three results it leaves out.

### Six cells of C2 corrected (proposed, 2026-12-26 and 28)

- **Waits for Hugo's yes** (`docs/plans/ready/nine-cells.md`). Claude Code wrote the amendment, the code and the tests; no coder brief.
- **Method:** the same as D-41 (`scripts/apply_row_corrections.py`, now with a second list), with agreement of two kinds of reader in
  place of the row total. The index and the dataset were first rebuilt from the old values, byte for byte; then only 6 cells of each differ.
- **Asked for nine, done six:** the three of Suchitepéquez have no reading from the network, because it trained on their page.
- **Checked:** the M1 scorer, the two-error rate and the reader's R1 and R4 on the new key. No verdict changes.

### Links to a section, and the note on women and men (2026-12-29)

- **Who:** a Claude agent wrote the code, the words and the tests. No local model ran.
- **Method:** the browser's layout-shift entries and the section's position in every frame, at 8 widths, with one data file held back; string tests that tie the note's figures to the tables.
- **Tests first:** the nine browser tests of the opening and the tests of the note failed on the old code.
- **One older browser test changed:** it held the page's offset under 400 px after the reader scrolled. The page now opens on the section, so the test holds what the reader sees still, to 1 px.
- **Tried and dropped:** correcting the position only after the layout (it painted one wrong frame), and leaving the later sections in sight (the browser counted them as moved).
- **Not done:** Safari, Firefox, a screen reader; no new reader has read the note.

### The site made ready to go online (branch feat/gtm-m10-site-launch, 2026-12-29)

- **Who:** a Claude agent wrote the workflow, the code and the tests. No local model ran.
- **Method:** each rule of the upload job is read from the workflow file, and fourteen planted errors (a push to `main`, any commit, another branch, no approval, no checks, the other project, the shared token and so on) each fail exactly one rule. The upload's condition is worked out for six cases (push, pull request and start by hand, on `main` and on another branch): only a start by hand on `main` passes. The other workflows are read too, and nine planted second ways online are each seen. Browser runs at 375 and 1280 px, light and dark, with reduced motion, with WebGL off and on a slow network.
- **Found by those runs:** Back and reload lost the reader's place. The browser restores it before the data has made the page long enough.
- **Readers' points not taken:** the opening sentence and the first line, which wait for Hugo; folding the long findings and naming the two types, since a name would make an unstable split look real; a Spanish summary. The sentence "These are municipal patterns" stays in every section, as the project's rule asks, with a sentence before it where the figures are about people.
- **Tried and dropped:** "both probably too low" in the first line. It cost a row of the board on phones, below the limit set for the first screen.
- **Changed after a review:** the first version uploaded on every merge into `main` and relied on a box in GitHub's settings ("Required reviewers") to wait for Hugo. A forgotten box would have published by itself. Now a person must start the upload; the box is a second lock. A second review found that the start by hand took whatever `main` was at that moment; now the person names the commit, and the job's own command is run in a test with a right, a wrong, a short and an empty name.
- **My mistakes:** two commits went in before the style check had passed, and a later commit corrects them. Lesson: run the check as the condition of the commit, not beside it.
- **Not done:** an upload was never tried, so the job is tested as text only.

### The first screen's words, chosen by Hugo (2026-12-30)

- **Changed:** `site/src/App.tsx`, `site/src/board/LeadNumbers.tsx`, their tests and the storyline in `docs/ui-plan.md`. Hugo saw both texts and chose the new one. A Claude agent made the change; no local model ran.
- **Limits of the first screen, moved because of it:** rows of the board that show whole went from 4, 4 and 9 to 3, 3 and 8 (375x667, 390x664, 390x844); at 1280x720 the panel starts at 365 px, and the limit went from 360 to 366. The old limits failed on the new text first.
- **Method:** browser tests on the built site; screenshots at 375, 390 and 1280 px, looked at. Those for a dark system are the same picture, since the site is light only.
- **Not done:** no new reader has read the words; Safari, Firefox, a screen reader.

### Pillow 13.0.0, prepared (2026-12-26 and 28)

- **Plan:** `docs/plans/ready/pillow-13.md`. Claude Code wrote the script and its tests; no coder brief.
- **Hashes that change:** `data/cells/crops.sha256` (148,786) and `crop_sha256` in `data/eval/read_list.jsonl` (6,891, of which 112 are page-89
  crops that PR E's comparison of 148,786 did not include).
- **Hashes that stay,** because they record what a past run saw: the readers' and the desk's run records, the reader cards and the blind sheets.
- **Rehearsed on the real crops with Pillow 12.3.0:** cut again, they give both lists back byte for byte. Re-saved at another compression, all 148,898
  files change bytes and keep their pixels, and the lists are rewritten; run the other way, the originals come back.
- **Found on the way:** Streamlit 1.58.0, in the shared Anaconda, asks for Pillow below 13. So the install goes into `.venv` only.

### Pillow 13.0.0 pinned (2026-12-30)

- A Claude agent did it; no local model ran. Only the pin changes, not `.venv` and not the recorded hashes.
- **How it was tested without an install:** the package from the test of 26 December was still in uv's cache. It was read from there through
  `PYTHONPATH`, and its 137 files match the hashes in its own record. That is the Mac build; GitHub's Linux build has not run.
- **Crops:** `src.crops` and `scripts/m1_read_list.py` cut all 148,898 images again with 13.0.0; `scripts/rehash_crops.py` found the same mode, size
  and pixels in every one. All 148,898 files have a new hash.
- **Network input:** SHA-256 of the arrays under both versions. `prepare` (bilinear resize) on 74,505 images, `augment` (Gaussian blur, minimum filter, rotation,
  JPEG) on 14,901 and the blind-sheet tile (bicubic resize, text) on 3,726: no difference.
- **Tests with 13.0.0:** the study's whole suite, 2,476 passed and 11 skipped; the crop tests that the suite skips ran on the new crops, 18 passed.
- **Decided here:** the hash lists stay. They record the files the readers saw, two rules quote the first list's hash, and the bytes depend on the compression library
  as well. `scripts/pillow13.sh` can still rewrite them.
- **Not done:** the readers and the network were not run again; `pip-audit` was not run again, so `reports/code_audit.md` still lists 12.3.0.

### False findings by spread, and the later version joined (branch feat/gtm-m10-next-4, 2026-12-30)

- **Joined:** the website fixes, Pillow 13.0.0 and the GitHub actions, and `docs/checks/holm-spread/`. Claude agents wrote all of it; no local model ran.
- **Method of the check:** simulation from a binomial multilevel model fitted by Laplace-approximate REML, Holm over 12 tests, a parametric bootstrap for the real spread, and mgcv as second program. Rule before the runs; the amendment before its own run, but after the main results.
- **Joined by hand:** the changelog and this log; the site's upload job, which the maintenance branch had not seen, got the same two verified action versions. Its two questions about `main` stay.
- **Read critically, still open in the check's page:** the recommended intervals "do not have that problem", yet in the hard setting they reach 5.5% to 7.4%, over the 5% promised. The second view of the real spread is given for the plain setting only; in the hard one no spread at all is also compatible (`slope_sds.csv`).
- **Settled the same day:** the page now says that the recommended intervals keep the 5% in the plain setting and pass it slightly in the hard one. The second point was already there: "not excluded once neighbours may be alike", 0 to 0.327.
- **Not done:** Pillow 13.0.0 is not installed here, so this version's tests ran with 12.3.0. The new actions have not run on GitHub.

### After an outsider's read of the public clone (2026-12-30)

- **Who:** one Claude agent read and ran a fresh clone of `main`; another changed the texts and tests. No local model ran.
- **Method:** for each cited commit that is not on GitHub, the rule's text there was compared with `git diff` against its public copy, and the copy was checked to be in `origin/main`. All 24 public copies have the same text.
- **Counted again:** 11 checks have only a condensed history, and so have two later additions to the fit audit's rule. In this log, 1de9455, d5c4e3be, a450c84 and 7fb98f7f are on the author's computer; the pages of those checks give the date of the public copies.
- **Second part, same day:** `types_checks.R` ran with 1, 2, 3 and 4 processes, on the data before and after the corrections of 29 December. Only the number of processes changes the numbers. `types.R` was checked with its 5
  streams run one after another in one process; the same trick was first tested on `types_checks.R` with 2.
- **Not changed:** the `RULE.md` files, which are append-only and still call their commits local. The 30 later files that the fit audit never read stay unaudited.

### After three cold readings and a review of the new checks (2026-12-30)

- **Who:** Claude agents read; another changed the texts and their tests. No local model ran. The three readers were one model in three roles, not people.
- **Method:** persona read-through of README and site text; the new checks' saved datasets counted again by separate scripts (Holm step-down, learned tails, best gain per set), and two of the three scripts run once more before the texts changed.
- **Not changed:** the order of the findings and the words Hugo chose for the first screen. The board's last column head now gives its reference share.

### How large a gain the design could have found (branch feat/gtm-m10-w30-design, 2026-12-30)

- **Who:** one Claude agent wrote the rule, the simulation and the texts. No local model ran.
- **Method:** Monte Carlo simulation with common random numbers; binomial GLM, Gaussian multilevel model by REML on a grid, gradient boosting and ARD Gaussian processes in own code; leave-one-department-out and random 18-fold cross-validation; percentile cluster bootstrap; Wilson intervals.
- **Rule and results:** the rule was fixed by SHA-256 on this computer, not committed before the results. The commit that brings it here holds both, so it proves no order.
- **Moved here:** the code was cleaned after the runs. Two random datasets from each of the 125 cells were made again with it: the same numbers.
- **A slow test, found before the commit:** inverting whole matrices with many threads held the test for minutes. It now inverts one department at a time.
- **A guard's list grew by two files:** `docs/checks/unpublished_fits.json` and its test now exempt `power_models.py` and `same_code.py` from the fit table, by name. They fit simulated data only, as `part4-variance/validate.R`, exempt since 2026-12-26.
- **Not done:** (c) has no spatial term in the simulation; larger designs were run with (c) only; some varied cells have 50 or 100 datasets, not 150. The single datasets, 26 MB, are not in the repository.

### The design check corrected after a review (branch feat/gtm-m10-w30-design, 2026-12-30)

- **What went wrong:** the rule promised to compare the spread of the simulated gains with the study's. The first page left it out, and it fails: (c)'s interval was 0.62 points wide at no gain and 1.00 at 0.5, against 1.37. Another agent's review found it; no check did.
- **Why the method let it through:** nothing compared the page with the list of tests in the rule. A test now asks for the comparison on the page (`test_the_page_makes_the_comparison_that_the_rule_promised`).
- **Who and how:** a Claude agent; no local model ran. Amendment 4 and the code were committed (f929c53f) before the runs: 43,150 new datasets, about 70 minutes with 8 processes.
- **Method:** weights that differ between departments and groups of alike neighbours in the simulated worlds; then every model's deviations scaled to the study's interval width, over the central half and 80% of the widths that one study can show.
- **Not done:** the columns with noise removed, the screen of assumptions and the folds set to equal false finds were not run again. (c) still has no spatial term, and even the closer worlds let (c)'s movement carry over more than the study does (0.80 against 0.47).

### The design check after a cold audit (branch feat/gtm-m10-w30-design, 2026-12-30)

- **Who:** one Claude agent audited the page cold; another checked its figures with its own code and changed the page. No local model ran.
- **What it found:** the matching factor is computed anew at each true gain, which removes the growth of the noise, and the page did not say so. The audit's light recount was repeated in `matched.py`: every figure the same (`factor_source.csv`, computed after).
- **Also corrected:** ranges now come first and are named for what they cover; the random-fold finding is mostly one model; the explanation of 0.95 against 0.70 was wrong; the reason for the unsteady (c) is open.
- **Wording kept weaker than the audit proposed:** at 1 point "under half", since the zero-gain factor gives 45% to 76%; at 1.5 points "probably", since it gives 70% to 99%.
- **Not done:** the strong world was not run for power at no gain; why e-linear needs 0.95 and not 0.70 is not settled.

### The design check repeated by a second program (branch feat/gtm-m10-w30-design, 2026-12-30)

- **Who:** another Claude agent wrote it from the documents and the rule, without this check's code. No local model ran.
- **Result:** both agree on a straight line at the same spread. On combinations they differ (31% and 35% against 19% to 21%); the likely cause, the weights of the indexes, is inferred. The public words now cover both programs.
- **Method:** Monte Carlo simulation; binomial GLM by iteratively reweighted least squares; binomial multilevel model with Laplace-approximate REML; gradient boosting; ARD Gaussian processes; leave-one-department-out and random 18-fold cross-validation; percentile cluster bootstrap; Wilson and Newcombe intervals.
- **Not done:** it did not test the width factor, the closer worlds, more departments, gains of 0.25 and 2, or the step signal.
- **A guard's list grew by one file:** `docs/checks/unpublished_fits.json` and its test exempt `replica/check2.py` from the fit table, by name. It fits simulated data only.

### A stricter suppression audit (2026-12-30)

- **Who:** a Claude agent reviewed the code, then wrote the change and its tests. No local model ran.
- **Method:** linear programmes (`scipy.optimize.linprog`, HiGHS) over every combination of reasons for hiding; the ranges are joined over the combinations that fit the shown cells.
- **Tests:** 18 tests fail on the old code and pass on the new. All use invented tables.
- **Second path:** on 80 invented sets of places, a list of every set of counts that the publishing rule would show the same way agrees with the audit in 78. In the other 2 the audit is stricter: its older test asks for a range at least 10 wide, and 0 to 9 is 9 wide.
- **Root cause:** the audit took a hidden cell as any number from 0 up, and its families were listed table by table. Guard: the planted tables are now tests.
- **Not done:** the audit does not try every way of combining tables, only those listed together in a family.
