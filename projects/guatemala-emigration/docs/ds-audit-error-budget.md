# DS audit card: the error budget's draws and the draw-0 refit (2026-12-19, code 7e9f374, rule 5d6375d)

Plan: `docs/plans/EVALS.md` section 5. Rules: `docs/prereg-error-budget.md`, no amendments. Logs:
`reports/budget/refits/r_stderr.log` (219 R calls), `reports/budget/refits/python_stderr.log`,
`reports/budget/refits/timing.json` (draw 0: 1,535.1 s).
Rule commit and content SHA-256: 5d6375d8b297, af3bb18211c713245a76c67359bf5b0bd41a6837c5eb8d8e5a5cec28ef846044

Verdicts: **pass** (holds, evidence given), **flag** (holds with a disclosure, written in the results doc),
**fail** (blocks the claim). A row without evidence is a fail. A row that does not apply says "n/a" and why.

| Check | Verdict | Evidence (number, file, log line) | Disclosure or fix |
|---|---|---|---|
| A1 same inputs, same outputs | pass | Two builds of the 200 draws from seed 20261219 give byte-identical manifests (`data/budget/draws/manifest.json` against a rebuild in the judge's scratch folder, `cmp` exit 0); the draw-0 refit equals the published `reports/part2_models.csv` and `reports/prediccion/comparacion.csv` to 6 decimals (`check_refit0`, `scripts/m4_score.py` exit 0), and its `predicciones.csv`, `puntajes.csv` and `ajustes.json` are byte-identical to the committed files in `reports/prediccion/` (`cmp`) | |
| A2 headline numbers recomputed another way (`interval_check.py`) | pass | `audit/m4/interval_check.out` PASS, 5 intervals against `reports/budget/claims.csv` (role mode); by hand on 2026-12-19, every claim row of `reports/part2_models.csv` excludes 0 with `signo_estable` 1.0 and the best `mejora_vs_b` in `reports/prediccion/comparacion.csv` is 0.315554, under 0.5; the cold auditor recounted the draws by full column sums (40 moving, 0 off) | |
| A3 data as planned (hashes); locked block loaded once (`access_log_check.py`) | n/a | No locked block (rule, Locked data: none); the scorer checks every draw file against its manifest SHA-256 | the rule names no locked file |
| B1 rows through each step | pass | 75,468 cells in the index; 961 with another recorded value plus 74 empty (`scripts/m4_inventory.py`); 200 draw files; draw 0 refit on the 266 development rows of `data/derived/dataset_dev.csv`, which the cold review rebuilt from the index with 0 differences and the judge rebuilt byte-identical through `src.dataset` | |
| B2 fitted inside the folds | n/a | No new fit design: draw 0 reruns the published Part 1 folds and Part 2 fits unchanged (`src/budget_run.py` calls `src.part2.main` and `src.compare.main`) | |
| B3 no input measured after, or changed by, the event | pass | Draw 0 reads `data/derived/dataset_dev.csv` unchanged (the judge rebuilt it byte-identical through `src.dataset` on 2026-12-19); its inputs passed B3 in `docs/ds-audit-parts1-3.md`; no draw changed an input (`reports/budget/refits/timing.json`, `"refit_draws": []`) | |
| B4 weights and units | pass | Reader weights as in the rule's table (`src/budget_draws.py` RATES equal `scripts/m4_inventory.py` reader_rates); estimates in log-odds per SD and points of MAE, as published | |
| B5 target as pre-registered | pass | Claims graded exactly as the rule says: interval excludes 0 and `signo_estable` at least 0.8 with the published sign; Part 1 gain at least 0.5 with `ic_inf` above 0 (`grade` in `scripts/m4_score.py`, tested with planted thresholds) | |
| C1 every warning explained (`fit_warnings.py`) | flag | `audit/m4/fit_warnings.out` PASS: 10 distinct, 59 in all, 0 undisclosed, against `reports/budget/disclosed_warnings.json`. New: 4 of the 200 Part 2 subset refits log NaNs in mgcv's deviance residuals (`reports/budget/subset_check.json`) | "4 of Part 2's 200 department-subset refits (subsets 23, 191, 193 and 197, counted from 0) log NaNs in mgcv's deviance residuals" |
| C2 convergence | pass | No non-convergence message from R in 219 calls (`reports/budget/refits/r_stderr.log`); the GP messages are bound messages (C3) | |
| C3 parameters at bounds | flag | GP (e) length scales at the 1,000 upper bound and one at the 0.01 lower bound, noise at 1e-6 (`reports/budget/refits/python_stderr.log`), the published fits' known limits, already disclosed in `docs/results-prediction.md` | "Model (e) put its noise level at the 1e-6 lower bound: near-interpolation, which makes its intervals too narrow" |
| C4 fit against the data | n/a | No new model; the published fits' residual and spatial checks stand (`docs/results-part2.md`) | |
| C5 identifiability and stability | pass | `reports/budget/subset_check.json` (`scripts/m4_subset_check.py`): all 200 Part 2 subset refits return 102 rows with every estimate, standard error and variance term finite | |
| C6 influence of each group | pass | The 200 department-subset refits (3 departments left out each) were rerun one per process: none fails or returns a non-finite number (`reports/budget/subset_check.json`); their sign-agreement shares are reproduced by the draw-0 refit (`reports/budget/refits/0/part2_models.csv`, `check_refit0`) | |
| D1 split as designed; no unit or near-duplicate in both; tuning nested; shift measured | pass | The draw-0 refit reruns the published 18 development folds: `reports/budget/refits/0/puntajes.csv` and `predicciones.csv` are byte-identical to `reports/prediccion/` (`cmp`, 2026-12-19) | |
| D2 baselines ran and are shown | pass | Baseline (b) in the reproduced `reports/budget/refits/0/comparacion.csv`; the Part 1 claim is graded against it | |
| D3 all pre-registered metrics; interval coverage measured | pass | B0, B1, kept columns, claims held, 2.5% and 97.5% estimates, downgrade flags all in `results/budget/run_result.json` and `reports/budget/claims.csv` | |
| D4 errors by group; worst named | n/a | No prediction error is produced by the budget; columns off: 0 in every draw | |
| D5 paired comparison at the independent level | n/a | No comparison of methods | |
| D6 nonsense numbers explained | pass | Zero-width ranges over draws are explained (no draw changed an input; `docs/results-error-budget.md`, The claims) | |
| D7 judge or hand-label scores | n/a | No judge or hand labels | |
| E1 promised sensitivity runs | pass | grep of the rule for "sensitivity", "robust", "also": the only optional run (perturbing table 16 and shares without the sum constraint) is not in the rule; it is listed for Hugo as a possible addition, not a promise | |
| E2 seeds | n/a | One pre-registered seed; the rule fixes it (20261219) and its B0 band covers the seed's spread | |
| E3 disagreements investigated | pass | The draw-0 log could not name the warning subsets (thread order); `scripts/m4_subset_check.py` named them (`reports/budget/subset_check.json`); a reading by R call order would give 23, 191, 194 and 195 (round 1 of the cold audit, below); `docs/results-error-budget.md` says why the log cannot name them | |
| F1 plausible against outside numbers | pass | `results/budget/run_result.json`: `"moving_draws": 40` against 39.089 expected (`scripts/m4_inventory.py`, `moving`); 0 input changes against the inventory's 28 movable columns, none an input | |
| F2 not too good | pass | 200 of 200 was predicted in `docs/prereg-error-budget.md` before any draw, and `docs/results-error-budget.md` (Verdict) calls it structural and says it trusts the printed totals (82 cells with a recorded alternative in input columns ruled out only by them) | |
| F3 effect sizes in units | pass | `docs/results-error-budget.md` (The claims): published estimates in log-odds per SD and MAE points with their ranges over draws, from `reports/budget/claims.csv` | |
| F4 words match the evidence (`claim_check.py`) | pass | `audit/m4/claim_check.out` PASS, 0 fails (on `docs/results-error-budget.md`, `docs/results-part2.md`, `docs/results-prediction.md` and `CHANGELOG.md`) | |
| F4a many estimates: multiple-comparison adjustment | n/a | Five claims each graded by a fixed count rule (180 of 200), no test statistic | |
| F5 what it does not show | pass | `docs/results-error-budget.md`, What this budget does not cover: table 16, department totals, single misreads, misreads not on record | |
| G cold audit | pass | Two rounds by fresh subagents, 2026-12-19, in this card's section Cold audit: round 1 FAIL (3 majors, 5 minors, all fixed), round 2 PASS (4 minors, all fixed); round 2 found `audit/m4/fit_warnings.out` and `audit/m4/interval_check.out` byte-identical to fresh runs | |

**Blocked claims:** none.
**Disclosures added to the results doc:** the structural reason for 200 of 200; what the budget does not cover; the
4 subset refits that warn.

## Cold audit

Round 1: 2026-12-19. Reviewer: a fresh general-purpose subagent (Claude), read-only, given the results doc, the
rule, this card, the result files and the scripts, asked to break sections C to F. It recounted the draws by its own
path (full column sums: 40 moving, 0 off, every changed value a candidate, 0 input cells changed in any department),
rebuilt the 200 draws (byte-identical manifest), recomputed the inventory with exact fractions (p 0.1954464, band 22
to 58) and found the draw-0 refit equal to the published files (largest difference 0.0). Result: FAIL on 3 majors and
5 minors; no number changed.

| # | Severity | Finding | Fixed |
|---|---|---|---|
| 1 | major | "the alternatives the readers recorded cannot move any number the study publishes" overclaims: 82 cells with a recorded alternative in 50 input columns (63 in development departments) are ruled out only by trusting the printed totals | Sentence rewritten; the 82 named under "Single misreads"; the judge recounted 82, 50 and 63 |
| 2 | major | the new R warning is disclosed only in the M4 doc, not beside Part 2's "Sign kept" nor on the old card | Note added under Part 2's stable table; dated note on `docs/ds-audit-parts1-3.md` C1 |
| 3 | major | card fails `card_check.py`; C5 and the subset ids rest on an unsaved scratch run; G marked pass before this section; no interval_check | `scripts/m4_subset_check.py` rerun into `reports/budget/subset_check.json`; saved outputs in `audit/m4/`; intervals in check form; card_check and interval_check lines in `.gates` |
| 4 | minor | "such a pair": cancelling combinations can span more than two cells | "combination" |
| 5 | minor | item (d) narrowed to "misreads no reader wrote down" | The rule's left-out record sets named, with the cold review's 38 movable columns |
| 6 | minor | the earlier-emigration line in Part 2 is empty, since table 16 is not drawn | Said in `docs/results-part2.md` |
| 7 | minor | "the published Part 2 run logged this too" was inferred | "would have logged ... its stderr was not kept" |
| 8 | minor | CHANGELOG "every Part 1 and Part 2 claim" | "each of the five graded claims" |

Round 2: 2026-12-19. A second fresh subagent checked every round-1 fix: it recounted the 82 cells (50 columns, 63 in
development departments; they hold 90 alternative values), confirmed `reports/budget/subset_check.json` (200 fits,
102 rows each, all finite, subsets 23, 191, 193 and 197 warn), reran fit_warnings, interval_check and claim_check
(PASS) and found the saved outputs byte-identical to fresh runs. Result: PASS, 0 blockers, 0 majors, 4 minors.

| # | Severity | Finding | Fixed |
|---|---|---|---|
| 1 | minor | E3 said the call-order reading was explained in the results doc; it is not | E3 now cites round 1 here |
| 2 | minor | `audit/m4/claim_check.out` covered one file | Rerun on the four files |
| 3 | minor | "82 recorded alternatives": the 82 are cells (90 values) | "82 cells with a recorded alternative" |
| 4 | minor | BUILD-LOG "the same 4 warn": the draw-0 log gives only the count | "4 warn, the same count as the draw-0 log" |
