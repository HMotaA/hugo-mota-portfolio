# Did every published fit reach its best answer?

Part 4's `bam` lost its department effect and still said "converged" (`docs/checks/part4-variance`). This check asks
the same of the other
published fits. The rule (`RULE.md`) was committed before any result. Every fit is one or more rows in `fits.csv`.
All of it is descriptive, computed after the published results. Only the 18 development departments were read. No
published page was edited during the audit; the pages were corrected afterwards, the same day.

## Answer

- **Part 2 (theme models), its slopes by department, and this morning's mixed models: no fault found in any fit that
  was run.** The 12
  theme models give the same standard deviations (SD) and estimates to four decimals.
- **Prediction: the multilevel model (c) and the GLM show no better answer in any of the 18 folds.** The Gaussian process (e)
  stops short in folds 6
  and 14, by 1.0 and 6.8 units, as `docs/checks/replication-2` had found; its verdict stays.
- **Part 3, municipalities: wrong.** The two published types are not the best two-type answer, and neither are the
  three-type one and the
  full-covariance ones at 2 and 3 types. This changes statements on the page (below).
- **Part 3, households: the fits stop early, and nothing published in the text changes.** The choice of 3 types stands.
- **Part 4: 15 of the 18 held-out fits and 6 of the 19 fits behind the recalibration had lost their department
  effect.** With all of them
  corrected, logistic regression still wins, and is better calibrated than published.

## Methods, by exact name

- **Mixed models (`laplace.py`, `mixed.py`).** The published `mgcv` call is repeated and every SD is read. The same
  criterion, the Laplace
  approximate restricted likelihood (REML), is then maximised by a program written for this check: penalised Newton
  for the coefficients,
  Nelder-Mead for the log SDs, from the published SDs, from spread starts and from the best points of a grid that
  includes SDs near 0.
- **Families of refits (`families.py`).** The compiled fitter of `interval-coverage/fitter.py`, best of five starts,
  two of them with SDs near 0.
  The columns of `fits.csv` hold the worst refit among those repeated with the study's own call; the intervals in the
  note use every refit.
- **Part 4 (`part4.py`).** The published `bam(method = "fREML", discrete = TRUE)` call is repeated on the development
  cells. The exact Laplace REML
  of the same model is then computed from all 2,278,657 cells, without rounding, and maximised by Nelder-Mead from two
  or three starts.
- **Municipal types (`mixtures.py`).** scikit-learn `GaussianMixture`: 1,000 starts (diagonal) or 300 (full
  covariance), half from k-means and half
  from random rows, tolerance 1e-8. A better answer counts only if its smallest variance is at least 0.001 (RULE.md,
  clarification 1).
- **Household types (`mixtures.py`).** Latent class analysis by my own EM, 200 starts; the best run until 200 steps
  together gain under 0.001. The
  pattern counts were rebuilt in memory from the raw 2018 files with a department filter inside every read; the
  published BIC came back.
- **Gaussian processes (`gp.py`).** Own marginal likelihood, L-BFGS-B, the published answer and 40 more starts.
- **Plain GLMs (`convex.py`).** One optimum exists; the score and the Newton decrement are computed at the published
  answer.
- **Can it fail? (`plant.py`, `plant.csv`).** The usual `bam` call on made-up municipalities split into 1,512,000
  sparse rows says "converged" with a
  department SD of 0.002 (0.549 on the same data unsplit; best 0.550), and the check calls it wrong by 30.8 units. A
  lost SD, a mixture, a latent class
  model and a Gaussian process cut short are also caught, and each clean look-alike passes. The Gaussian process had
  no separate look-alike.
  **The first version of the two mixture plants failed** (`plant_first.csv`): with 4 types the best answer is
  degenerate, so the check could not see the fault, and
  the "clean" example, the published two types, was itself wrong. I moved both to made-up data and withdrew my
  verdicts on every degenerate mixture.

## Second round (2026-12-26, evening)

Rule: `RULE.md`, clarification 2, committed before its results. It ran what the first round left for lack of time, on the 18 development departments
only. It was interrupted twice by the network and once by a power cut; every result file was parsed again after the power cut and none was broken.

