# Part 4 with each department left out, by a second program (2026-12-26)

**Answer: the published verdict holds.** With each of the 18 departments left out in turn, a second program also finds
that none of the 12 municipal conditions passes Holm. The smallest Holm p is 0.17 (published: 0.16).
No interval crosses 1 that did not before, and no Holm verdict changes.

**What is new:**
1. **The urban share rests on one department.** Without it, the odds ratio is 0.82, not 0.71, and the condition fails
   Holm (0.86) even with the model's own interval. Without any other department it passes.
2. **The side runs say the same, with one exception.** No condition passes in the run without the add-back, the run
   without unlisted households or the bounding run. In the extended model, education does: 1.48 (1.17–1.87), Holm p =
   0.034.
3. **No condition passes when its slope may differ by department,** now for all 12 and not only for the three published.

Descriptive, computed after Part 4's results. Rule: `RULE.md`, committed before any fit of this check (public copy made on 2026-12-28; the public history was condensed, so it cannot show that order, [why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)). It was not blind:
the published numbers had been read. 18 development departments only.

## 1. The main run

**Proof first:** the full fit gives SDs of 0.591 and 0.817 and an urban coefficient of −0.339, as expected.

| Condition | Published, departments left out | Holm | Second program | Holm |
|---|---|---|---|---|
| Earlier emigration | 1.69 (0.96–2.99) | 0.67 | 1.70 (0.96–2.99) | 0.66 |
| Education | 1.35 (1.06–1.72) | 0.21 | 1.35 (1.06–1.72) | 0.19 |
| Farm work | 1.35 (1.07–1.71) | 0.16 | 1.36 (1.07–1.71) | 0.17 |
| Urban share | 0.71 (0.49–1.03) | 0.67 | 0.71 (0.49–1.03) | 0.66 |
| Housing | 1.12 (0.80–1.58) | 1.00 | 1.13 (0.80–1.58) | 1.00 |

- **Printed digits that differ** are the ones visible above, plus three terms that no page prints with this interval:
  the two distances and the year 2018 (`principal.csv`).
- **People's traits and years:** the same to every digit the page prints.
- **Against the limits of the rule:** every coefficient is within 0.035 errors (limit 0.05). The errors are 0.98 to 1.06
  times the published ones. One is just over the 5% limit: distance to the Mexican border, 5.7%.
- **The cause of every gap is the correction's coarse search for the SDs** (`coarse.json`, added after reading the
  result). At the correction's own SDs, this program gives its coefficients to 0.00001 and its errors to 0.005%.
- **Starts:** two per fit, and they agree in all 184 fits of this check. No fit failed.

## 2. Slopes that may differ by department

| Term | Published | Second program | Holm over the 12 | Spread of the slope (SD) |
|---|---|---|---|---|
| Woman, against man | 0.25 (0.19–0.34) | 0.25 (0.19–0.34) | | 0.56 |
| Education | 1.50 (1.03–2.17) | 1.50 (1.03–2.16) | 0.31 | 0.56 |
| Farm work | 1.32 (1.04–1.67) | 1.31 (1.03–1.67) | 0.28 | 0.25 |
| Urban share | 0.78 (0.60–1.02) | 0.79 (0.60–1.02) | 0.56 | 0.26 |
| Services | | 1.53 (1.08–2.18) | 0.24 | 0.37 |
| Housing | | 1.02 (0.74–1.41) | 1.00 | 0.39 |
| Labour | | 1.05 (0.83–1.33) | 1.00 | 0.31 |
| Age | | 1.05 (0.79–1.41) | 1.00 | 0.32 |
| Maya identity | | 0.81 (0.49–1.34) | 1.00 | 0.65 |
| Mayan language | | 0.65 (0.37–1.15) | 0.90 | 0.69 |
| Distance to the capital | | 1.00 (0.76–1.33) | 1.00 | 0 |
| Distance to the Mexican border | | 0.86 (0.63–1.17) | 1.00 | 0 |
| Earlier emigration (not read) | | 1.57 (1.07–2.29) | 0.26 | 0.58 |

- **The association differs most between departments for Mayan language, education and Maya identity:** letting the
  slope vary improves the score by 15.0, 12.2 and 10.1 units. For the other conditions the gain is 4.0 or less.
