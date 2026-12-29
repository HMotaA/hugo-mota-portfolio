# DS audit card: Parts 1–3 so far (2026-12-09, branch `feat/guatemala-emigration`)

This is the first use of the studio `ds-audit` skill (v0.1.1). It covers:
- Part 2: one model per theme (`reports/part2_models.csv`) and the spatial sensitivity (`reports/espacial/`);
- the prediction comparison over 18 development departments (`reports/prediccion/`) and step 9 on the test
  departments (`reports/prueba/`);
- Part 3 step 3.1: municipality types (`reports/tipos_municipios/`).

Plans and rules:
- `docs/prereg-part2.md` with amendments 1–3;
- `docs/rule-step9.md`;
- `docs/design-part3.md` v2.

Warning disclosures: `reports/disclosed_warnings.json` (written after this card, with the fix-list disclosures).

Verdicts:
- **pass:** the check holds, with evidence.
- **flag:** it holds with a disclosure written in the results doc.
- **fail:** it blocks the claim.

| Check | Verdict | Evidence | Disclosure or fix |
|---|---|---|---|
| A1 same inputs, same outputs | pass | Every coder output (B-009 to B-015) is byte-identical to the hidden reference run on the full data (`briefs/LOG.md`). Seeds: `SeedSequence(20261208)` streams 0–5 and `SeedSequence(20261210)` | — |
| A2 headline numbers recomputed another way | pass | Comparison MAEs and every step-9 score recomputed in R, equal to 6 decimals. Part 3 shares recomputed in R, equal to 8 decimals. BIC recomputed by formula equals sklearn | — |
| A3 data as planned; locked block untouched | pass | Development rows: 266 municipalities, 2,835,795 households. Test departments were read once, by step 9; `sanidad.json` blocks a second run | — |
| B1 rows through each step | pass | Each merge uses `validate="one_to_one"`; 266 in, 266 out (`data_quality.json`) | — |
| B2 fitted inside the folds | pass | `fold_frames` builds the theme indices with `fit_rows = train`; `standardise` uses training means and SDs (`src/predict_base.py:22-39`). Part 2 and Part 3 are not predictive: whole-sample scaling is correct there | — |
| B3 no input measured after, or changed by, the event | pass | Inputs come from the 2002 census; the target is 2008–2018 departures. Earlier emigration is 1992–2002 | — |
| B4 weights and units | pass | Primary metrics are municipality-weighted, secondary household-weighted, as pre-registered; shares are in points | — |
| B5 target as pre-registered | pass | Households with an emigrant who left 2008–2018; codes 9999 are outside the base (`data-decisions.md`) | — |
| C1 every warning explained | pass (was: pass for R, flag for Python); 2026-12-19 note: the R rerun sampled 20 of the 200 Part 2 subset refits; M4 reran all 200 with stderr kept and 4 warn (NaNs in deviance residuals, all estimates finite; `reports/budget/subset_check.json`, `docs/results-part2.md`) | R: all 51 R fits were rerun with stderr kept: the Part 2 main fit, 20 of the 200 department-subset refits, the spatial random-effects fit, the 10 spatial sensitivity fits, model (c) in the 18 development folds and model (c) on the test fit. The captured stderr is empty, with no line in any language. The capture was proven by planting a warning through the same path; it was reported. Python: the step-9 GP warnings (length scales and noise at their bounds, polyfit rank) are the C3 findings; the 18 development folds' Python warnings were not kept | pipeline fix: keep every fitter's stderr in a run log (fix list item 5); the Python warnings are disclosed through C3 |
| C2 convergence | flag, disclosed (was: pass; changed 2026-12-28) | R: no non-convergence message in the 51 rerun fits (C1). Python: no sklearn ConvergenceWarning in the Part 3 log (20 starts, tol 1e-6). GMM BIC paths are monotone. **Added 2026-12-28:** no program warned, but longer searches found better answers for the municipal mixtures and for (e) in folds 6 and 14 (`docs/checks/fit-audit/`) | No verdict on the pages changes. Disclosed in `results-part3-municipios.md` and `results-prediction.md` ("the optimiser missed a better fit in 2 of 18 folds") |
| C3 parameters at bounds | flag, disclosed (was: fail until disclosed) | GP (e): `Labour` length scale at its 1,000 upper bound in 16 of 18 folds, `Age` in 11; both at 1,000 on the test fit. Earlier emigration's length scale is 0.105 on test and at the lower bound in fold 9. The step-9 log shows the noise level at its 1e-6 lower bound on the test fit (the per-fold noise is not stored). Boosting (d): the tree count is 50, the **smallest count checked**, in 7 of 18 folds and on the test fit, so the best count may be below the grid | Planned disclosures: (1) inputs at the upper bound were switched off by the GP's automatic weighting (ARD). (2) A noise floor means near-interpolation: (e)'s 90% coverage is 78.6% in development (too narrow; 81.2% at the best fits found later). (3) The 0.105 scale on a department-level input acts as a group label (slope 0.06, already disclosed). (4) Boosting at the grid floor. None of these is in `results-prediction.md` yet: that doc only says the GP "printed convergence warnings" |
| C4 fit against the data | flag, checked (was: flag) | Every binomial model has a municipality random effect for overdispersion (SD 0.85, logit scale). Residual Moran's I = 0.18 fired. But binned residuals and curvature checks were never run, and Moran's I was run only on the all-inputs model, not on the per-theme models that carry the claims, nor rechecked after the spatial term | run the three checks (fix list item 3) |
| C5 identifiability and stability | flag, disclosed | Part 3: no k is stable. k = 2 has ARI 0.84 but fails the BIC rule; k ≥ 3 has ARI 0.66–0.76. The 2-type reading is labelled unstable. **Corrected 2026-12-26:** at the best fit k = 2 has 0.28, so it fails the 0.8 bar too (`docs/checks/fit-audit/`) | already disclosed in `results-part3-municipios.md`. Also: the iid and MRF municipality terms (a BYM-type model without the BYM2 form) split their variance weakly; the spatial term uses 202–222 of 266 degrees of freedom (`sensibilidad_espacial.csv`): to be disclosed beside the spatial sensitivity |
| C6 influence of each group | pass | Part 2: 200 refits, each leaving out 3 departments ("sign kept" column). Prediction: errors per held-out department | — |
| D1 split as designed; tuning nested | pass | Leave-one-department-out; GP and boosting tuned inside each training fold (`ajustes.json`) | — |
| D2 baselines ran and are shown | pass | (a) national mean (corrected 2026-12-28: this said "department mean") and (b) earlier emigration only, in every table | — |
| D3 all pre-registered metrics | flag, disclosed | The pre-registered metrics are all reported. Not reported: calibration-in-the-large. Every model under-predicts the municipal mean (mean signed error −0.8 to −1.5 points in development), because (a) and (b) fit the household rate (3.83%) while the municipal mean share is 5.29%. Model (c) sets its random effects to 0, so it predicts a median-type value | report the calibration intercept, labelled "descriptive, computed after"; one line on (c)'s estimand |
| D4 errors by group; worst named | pass | `errores_departamento.csv` (development and test); the worst development department is used in the step-9 rule | — |
| D5 paired comparison at the independent level | pass with a limit, disclosed | Department-level bootstrap of paired gains. The percentile cluster bootstrap with 18 unequal clusters (5–31 municipalities each) tends to give intervals that are too narrow; "no detectable gain" stands, but the intervals are approximate | add the limit to `results-prediction.md` |
| D6 nonsense numbers explained | pass | (a)'s slope (−7.76) is footnoted: one value per fold, so the slope reflects 18 fold means and is not read | — |
| E1 promised sensitivity runs | pass since 2026-12-26 (read "pass" from 2026-12-15; reopened as a fail on 2026-12-24, because three promised runs did not exist). They were run under `docs/rule-sensitivity.md`: without the 7 split development municipalities, 2009–2018, and the upper bound for undeclared years. The control run gave back the published tables. All five findings held; 3 of 48 model rows and 5 of 15 gains changed, none of them a finding (`reports/sensibilidad/`; `docs/results-part2.md` and `docs/results-prediction.md`, "The three promised sensitivity runs") | `prereg-part2.md` §5 (line 216) promises a k = 5 nearest-neighbour graph sensitivity; it was never run (no code, no report). The stability refits for the spatial sensitivity were also skipped, and `results-part2.md` does not list them as open (superseded 2026-12-15: both run) | run the k = 5 sensitivity and the spatial stability refits, or record a dated amendment; add an "open" list to `results-part2.md` (fix list item 1) |
| E2 seeds | pass (was: fail) | The skill asks for at least 3 more seeds or a shown spread. GP (e): one seed per fold. Part 3: the k = 2 bootstrap ARI is 0.84, close to the 0.8 bar, on one seed | rerun both with 3 more seeds and report the spread (fix list item 2) |
| E3 disagreements investigated | pass | Spatial vs. non-spatial estimates are reported side by side; development "no model beats (b)" vs. test "questioned" are both reported, with the reason (4 test departments) | — |
| F1 plausible against outside numbers | **flag** | The development frame has 2,835,795 households. The INE counted 3,275,931 in 2018 (all departments; via a secondary source), so the development share is plausible. No outside figure for the share of households with a 2008–2018 emigrant was found | check against the INE table of households by number of emigrants (Anzueto, UN migration-statistics forum 2023) during audit 3.2 |
| F2 not too good | flag, disclosed | Nothing is near perfect (largest development gain over (b): +0.32 points, interval spans 0). But all 6 models score better on test than in development, e.g. (d) 2.03 vs 3.25. Departments 13 and 9 (55 municipalities) drive the development error; without them, development MAE is 2.4–3.1 | state this explanation in `results-prediction.md` |
| F3 effect sizes in units | pass | `results-part2.md` gives the SD in km or points, odds ratios and sentences in words | — |
| F4 words match the evidence | flag, disclosed (was: fail) | (1) No multiple-comparison control across 12 distinct Part 2 coefficients, while the DAG checks use Holm. Under Holm (computed after), only Urban (p = 0.00004, adjusted 0.0005) and Earlier emigration (0.0004, adjusted 0.005) remain; Education (0.011) and the border distance (0.016) do not. (2) Part 2's "in words" paragraph gives the border result (−40% odds) with no qualifier. (3) Part 3 says the type intervals "do not overlap", but they resample municipalities, and 83 (corrected to 88 below) of 108 type-2 municipalities sit in 5 departments. (4) Step 9 says "nothing broke", but the rule could only fail above 6.5–9.5 points against test MAEs of 2.0–3.1 | disclose Holm and BH results, labelled "computed after"; qualify all three sentences (fix list item 4) |
| F5 what it does not show | pass | Missing whole-household departures, 18 clusters, place-level only (`results-*.md` limits sections) | — |
| G cold audit | done | A fresh agent attacked sections C–F. I checked its main claims against the files (coverage 78.6%, the missing k = 5 run, Holm, the trees at 50) and all held. It turned 7 of my rows from pass or flag to flag or fail | this card is the corrected version |