| Fits by verdict | ok | wrong | corrected | not checked |
|---|---|---|---|---|
| Before (first round, its pages corrected, and Part 4's refitted side runs) | 350 | 0 | 51 | 182 |
| After the second round | 657 | 13 | 56 | 17 |
| Now, after a second reader's check and with the pages corrected | 656 | 0 | 71 | 16 |
| Then, with the 22 fits of `docs/checks/part4-jackknife` (P4J-*) | 678 | 0 | 71 | 16 |
| Then, with 36 fits of `docs/checks/finding3` (F3-*) and 14 of `docs/checks/part4-coverage` (P4C-*) | 728 | 0 | 71 | 16 |
| Then, with 14 fits of `docs/checks/committee` (CM-*), 4 rows of `docs/checks/part3-lean` (P3L-*) and 2 of `docs/checks/gp-starts` (GPS-*), 2026-12-28 | 748 | 0 | 71 | 16 |
| The table now, with 2 fits of `docs/checks/holm-spread` (HS-*), 72 of `docs/checks/fold-graph` (FG-*) and 8 of `docs/checks/neighbour-intervals` (NI-*), 2026-12-31 | 830 | 0 | 71 | 16 |

Some open rows stood for 12 or 18 fits, so the totals differ. The third line moves three fits: GP-MH-e_lineal-20 (below); (c+h) without department 3, `ok` by the
rule but with a department SD near 0 that the check does not confirm (0.003 against 0.055, 0.015 units); and P4-run-b, whose row is now the same call on new draws.

**A second reader found a fault that this check had missed** (GP-MH-e_lineal-20: a better answer by 0.141, where 41 starts here had found 0.014). So every Gaussian-process fold
was searched again from 100 more starts, half of them random over the whole range the study allows (RULE.md, clarification 3): 182 fits, 169 of them called `ok` before.
**1 changed: that same fold.** Why it was missed: few starts, not a narrow range. Only 7 of the 100 new starts reach that answer (3 of 50 in the old range, 4 of 50 in the wide one). At 3 in 50, 40 starts miss it about 1 time in 12.
Two other folds have an answer that only 3 of the 100 reach (e-linear: upper bound, department 8; without split municipalities, department 3), so a better one there cannot be ruled out.
So read every verdict here as "no better answer in N starts". N is 141 for a Gaussian process, 3 to 5 for a mixed model, 5 for a family's refit, 2 or 3 for Part 4, and 200 to 1,000 for the types.

**No fault in:** the people-target models with other bases and their refits without a department; the models with a map term (Part 2, people-target
and urban-shape) that were run; the multilevel model (c) on 71 of its 72 new folds; the 20 imputations and the three other refitted side runs of Part 4,
by a second program; step 9's training fits (the effect on the scored side, the test departments, is unknown); 111 of Part 2's 200 subset refits in the main run (worst gap 0.016).

**Part 4, now shown and no longer inferred:** the published call, repeated on the rebuilt development cells, gives a department SD of 0.021 without the
add-back, 0.020 without unlisted households and 0.002 in the extended model. The best SDs from 2 starts are 0.58 to 0.60, 25 to 27 units better. The page already carries the
corrected fits. Of the first 8 of the 200 published refits, 3 had lost it too; all 200 were refitted in `docs/checks/part4-variance`. For run (b), the published call was tried on 3 of the 20 new draws and reached the best of 2 starts in all 3 (the other 17 were not tried). That fits what `part4-robustness` inferred: the published bounding run was fitted well.

**Wrong, and corrected on their pages the same day (published -> all 18 folds at the best found: 141 starts for each Gaussian process, 3 for (c)).** No conclusion changes. The corrected gains are in `corrected_gains.csv`,
which the interval gate reads.

| Fits | Folds short (largest gap) | Error, points | Gain over (b) |
|---|---|---|---|
| (c), upper bound | 16 (0.26) | 3.88 -> 3.86 | 0.08 (−0.72 to 0.70) -> 0.10 (−0.68 to 0.70) |
| (e), without split municipalities | 14, 22 (6.3) | 3.99 -> 3.95 | −0.56 (−1.27 to −0.05) -> −0.53 (−1.24 to −0.02) |
| (e-linear), without split municipalities | 8, 14 (2.0) | 3.19 -> 3.11 | 0.24 (−0.32 to 0.69) -> 0.32 (−0.13 to 0.71) |
| (e), 2009–2018 | 14 (5.8) | 3.70 -> 3.69 | −0.41 (−1.11 to 0.08) -> −0.40 (−1.10 to 0.08) |
| (e), upper bound | 6, 9 (0.5) | 4.36 -> 4.49 | −0.40 (−1.35 to 0.20) -> −0.53 (−1.43 to 0.09) |
| (e-linear), upper bound | 8 (1.1) | 3.54 -> 3.61 | 0.42 (−0.08 to 0.86) -> 0.35 (−0.23 to 0.86) |
| (e+h), municipal-history | 13 (0.13) | 1.38 -> 1.41 | 2.07 (1.36 to 2.68) -> 2.04 (1.36 to 2.62) |
| (e-linear+h), municipal-history | 7, 8, 20 (0.32) | 1.46 -> 1.47 | 1.99 (1.25 to 2.63) -> 1.98 (1.24 to 2.63) |

- **(c), upper bound, without department 16:** `mgcv` stopped with a department SD of 0.002; the best of 3 starts is 0.17. Started from there, `mgcv` itself scores 1,660.468 against its
  published 1,660.723 (`fold_effect.py`). The Part 4 fault, in small.
- **Gain over history alone (h):** (e+h) 0.66 (0.40 to 0.91) -> 0.63 (0.39 to 0.87); (e-linear+h) 0.58 (0.30 to 0.83) -> 0.57 (0.28 to 0.83). Both still pass the rule.
- **Stability of three household types:** 165 of 200 refits stop more than 1 unit short (largest 2.5). With better refits the median agreement is 1.000, not 0.996. The test
  still passes.
- **Subset refits with a map term:** 6 of 4,000 repeated, among them the five that `replication-2` had traced. Those stop 0.13 to 1.17 units short; the page already gives the right share (97.5%).
  **Not done** (added 2026-12-31): the rule also asked for every fiftieth subset, for the 10 models and 2 graphs. Only six fits were repeated. `../refits-sample/` later ran all 4,000 again with the same program: that shows the same answers, not that they are the best ones.

**Still open (16):**
- **Nothing to compare with (15):** 12 mixtures whose published answer has a variance below the floor of 0.001 (RULE.md, clarification 1), two boosting models and the neural network.
- **Needs a closed file (1):** the 4 set-aside departments (P4-locked), the only entry left in `../unread_fits.json`. Run (b)'s published draws are sealed too; its published numbers are superseded by P4R-b.
- **Every open row was reached, but not every refit behind a family row.** Under `ok` or `corrected`, these were only sampled with the study's own call:

  | Family | Repeated | Not repeated |
  |---|---|---|
  | Part 2, subsets without 3 departments, main run | 111 of 200 | 89 |
  | The same, each of the three sensitivity runs | 4 of 200 | 196 |
  | Subsets with a map term, 10 models and 2 graphs | 6 of 4,000 | 3,994 |
  | Part 4, resamples of departments | 8 of 200 | 192 |
  | Leave-one-department-out intervals of cluster-intervals (12) and urban-shape (5) | 4 fits of each family | 15 of each (14 where 17 departments enter) |
  | bias-analysis | 20 of the 1,000 draws of each of 4 prior sets | 980 of each |
  | interval-coverage, simulated data | 60 sets of each arm | the rest |

  For the subsets without a map term and the leave-one-out intervals, the fitter of this check covered every refit; what was sampled is the study's own call.

Order of work, changed from the rule: the household stability, the first refits of Part 4 and part of the refits with a map term were run
before the rest of the 200 subsets, because each closes a row and the subsets only add to one.

**`scripts/fit_gate.py` passes:** the 14 wrong rows are `corrected`, each naming its page and section.
**Later files (up to 2026-12-31):** `inventory.py` finds 134 files with a fitting call. The rule's plan covers 86. The other 48 were added after it, and RULE.md names them in dated notes: 29 up to
2026-12-29, 18 on 2026-12-30 and 1 on 2026-12-31. This audit read fits of 15 of the 48, which have rows in `fits.csv`: `part4-coverage/fitter.py`, `part4-replication/fitter.py`, `part4-variance/search.R`, `finding3/hier.py`,
`committee/fitter.py`, `gp-starts/run.py`, `part3-lean/homes.py`, `part3-lean/munis.py`, `holm-spread/multilevel.py`, `holm-spread/second_fit.R`, `fold-graph/graph_fits.py`, `fold-graph/second_start.R`,
`neighbour-intervals/methods.py`, `neighbour-intervals/second_fit.R` and `neighbour-intervals/audit/mysim.py`. **The other 33 were never audited here.** What was checked about
their fits, if anything, is in the page of their own folder. `inventory.py` stops with an error at a file that RULE.md does not name.

### Edits of the second round (made on 2026-12-26; the published numbers stay beside the corrected ones)

1. `docs/results-prediction.md`, table of the three sensitivity runs, the rows for (c), (e) and (e-linear):
   > | (c) logistic | −0.01 (−0.80 to +0.57) | +0.09 (−0.47 to +0.53)* | +0.03 (−0.72 to +0.59)* | +0.10 (−0.68 to +0.70)* |
   > | (e) Gaussian process | −0.51 (−1.26 to +0.01) | −0.53 (−1.24 to −0.02)* | −0.40 (−1.10 to +0.08) | −0.53 (−1.43 to +0.09) |
   > | (e-linear) | +0.32 (−0.13 to +0.72) | +0.32 (−0.13 to +0.71) | +0.31 (−0.12 to +0.68) | +0.35 (−0.23 to +0.86) |
2. The same section. "the largest is 0.42 (−0.08 to 0.86), model (e-linear) in the upper-bound run." becomes:
   > the largest is 0.35 (−0.23 to 0.86), model (e-linear) in the upper-bound run. Nine folds of these runs had stopped before a better answer; the table gives them at the best found (corrected 2026-12-26,
   > `docs/checks/fit-audit/`), and `reports/sensibilidad/` keeps the first values.
3. The same section. "from −0.01 to between 0.03 and 0.09" becomes "from −0.01 to between 0.03 and 0.10".
4. `docs/checks/municipal-history/README.md`, the rows for (e+h) and (e-linear+h):
   > | (e+h) Gaussian process with history | 1.41 | **+2.04 (1.36 to 2.62)** | **+0.63 (0.39 to 0.87)** | 1.04 | 85% | yes |
   > | (e-linear+h) | 1.47 | **+1.98 (1.24 to 2.63)** | **+0.57 (0.28 to 0.83)** | 1.01 | 81% | yes |

   Under the table: "Four folds of the two Gaussian processes with history had stopped early; these are the best answers found (corrected 2026-12-26, `docs/checks/fit-audit/`)."
5. The same file. "by 0.58 to 0.66 points" becomes "by 0.57 to 0.64 points". In the simulations paragraph, "in the data it gains 0.66" becomes "in the data it gains 0.63".
6. `docs/results-part3-households.md`, section 1, after "a median bootstrap ARI of 0.996 (200 refits)":
   > (with each refit at the best of 26 long runs it is 1.000; 165 of the 200 had stopped up to 2.5 units short; corrected 2026-12-26, `docs/checks/fit-audit/`)

## To repeat

Each script gives its command in its first lines; `<scratch>` is any folder outside the repository. They need `numba`, which
`requirements.txt` does not list. **From a clone,** the fits that need INE's 2018 microdata cannot run: `part4.py`, `side_runs.py` and
the `homes` steps of `mixtures.py`. The municipal-history fits are left out with a message, and `collect.py` then refuses to
write `fits.csv`, because it would lose their rows. Do not run `collect.py` over the table of the second round in any case: it would undo
the corrections noted since. `merge.py` adds new results to it.
The `spatial` step of `families.py` reads the 200 refits that `src/spatial_refits.py` leaves in `~/gtm-work/espacial_estabilidad`, which are not in the repository.

## What is wrong, and what changes

### Municipal types (`docs/results-part3-municipios.md`)

| | Published | Best answer found |
|---|---|---|
| Two types, log-likelihood | −3,495.3 | −3,484.0 |
| Sizes | 158 and 108 | 95 and 171 |
| Agreement with the published split (ARI) | | 0.27 |
| Households with an emigrant, low and high type | 2.87% and 6.03% (ratio 2.11) | 2.36% and 5.37% (ratio 2.28) |
| Median stability in 200 refits (bar 0.8) | 0.84, passes | 0.28, fails |
| Agreement of the diagonal and full-covariance splits (bar 0.8) | 0.81, "the split holds" | 0.59, does not hold |
| Three types, log-likelihood | −3,134.0 | −3,089.5 (ARI 0.28 with the published) |

- **The better split isolates 95 municipalities where few people are Maya (median 1.3%, highest 14%) or speak a Mayan
  language
  (0.7%, 7%).** Its smallest variance is
  0.002, so it is a tight group. If a type must have every variance over 0.01, the best two-type answer is almost the
  published one (1.1 units
  better, ARI 0.90), and the published three types are the best. So the published split is a real second-best answer,
  not nonsense.
- **It explains an oddity on the page:** a quarter of the 1,500 fresh refits scored 0.25 or less, because refits jump
  between these two answers.
- **The refits stop short too:** 134 of 200 at two types, 83 at three and 22 at four stop more than 1 unit below a
  better answer. With better
  refits the median agreement with the published types is 0.90, 0.52 and 0.74 (published 0.84, 0.71, 0.76).
- **What stands:** no number of types is stable, two is the fallback, and the type with more Maya municipalities has
  more emigration in these data, though no gap cannot be ruled out (`../part3-lean/`).
- **From 4 types on, the published diagonal answers contain a type with a variance under 0.0001.** These are
  degenerate: their likelihood, and so their BIC, has no
  meaning as evidence for more types. The full-covariance answer at 4 types has a smallest variance of 0.0002.

### Gaussian process (e) (`docs/results-prediction.md`)

With all 18 folds at the best of 141 starts: error 3.95 -> 3.91 points, gain over (b) −0.51 (−1.26 to 0.01) -> −0.47 (−1.22 to
0.06), slope 0.06 -> 0.04, coverage
78.6% -> 81.2%. It still does not beat the simple model. The version with a linear mean is at its best in all 18 folds.

### Household types (`docs/results-part3-households.md`)

The study's EM stops when one step gains less than 1e-8 of the log-likelihood, about 0.1 units here, while many small
steps are left.

- **Main run, k = 3:** 0.7 units short, no pattern changes type. The rule still picks 3 (2018 members as recorded: 4).
- **k = 4 to 9 and most 2018 fits:** 1.3 to 448 units short, so `wrong` by the rule. At k = 4 and 5 no household type
  changes. At k = 7
  the BIC is 632 (2008) and 896 (2018) points too high and 17 of 175 patterns change type (2008). No choice of k and
  no text depends on them.

### Part 4 (`docs/results-part4.md`)

| Logistic regression | Published | Every fit corrected |
|---|---|---|
| Held-out log loss, raw | 0.011137 | 0.011132 |
| Calibration slope (intercept), raw | 0.836 (0.075) | 0.840 (0.105) |
| Log loss, recalibrated | 0.011253 | 0.011217 |
| Calibration slope (intercept), recalibrated | 0.942 (−0.085) | 0.972 (−0.036) |

- **My repeat of the published calls gives every published number back**, so the difference is the fault alone
  (`part4_scores.json`).
- **The winner does not change:** the other two models are still outside the calibration limits.
- **Which fits failed is erratic:** 15 of 18 folds and 6 of 19 inner fits. The slopes for women and for education were
  right; farm work and urban share were wrong.
- **The correction itself holds.** By the exact criterion its full fit is 0.104 units short, and its worst
  leave-one-out fit 0.223 (11 of 18 are over the limit),
  just over the 0.1 limit, so the rule calls them `wrong`. The exact SDs are 0.591 and 0.818, against 0.60 and 0.80,
  and no coefficient of the full fit moves
  by more than 0.007. That README already gives a noise of about 0.1 for its score.

**After this audit (2026-12-26):** the pages named above were corrected the same day, so the rows called `wrong` in the tables below are now `corrected` in `fits.csv`, each with the page and section that carries it.
The counts below are the audit's own, before that.

## `fits.csv`

- `variances`: how many variances the model has. A fit with fewer rows than that has variances nobody read; `../unread_fits.json`
  gives the reason.
- `ok`: no better answer beyond the limit. `wrong`: a better one exists. `corrected`: `wrong`, and the page already
  carries the correction
  (Part 4, through `docs/checks/part4-variance`). `not_checked`: not run, with the reason.
- I did not turn a `wrong` into `corrected` because its effect is small. `scripts/fit_gate.py` therefore fails on this
  file until the pages are edited. That is the gate working.
- Criteria are written so that lower is better for mixed models, and higher is better for mixtures, latent classes,
  Gaussian processes and GLMs.

Fits by verdict (one family of refits counts once):

| Group (`fit_id`s) | ok | wrong | corrected | not checked |
|---|---|---|---|---|
| Part 2 | 29 | 0 | 0 | 21 |
| Prediction | 53 | 2 | 0 | 3 |
| Sensitivity runs | 87 | 0 | 0 | 60 |
| Municipal types | 2 | 7 | 0 | 12 |
| Household types | 6 | 13 | 0 | 0 |
| Part 4, published calls | 18 | 6 | 19 | 8 |
| Part 4, the correction (part4-variance) | 4 | 4 | 0 | 0 |
| cluster-intervals | 23 | 0 | 0 | 0 |
| people-target | 58 | 0 | 0 | 49 |
| municipal-history | 51 | 0 | 0 | 20 |
| theme-gains | 1 | 0 | 0 | 0 |
| urban-shape | 15 | 0 | 0 | 5 |
| interval-coverage | 1 | 0 | 0 | 0 |
| bias-analysis | 1 | 0 | 0 | 0 |
| All | 349 | 32 | 19 | 178 |

## Not checked, and why (first round; the second round above says what is still open)

- **Part 4 runs that need a sealed file:** the extended model (adult schooling), run (b), the sensitivity run, the run
  without the add-back and the
  score on the 4 set-aside departments. They used the same call. The run without the add-back gives education 0.39 and
  urban share −0.247, like the faulty
  fit (0.40 and −0.245) and unlike the corrected one (0.30 and −0.34), so it probably has the fault. That is an
  inference, not a check.
- **The 200 published Part 4 refits:** the same call; `docs/checks/part4-variance` is redoing them.
- **Boosting and the MLP:** no optimum is claimed, so there is none to check.
- **Mixtures whose published answer is degenerate** (4 or more types): no best answer exists.
- **Not run for lack of time; the scripts resume where they stopped:** models with a map term other than the 18
  published prediction folds (the
  Part 2 ones were fitted by another program in `docs/checks/replication-2`, with the same estimates); the prediction
  folds of the sensitivity runs and of
  municipal-history; people-target with other bases and its leave-one-department-out refits; step 9's training fit.
- **Partly checked:** Part 2's 200 `bam` refits without 3 departments: 20 were repeated for the main run and 4 for
  each sensitivity run (worst gap 0.017);
  the sign shares were recomputed from the best fits of all 200: two of 64 move by one subset (labour market), none
  crosses 80%. In cluster-intervals and urban-shape the study's `gam` was repeated for every sixth department only,
  plus the full fit; the best fits cover all
  departments. interval-coverage: 60 sets of each arm. bias-analysis: 20 of the 1,000 draws of each prior set, and not
  its `gam` tipping points.
- **No fit to check:** undercount is arithmetic. Residual checks are least squares.
- The published stability of three household types was not redone with better refits.


## Proposed edits (none made during the audit; made the same day, see "After this audit")

1. `docs/results-part3-municipios.md:20-22`: beside k = 2 and k = 3, say that a better answer exists (log-likelihood
   11 and 45 units higher) and that the stability of
   the best k = 2 answer is 0.28, not 0.84.
2. `docs/results-part3-municipios.md:31-34`: "they pass the resampling test" and "partly luck" become: the pass
   belongs to a second-best answer; refits jump between two splits.
3. `docs/results-part3-municipios.md:45-76`: head the section with the best split (95 and 171; 2.36% and 5.37%; ratio
   2.28), and redo its intervals.
4. `docs/results-part3-municipios.md:94`: "the only one that passes the resampling test" no longer holds.
5. `docs/results-part3-municipios.md:197-207`: "the split holds" (0.81) becomes "does not hold at the best answers"
   (0.59).
6. `docs/model-card.md:18,23` and `README.md:47-49`: the same two numbers.
7. `docs/results-prediction.md:29`: (e) 3.91, −0.47 (−1.22 to +0.06), 0.04, 81%, or a note that two folds stopped short.
8. `docs/results-part4.md:24`: after recalibration 0.011217, slope 0.972 (−0.036), as a dated correction. Line 36:
   +0.8%, not +1.0%.
9. `docs/results-part4.md:215-218`: the municipal inputs without the add-back come from the same faulty call; mark
   them as not verified.
10. `src/gmm_types.py`: more starts (at least 300, half from random rows) and a floor on the variance. `src/lca.py`:
    stop on the gain of many steps, not of one. **Added on 2026-12-26 as options for new runs** (`LONG_SEARCH`, `LONG_STOP`); the published fits
    stay the default, and no run uses the options yet.