- **The two zeros are the best answers, not a lost variance,** but a spread of 0.3 is not ruled out. Both starts end there, and holding the spread at 0.3 lowers the score by 0.5 and 0.7 units (printed by the script, not saved).
- **Earlier emigration is not read,** by the rule: it has one value per department, so its slope takes over the
  department effect, whose SD falls to 0.

## 3. The side runs

Each cell is the odds ratio with departments left out, then its Holm p.

| Condition | Main run | Without the add-back | Without unlisted households | Extended model | Bounding run (5 of 20 imputations) |
|---|---|---|---|---|---|
| Earlier emigration | 1.70 (0.96–2.99), 0.66 | 1.70 (0.97–2.99), 0.59 | 1.70 (0.96–3.02), 0.66 | 1.69 (0.97–2.96), 0.58 | 1.66 (0.97–2.83), 0.62 |
| Education | 1.35 (1.06–1.72), 0.19 | 1.34 (1.05–1.69), 0.24 | 1.36 (1.06–1.73), 0.19 | **1.48 (1.17–1.87), 0.034** | 1.32 (1.05–1.66), 0.24 |
| Farm work | 1.36 (1.07–1.71), 0.17 | 1.31 (1.05–1.65), 0.24 | 1.36 (1.07–1.72), 0.17 | 1.36 (1.08–1.71), 0.14 | 1.34 (1.07–1.68), 0.16 |
| Urban share | 0.71 (0.49–1.03), 0.66 | 0.71 (0.50–1.02), 0.59 | 0.71 (0.48–1.04), 0.68 | 0.70 (0.49–1.01), 0.54 | 0.73 (0.51–1.04), 0.71 |

- **With the model's own intervals, the same four conditions pass Holm in every run.** Those intervals assume the same association in every department, which is doubtful (`docs/checks/part4-coverage/`). So the published side-run values
  stand; what falls is the same thing as in the main run.
- **Education in the extended model is one pass in 5 runs, and it is not a new finding.** That run adjusts for adult
  schooling measured in 2018, after the emigrants had gone, and nobody had predicted the pass.