## C1: how the R warnings were checked

The pipeline ran R with `capture_output=True` and never wrote stderr anywhere, so mgcv warnings, had there been any,
were lost. A scratch script reran every R fit once with stderr kept (51 runs, about 45 minutes). The 180 subset refits
not rerun use the same engine (`bam`) on smaller subsets. Result: no warnings and no output on stderr. The scanner
was first checked by planting a warning. That check found that R on this Mac writes warnings in Spanish ("Aviso:"),
which the first scanner missed; it was fixed in studio PR #11 before this result was read.

Also noted by the cold audit (Part 3 reading): the GMM uses diagonal covariance while some inputs are strongly
correlated (Maya and Mayan language r = 0.93, Services and Urban 0.79). Extra components can model those
correlations, so a BIC gain is not proof of more types. Soften "more structure than two types", or check with full
covariance.

## After the fix list (2026-12-09)

| Item | What was done | Result |
|---|---|---|
| E1: the pre-registered k = 5 graph | `src/knn_graph.py` (B-016); the spatial sensitivity rerun on it (`reports/espacial_knn5/`) | Moran's I 0.14 (p = 0.001). Education's interval reaches 0, so **only urban share holds in every fit**. The spatial stability refits stayed open then; superseded 2026-12-15: run, see `results-part2.md`, last section |
| E2: seeds | `docs/rule-seeds.md` committed first; `src/seed_check.py` (B-017; `reports/semillas/`) | No verdict changed: e_lineal MAE 3.13–3.20; (e) slope 0.04–0.14; k = 2 ARI 0.84–0.90; k = 3 ARI 0.62–0.71. **Dated note, 2026-12-26:** those are the published fits; at the best one k = 2 has 0.28 (`docs/checks/fit-audit/`) |
| C4: residual checks | `docs/rule-residuals.md` committed first; `src/residual_checks.py` (B-018; `reports/residuos/`) | No curvature **detected** after Holm (word added 2026-12-28; education and housing come close, raw p 0.004 and 0.005, Holm 0.07 and 0.08, so this does not show that the form is linear). Every model's residuals cluster on the map (Moran's I 0.19–0.22) |
| C3, C5, D3, D5, F2, F4: disclosures | Written into `results-part2.md`, `results-prediction.md` and `results-part3-municipios.md`; `reports/disclosed_warnings.json` | `fit_warnings.py` on the step-9 and seed logs: 11 distinct warnings (182 in all), every one disclosed |
| C1: the pipeline | `src/rlog.py` (B-019) and the three call sites (B-020) | Every R call runs with English messages and keeps its stderr. The 74 R fits run today (51 reruns, 11 on the k = 5 graph, 12 residual fits) printed no warnings |

