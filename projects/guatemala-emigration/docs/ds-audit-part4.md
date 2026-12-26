# DS audit card: Part 4, probability of leaving by traits (2026-12-14, run d54a85c)

Plan: `docs/design-part4.md`. Rules: `docs/prereg-part4.md` with Amendment 1 (§10). Logs: `sealed/part4/r_stderr_*.log`.
Rule commit and content SHA-256: fcce0bd536e3; 7de238220f2376a225815a0ac545a4725188accdf344bad664d68d662e9f921c
(`rule_check.py` also reports 17 template fields missing from this pre-registration, which predates the template's
current form; its committed text is not edited).

Verdicts: **pass**, **flag** (disclosed in `docs/results-part4.md`), **fail**, **n/a**. Scripts and outputs are in
`docs/checks/part4/`. Rows marked "computed after" were not pre-registered. The cold audit (G) changed eight rows;
each says so.

| Check | Verdict | Evidence (number, file, log line) | Disclosure or fix |
|---|---|---|---|
| A1 same inputs, same outputs | pass | `docs/checks/part4/audit_checks.txt`: "A1 refit vs final_p: identical True max abs diff 0.0" (a fresh fit of the final logistic model on 2,278,657 cells with the amended map) | — |
| A2 headline numbers recomputed another way (`interval_check.py`) | pass | `docs/checks/part4/audit_checks.txt`: DuckDB gives 78,047,224 person-years and 126,202 departures in 2008–2017; the map by hand equals `final_p.npy` ("max abs diff 0.0"); 117,883 expected. `docs/checks/part4/interval_check.out` ends "PASS 19 interval(s)" | — |
| A3 data as planned (hashes); locked block loaded once (`access_log_check.py`) | fail | `docs/checks/part4/access_log_check.out` ("ERROR file not found": no log exists); `src/part4_locked.py` line 39 refuses when `bloqueados.json` exists; the opening (commit d54a85c) follows the robustness commit c36e15d. No access log was kept, so `access_log_check.py` cannot run | Cannot be repaired: listed in `docs/checks/open_fails.json` (2026-12-25; was flag, but the checker needs the log). Doc says "no separate access log was kept" |
| B1 rows through each step | pass | `docs/checks/part4/audit_checks.txt`: development 86,968,189 person-years and 144,639 departures, locked 13,476,163 and 29,286; together the run (a) totals of prereg §0 (100,444,352; 173,925) | — |
| B2 fitted inside the folds | flag | `sealed/part4/bakeoff_out/comparacion.csv` scores come from held-out departments only; the amended map is fitted on held-out predictions and then applied to the same development cells | "check of fit, not of prediction" |
| B3 no input measured after, or changed by, the event | flag | `reports/probabilidades/coeficientes.csv`: size 5–6 odds ratio 7.34 with emigrants added back; `reports/robustez/extendido_logistica_cruce_9.csv`: 16.4% a year for "no adult 25+"; `reports/robustez/sin_reagregar_comparacion.csv` (T-710, 2026-12-19): without the add-back the size odds ratios reverse (5–6: 0.43 against 7.34) on an equal risk set | "the true association with size is not identified" |
| B4 weights and units | pass | `src/part4_glm.R`: binomial on cbind(ev, py − ev); rates per person-year in every `reports/probabilidades/cruce_*.csv` | — |
| B5 target as pre-registered | pass | `docs/checks/part4_hand_check.py` (prereg §6) matched three crossing-2 cells from the raw files; window 2008–2017 per prereg §5 | — |
| C1 every warning explained (`fit_warnings.py`) | flag | `docs/checks/part4/fit_warnings.out` ends "PASS 2 distinct warning(s), 464 in all; 0 undisclosed". A warning planted through `src.rlog.run_rscript` was reported as undisclosed ("FAIL 1 distinct warning(s)"). Those logs hold R only. The bake-off's Python messages were not kept: on 2026-12-25 all 180 network fits and boosting's 36 were rerun, equal to the stored predictions and published scores, 0 warnings, the planted one caught (`docs/checks/part4/mlp_warnings.csv`, `docs/checks/part4/recal_warnings.csv`) | "the bake-off's Python messages were not" |
| C2 convergence (optimiser; Bayesian: worst R-hat, ESS, divergences) | flag | `sealed/part4/final_a1/final/info.json` and `sealed/part4/final_a1/coef/info.json`: "convergio": true. The refits' flags were deleted with their temp files (cold audit: was pass) | "logged NaNs in sqrt(family$dev.resids) during fitting" |
| C3 parameters at bounds | flag | Found and corrected on 2026-12-26: the department SD had collapsed to 0.02, and is 0.60 (`docs/checks/part4-variance/`); the municipal rows are superseded. As first written: `docs/checks/part4/refit_spread.txt`: "all predictions finite and in (0, 1): True" for 200 refits. Random-effect variances not read (cold audit: was pass) | "The random-effect variances were not checked for collapse to zero" |
| C4 fit against the data (dispersion, residuals, space, posterior predictive, PSIS-LOO Pareto k) | flag | `docs/checks/part4/heldout_departments.txt`: observed over raw held-out prediction 0.26 (department 16) to 6.65 (department 7); held-out slopes 0.63–0.84 in `comparacion.csv` | "Department differences are large and mostly not explained by the listed traits" |
| C5 identifiability and stability | flag | Refit expected departures 2008–2017: median 122,267, 2.5th–97.5th percentile 104,807 to 223,258; 4 of 200 above twice the median (`docs/checks/part4/refit_spread.txt`) | "so the intervals leave out the map's own uncertainty" |
| C6 influence of each group | flag | `docs/checks/part4/audit_checks.txt`, C6 lines: expected 109,247 (without department 14) to 125,559 (without 16), all below 126,202 observed; the first version applied the maps to mapped predictions and was corrected | "with each department left out in turn gives" |
| D1 split as designed; no unit or near-duplicate in both; tuning nested; shift measured | pass | `sealed/part4/bakeoff/fold_*.parquet`: 18 folds, one department each; locked departments 2, 10, 12, 15 absent (`reports/part4_bloqueados/bloqueados.json`) | — |
| D2 baselines ran and are shown | pass | `docs/checks/part4/audit_checks.txt`: "overall rate 0.012447; sex x age rate 0.011768; logistic raw 0.011137" (computed after) | — |
| D3 all pre-registered metrics; interval coverage measured | pass | `reports/part4_comparacion/puntajes.csv` and `reports/part4_comparacion/fiabilidad.csv`: log loss, Brier, slope, intercept, deciles for all three models (Brier and deciles published 2026-12-25; until then the doc left them out and this row should not have said pass); coverage 67–90% by table recomputed from `reports/probabilidades/cruce_*.csv` | — |
| D4 errors by group; worst named | pass | `docs/checks/part4/heldout_departments.txt` names department 7 (6.65); `reports/part4_bloqueados/bloqueados_cruce_1.csv`: model over observed 0.68 to 3.52 by age | — |
| D5 paired comparison at the independent level; CV scores compared with a corrected test | n/a | `sealed/part4/bakeoff_out/pasos.csv` is empty: only the logistic model qualified, so the frozen rule never reached the comparison | — |
| D6 nonsense numbers explained | pass | `reports/robustez/extendido_logistica_cruce_9.csv`: 16.4% on 4,351 person-years, explained in §5 of the doc | — |
| D7 judge or hand-label scores: agreement PASS (`judge_agreement.py`), intervals | n/a | No judge or hand labels: outcomes are census counts (`sealed/person_years/`) | — |
| E1 promised sensitivity runs | pass | `docs/prereg-part4.md` §5 (grep "Extended", "Bounding", "Sensitivity", "Locked"): all four in `reports/robustez/` and `reports/part4_bloqueados/`; imputation spread up to 2.16% in `b_cruce_1.csv` (first written as under 1%; corrected) | — |
| E2 seeds | pass | `docs/checks/part4/audit_checks.txt` A1 (deterministic logistic); `sealed/part4/bakeoff_out/mlp_miembros.csv`: 5 seeds 0.011030–0.011111 | — |
| E3 disagreements investigated | pass | `sealed/part4/bakeoff_out/comparacion.csv`: MLP raw 0.010975, lower than logistic, excluded on calibration; reported in §1 | — |
| F1 plausible against outside numbers | flag | No outside per-person-year figure; totals tie to the cells file (`docs/checks/part4/audit_checks.txt`, B1) | "no published figure gives departures per person-year to compare with" |
| F2 not too good | pass | `reports/part4_bloqueados/bloqueados.json`: locked log loss 0.013970 above development; gain over the sex × age baseline 5.4% raw, 4.4% recalibrated (`audit_checks.txt`, D2) | — |
| F3 effect sizes in units | pass | `reports/probabilidades/cruce_1.csv`: rates in % a year with person-years; `coeficientes.csv`: odds ratios with their comparison | — |
| F4 words match the evidence (`claim_check.py`) | flag | `docs/checks/part4/claim_check.out` ends "PASS 0 fail(s)"; the cold audit found readings it cannot see (average over places, run (b) as upper bound, the locked fit, the rural gap), all reworded (was pass) | "rate in a typical place" |
| F4a many estimates: multiple-comparison adjustment | pass | Holm across the 12 municipal coefficients of `reports/probabilidades/coeficientes.csv`: earlier emigration, education, farm work survive (computed after; corrected 2026-12-26: the urban share too), with model-based intervals. With each department left out in turn, none of the 12 survives (added 2026-12-26, `docs/checks/cluster-intervals/part4_departments.csv`) | — |
| F5 what it does not show | flag | `docs/results-part4.md` §8: returnees, recall, 2018 traits as proxies, no screening; added after the cold audit: the fixed map and the typical place (was pass) | "The intervals hold the map fixed" |
| G cold audit | pass | `docs/checks/part4/cold_audit.md`: a fresh agent recomputed every number of the doc; 14 findings (5 major), all fixed; I reproduced its numbers first (spread 2.16%, 4 refits, ranks 41 and 135) | — |

**Blocked claims:** that a log proves the locked departments were opened only once (A3). Household size (B3) is shown
but not read.
**Disclosures added to the results doc:** the map seen before it was chosen; the fixed map in the intervals; the
typical place; run (b) not an upper bound for some cells; the age misfit in the locked departments; the unchecked
random-effect variances and refit flags; no access log; no outside figure.