- **Services without the add-back** is no longer on the line (0.051 with the model's interval): Holm 0.62. The age index
  there includes 1 again, 1.24 (0.99–1.55).
- **People, without the add-back:** the reversal of size and children holds. Size 0.64 (0.58–0.70), 0.43 (0.37–0.50) and
  0.15 (0.11–0.20); children 1.44 (1.29–1.62) and 1.65 (1.45–1.88); ages 25–29 5.8 (3.8–8.9); 2016 against 2008 2.05
  (1.32–3.18).
- **People, the other three runs:** the same terms exclude 1 as in the main run.
- **The full side fits** agree with the published ones within 0.001 model errors, by a program that had not run on these
  cells before.

## 4. Which departments weigh most

Departments are given by rank. The published pages name departments for a similar check of the recalibration map, not
for these conditions. This is an editorial choice, not a protection.

| Condition, main run | Without the department that moves it most | Its share of the jackknife variance | The first three | Fits of 18 where it passes Holm with the model's own interval | Holm without the first |
|---|---|---|---|---|---|
| Earlier emigration | 1.70 to 1.41 | 46% | 85% | 12 | 0.083 |
| Education | 1.35 to 1.44 | 30% | 58% | 12 | 0.011 |
| Farm work | 1.36 to 1.26 | 39% | 71% | 16 | 0.053 |
| Urban share | 0.71 to 0.82 | 66% | 77% | 17 | 0.86 |

- **Four different departments** come first, one per condition. All 18 shifts are in `influencia.csv`.
- **The urban share is steady without 17 of the 18 and gone without one.** Education and earlier emigration are weaker
  in another way: each fails without any one of 6 departments.
- **No single department turns a condition round:** all 72 odds ratios stay on the same side of 1.

## Sentences to change (applied on 2026-12-26)

No verdict on any page changes. The tables may stay as they are: they are the correction's own numbers.

**`docs/results-part4.md`, section 4,** after "the smallest Holm p is 0.16.":
> A second program gives the same verdicts, with 0.17 as the smallest (`docs/checks/part4-jackknife/`). The urban share
> rests on one department: without it the odds ratio is 0.82 and does not survive even with the model's own interval;
> without any other, it does.

**`docs/results-part4.md`, section 4,** the bullet "Municipal inputs", at its end:
> The same holds without the add-back, without unlisted households and in the bounding run (5 of its 20 imputations). In
> the extended model one of the 12 survives, education (1.48, 1.17 to 1.87; Holm p = 0.034); that run adjusts for
> schooling measured after people had left, so it is not read as a finding. When the slope may differ by department,
> none of the 12 survives.

**`docs/checks/part4-robustness/README.md`, section 1,** "Leaving out departments was not done for this run. In the main
run, no input survives that." becomes:
> With departments left out, no input survives, as in the main run (`docs/checks/part4-jackknife/`).

**`docs/checks/part4-robustness/README.md`, "Not done",** "intervals leaving out departments, or by refits, for the side
runs" becomes:
> intervals by refits for the side runs (those that leave out departments are in `docs/checks/part4-jackknife/`)

**`docs/checks/part4-replication/README.md`,** "That check was not repeated here." becomes:
> That check was repeated later, with the same verdicts (`docs/checks/part4-jackknife/`).

**If the tables are ever moved to the finer search,** the digits that change in section 4 are: earlier emigration 1.70
and 0.66; education 0.19 and, with its slope, 1.03–2.16; farm work 1.36 and 0.17 and, with its slope, 1.31 (1.03–1.67);
urban share 0.66 and, with its slope, 0.79.

## 5. Part 2, asked afterwards

Rule: `RULE-part2.md`, committed before these fits (public copy condensed too). Results: `docs/results-part2.md`, "Does the urban share hang on one department?";
`part2.csv`, `part2_views.csv`, `part2.json`.

- **The same department** moves Part 2's urban share most: −0.29 becomes −0.19 (−0.34 to −0.04) and Holm p goes from 0.0005 to 0.13.
- **By the rule, "firmest" changes:** it does not pass Holm in all 18 fits. It still excludes 0 in all 18, and holds with a spatial term on both graphs.
- **A change from the rule, before any result was read:** `src/glmm.R` needed over 3 minutes a fit, so the models without a map
  were fitted by `docs/checks/interval-coverage/fitter.py`. It gives the published estimates to 3 decimals, and without that department
  the value already in `docs/checks/cluster-intervals/part2_departments.csv` (−0.189115). The spatial fits were
  run on all departments and without that one only, as the rule says.

## Method

- **Model:** Part 4's binomial logit with normal department and municipality intercepts; exact Laplace restricted
  likelihood (REML) from every cell; Newton steps for the coefficients; Nelder-Mead over the log SDs from two starts
  (`docs/checks/fit-audit/part4.py`, unchanged).
- **Intervals:** delete-one-department jackknife, t with 17 degrees of freedom; Holm over the 12 inputs. For the
  bounding run, the jackknife variance averaged over 5 imputations plus 1.2 times the variance between them (Rubin).
- **A third check, for the fit gate:** in each run, the leave-one-out fit with the smallest department SD was fitted
  again by `docs/checks/part4-replication/fitter.py` (`second.csv`). In all 9, the SDs agree within 0.0003 and the
  coefficients within 0.0004 errors.
- **The nine slopes that were not published** were fitted again by the same program: SDs within 0.001, coefficients
  within 0.0012 errors. mgcv was not run on them: each run needs 3.8 GB, over the 2 GB allowed here, so three were
  stopped after 4 minutes with nothing read.
  Where an SD is 0 its search could not close, and it now restarts until the score gains less than 0.001.
- **Files:** `run.py` (fits), `report.py` (tables), `coarse.py`, `second.py`, `rows.py` (rows for
  `scripts/fit_gate.py`); `principal.csv`, `pendientes.csv`, `laterales.csv`, `influencia.csv`, `resumen.json`,
  `coarse.json`, `second.csv`.

**For the fit gate:** 22 fits added to `docs/checks/fit-audit/fits.csv` as `P4J-...`, and this check's SDs in the rows
`P4R-sin`, `P4R-sens` and `P4R-ext`.

**Not done:** the other 15 imputations of the bounding run; slopes by department in the side runs; anything on the 4
set-aside departments. A jackknife over 18 departments is itself approximate, most of all where one department carries
most of the variance.