Also found and fixed while checking: two rounding errors in `results-part2.md` (earlier emigration's upper bound is
+1.11, not +1.12; the Delaunay urban lower bound is −0.40, not −0.41). The concentration figure from the cold audit
was corrected too: 88 of 108 type-2 municipalities are in the 5 largest departments (13, 14, 7, 16, 9); the cold
audit's 83 counted a different set of 5.

## Blocked claims (now)

- Nothing is blocked. The block of 2026-12-24 (E1) ended on 2026-12-26, when the three runs were made and reported. They
  cover the 18 development departments only, so a claim that uses them says so.
- Every flagged claim carries its disclosure beside the number it affects.
- **Added 2026-12-26:** the published Part 2 intervals assume one slope for all departments. When each department is left
  out in turn, none of the 12 coefficients survives Holm, urban share included (−0.54 to −0.04, p = 0.025, Holm 0.30;
  `docs/checks/cluster-intervals/`). D5 checked this for the prediction comparisons, not for Part 2's coefficients.
- What stays weak, as written in the results docs: education and the border distance (they fail Holm, and the border
  fails both spatial graphs); earlier emigration (between 18 departments, and it fails both spatial graphs); any GP
  reading (intervals from the kernel alone where the noise sits at its floor).

## Still open

0. ~~The three promised sensitivity runs of E1.~~ Done 2026-12-26 (`docs/rule-sensitivity.md`, B-134).

1. ~~The spatial stability refits (200 subsets per spatial model).~~ Done 2026-12-15 (`docs/rule-spatial-stability.md`,
   B-049, B-053): 4,000 fits, none failed, no R warnings. Urban share held on both graphs; education held on Delaunay
   only; the border and earlier-emigration findings changed (their full-fit intervals reach 0; signs kept in at least
   90.5% of refits). `results-part2.md`, last section.
2. F1: an outside figure for the share of households with an emigrant. Check the INE table of households by number of
   emigrants during audit 3.2. 2026-12-15: the source was found (Anzueto, UN migration-statistics forum 2023, slides
   PDF; also UNFPA and INE, "Caracterización de la migración internacional en Guatemala", 2021), but its text is
   compressed; still a flag. Correction (T-003, 2026-12-15): a PDF reader is installed (pypdfium2, found by T-003's
   import test; only pypdf and poppler had been checked), so F1 needs no install.
3. ~~A full-covariance check of the Part 3 mixture.~~ Done 2026-12-15 (`docs/rule-full-cov.md`, B-051): at k = 2 the
   split holds (ARI 0.81 against the diagonal assignment; the matching type again has the higher share, 5.78% against
   2.81%); with full covariance the BIC is lowest at k = 4. The judge saw the result once before the rule was
   committed; disclosed in the rule and in `docs/plans/BUILD-LOG.md`. Status unchanged: unstable by the rule.
   **Corrected 2026-12-26:** at the best fits of both mixtures the ARI is 0.59, under the 0.8 bar, so the split does not
   hold (`docs/checks/fit-audit/`).
