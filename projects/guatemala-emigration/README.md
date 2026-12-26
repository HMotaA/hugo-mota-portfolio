# Guatemala emigration: what 2002 conditions went with leaving, 2008–2018

**Status: results for all four parts; the site is in progress.** Rules were committed before the results
they judge. The exceptions are disclosed where they occur, and the one that changes a headline number is in finding 5.
The results of the four parts were audited afterwards. Three sensitivity runs that the plan had promised were then
run for Part 2 and the prediction, and [their main findings held under those three changes to the data](docs/results-part2.md); Parts 3 and 4 were not rerun. The last three outputs that
the plan promised were made on 2026-12-26. Six audit checks stay failed, five of them because a log
is missing or proves nothing; each is [listed with what may not be claimed](docs/checks/open_fails.json).

## The question

Guatemala's 2018 census lists, for each household, the members who left the country and the year they left. The
2002 census describes every municipality before that wave: services, housing, schooling, farm work, language,
distance to the border. **Which 2002 conditions went with more emigration in 2008–2018, beyond what earlier
emigration already predicts?**

These are municipal patterns, not facts about any person or household. Findings 4 and 5 describe groups of households and of
people.

**Words used below.** The 22 departments were split in two: models were built on 18 *development* departments, then checked on
4 *test* departments, opened once for the prediction and once for Part 4. *Holm* is a correction for testing many coefficients at once. A *spatial term* lets
neighbouring municipalities resemble each other.

## What we found

1. **No model based on 2002 conditions predicted detectably better than the department's earlier emigration** ([prediction](docs/results-prediction.md)). Predicting
   a held-out department, no richer model beat the baseline that uses only the department's 1992–2002 emigration.
   The best gain was 0.32 points of mean absolute error, where the baseline's was 3.45. Earlier emigration itself did not detectably beat one national
   rate (0.56 points better, 95% interval −0.02 to 1.11). But with 18 departments a gain had to be at
   least 0.70 to 1.31 points, depending on the model, to be found 4 times in 5 (computed after), so this reads "not detectable here", not "the richer models do not help".
   On the 4 test departments, opened once, gradient boosting did better by 0.79 points, over the 0.5-point bar, so by the
   rule set in advance they question this finding without naming a winner. **A municipality's own later record does better**
   (exploratory, computed after): its share of households with someone who left in 2002–2007 would miss by 2.04 points instead of 3.45. It is newer, more local and from the same
   2018 census, so it is not a forecast, and uneven reporting could explain part of the gain, roughly a fifth at the unevenness the
   census suggests.
2. **The urban share is the firmest association, and still only suggestive** ([Part 2](docs/results-part2.md)).
   Within the same department, municipalities with a 20-point higher urban share, the usual spread inside a
   department, had about 20% lower odds of a household with a recent emigrant in the model set in advance, and about 15% lower (1% to 27%) when the association may differ by department. Three other conditions passed the first
   rule: education, the distance to the Mexican border and earlier emigration. Education and the border distance do not survive a Holm
   adjustment across the 12 coefficients; education's interval reaches 0 when a spatial term links each
   municipality to its 5 nearest neighbours; the border
   distance and earlier emigration lose their signal once a spatial term is added. When each department is left out
   in turn, all four intervals widen and none survives Holm. Those of the urban share and earlier emigration still exclude no association (computed after), but not when emigrants are counted per person
   of 2002. In Part 4's model of people the urban share points the same way. There it survives Holm with the model's own interval (p = 0.005; corrected on 2026-12-26, this said p = 0.17), but
   not when each department is left out in turn ([what was wrong and what changed](docs/checks/part4-variance/README.md)).
3. **Municipalities do not fall into stable types** ([Part 3, municipalities](docs/results-part3-municipios.md)).
   No number of types passes the rule; the 2-type fallback is reported as unstable. One of its two types had 2.1 times
   the other's share of households with an emigrant, but when whole departments are resampled the 95% interval of that
   ratio runs from 0.91 to 3.61, so the data cannot rule out no gap. A better 2-type split was found later (corrected 2026-12-26; ratio 2.28, 0.98 to 3.74): it is even less stable, and the conclusion is the same. The 65 test
   municipalities point the same way. The gap map flags 33 of 331
   municipalities as having more or less emigration than their 2002 conditions predicted: less in 11 of Alta
   Verapaz's 16 municipalities, more in the western highlands (12 of the 15 flagged "more"). The site's map hides 8
   of the 33, whose counts are too small to publish. Alta Verapaz's 11 are one department-wide difference, not 11 findings,
   and the model behind the map missed its calibration limits (slope 0.70, limits 0.8 to 1.2).
4. **Large households with young children had an emigrant about twice as often, but only when emigrants are counted back
   into their household: 7.2% with them, 3.95% without, 3.83% overall**
   ([Part 3, households](docs/results-part3-households.md)). Of 3 household types, the one with the most people per household (99% have 5 or
   more people, 75% have 3 or more children under 10) had an emigrant who left in 2008–2018 in 7.2% of households (4.1%
   to 10.7% when whole departments are resampled), against 3.83% in all 18 development departments. The site's 4.03% is
   for the published municipalities of all 22 departments. Part of that gap is size alone: a bigger household
   has more people who could leave. It also depends on counting emigrants back into their household: without
   adding them back, the type's share is 3.95%, and in Part 4 the size association reverses.
5. **Men aged 15–29 in 2008–2017 left at about 0.4% a year, and were still abroad in 2018** ([Part 4](docs/results-part4.md)),
   roughly four times the rate of women of the same age. On the 4 locked departments the model was calibrated
   as a whole
   (slope 1.04, limits 0.9 to 1.1 in this part) and predicted 7.6% fewer departures than observed; by 5-year age band it predicted 12% to 19% fewer for men aged 15–29
   and 25% to 32% fewer for women aged 15–24. Those departments' municipal shares had already
   been opened for the prediction, so they are not a clean holdout for the municipal level (disclosed after the results).
   The gap between men and women holds when each department is left out in turn: women's odds of leaving were 0.23 times men's
   (0.17 to 0.31), other listed traits equal. No 2002 condition of the municipality survives that check in Part 4 either (computed after).
   **A fault corrected on 2026-12-26:** the fit behind Part 4 had lost its department effect. The rates by sex and age move by at most 1.2%; the municipal rows changed
   ([what changed](docs/checks/part4-variance/README.md)).
   **Not a rule set in advance:** the map that turns the model's scores into these rates was changed after the
   results were seen (Amendment 1). Both versions are published side by side.

Every finding is an association at the municipal or group level, never a cause and never a trait of the people who
left. Households that left entirely and people who came back are not in the census, so every share is a lower bound.
Set against US survey data, the dated census records miss 37% to 57% of the matching arrivals of 2010–2018, or 17% to 44% if
emigrants with no declared year or not listed are counted. These are ranges over assumptions, not confidence intervals ([how](docs/checks/undercount/README.md)).

## The AI parts, with the bars they missed

- **Reading the scanned 2002 report** ([extraction](docs/results-extraction.md), [reader](docs/results-reader.md)). On a
  sample of cells whose columns already added up, the local Qwen model misread 2.8% and Claude 2.2%, against a bar of 0.5%;
  on hard cells Qwen got 151 of 209 right and Claude 150 of 187. So neither reads alone: published values are checked against
  the report's own printed totals. Totals can't catch misreads that cancel: 15 such cells were corrected, and 9 more look
  wrong and are still published (no model uses them). A network trained on the
  Mac misread 28 of 2,500 cells (1.12%) and missed its 1.0% bar, so it is not used.
- **"Ask the study"** ([results](docs/results-agent.md)), a local model that answers from the published tables. In its
  one sealed run of 80 questions it passed three bars and missed four: exact numbers (29 of 40), right sources (35 of
  45), wording (1 violation, none allowed) and valid answer format (75 of 80). A program that refused every question would have
  passed four. Without the 10 table look-ups, exact numbers were 19 of 30. The site shows 12 recorded answers, chosen from the 60
  of 80 that passed every automatic check. There is no live demo.

## Review it in 5 minutes

1. **The prediction answer** and what the design could detect:
   [results-prediction.md](docs/results-prediction.md), "Answer" and the last section.
2. **The audit card** that turned several first readings into flags and fixes:
   [ds-audit-parts1-3.md](docs/ds-audit-parts1-3.md) (also [Part 3 households](docs/ds-audit-part3-households.md)
   and [Part 4](docs/ds-audit-part4.md)).
3. **A rule written before its result,** then the result: [rule-step9.md](docs/rule-step9.md), then "Step 9" in
   the prediction results.
4. **The build log:** [briefs/LOG.md](briefs/LOG.md), every coding brief a local model was given, whether its first
   run was accepted, and the root cause of each failure.

## What is here

| Path | What |
|---|---|
| [`docs/plan-emigration-drivers.md`](docs/plan-emigration-drivers.md) | The approved plan: four parts, the models and the rules that pick between them |
| `docs/prereg-*.md`, `docs/rule-*.md`, `docs/design-part*.md` | The rules, each committed before its result |
| `docs/results-*.md` | The results: [prediction](docs/results-prediction.md), [Part 2](docs/results-part2.md), [Part 3 municipalities](docs/results-part3-municipios.md), [Part 3 households](docs/results-part3-households.md), [Part 4](docs/results-part4.md) |
| `docs/ds-audit-*.md` | The audit cards, one row per check with its evidence |
| [`docs/data-decisions.md`](docs/data-decisions.md) | Every data decision with the number behind it |
| [`data/ine2002/`](data/ine2002/) | The 2002 report's annex tables, extracted from a scan and checked against its own printed totals |
| [`data/crosswalk/`](data/crosswalk/) | The 2018 → 2002 municipality crosswalk |
| `reports/` | The aggregate tables every number comes from |
| [`CHANGELOG.md`](CHANGELOG.md) | Every change, newest first |

## Run it

From this folder, on a Mac with the study's Python (`/opt/anaconda3`) and the project's `.venv`:

- `make help` lists every target. `make test` runs the tests; `make lint` runs ruff and the code-audit ratchet.
- `bash ../../../studio/skills/judge-review/scripts/gate.sh` runs every check in `.gates` before a push
  (the script is in a private repository, so this one does not work from a clone).
- `scripts/fit_gate.py`, one of those checks, stops a push when a model's variance was not read, is near 0 with no second
  method behind it, or has a better answer than the published one. New fits call `src/variance_check.R`.
- `make paths` finds the raw files on this Mac. Each results doc names the code that produced its numbers.

Without R or the 2018 microdata (Linux CI, for example), the tests that need them skip and say why.

## Reproduce

From a clone, in this folder, with Python 3.14 (and R with `mgcv` for step 2):

1. `python3.14 -m venv .venv && .venv/bin/pip install --require-hashes --no-deps -r requirements.txt` installs the
   packages the study ran on.
2. `.venv/bin/python -m scripts.reproduce` refits the models of Part 2 and the prediction step from
   `data/derived/dataset_dev.csv` in about 30 minutes, and compares them with the published tables. It prints PASS or
   every difference. The Gaussian process may differ by up to 0.02, because its fit depends on the linear algebra library.
3. `.venv/bin/python -m src.site_export . <an existing folder>` rebuilds the site's data files; they should equal
   `site/public/data/`.
4. `.venv/bin/python -m src.suppress config/suppression_families.json . audit.json` checks that no published table lets
   a hidden count be worked out.

**Not possible from a clone:** Part 3's household tables and Part 4 need INE's 2018 household and emigrant files, which
are not kept here. The readings of the scan need its page images and the models on this Mac. The step-9 test departments
stay in one sealed file.

## What is real and what is synthetic

- **Real:** every number in the results docs, from the INE 2002 census report and the 2018 census. The 2018
  microdata stays on Hugo's Mac; only aggregates leave it. Published tables hide the emigrant counts of 17 small-count municipalities. **Exception:**
  the study's input files in `data/derived/` still hold 15 of those counts (D-35, D-40).
- **Synthetic:** the test fixtures. No test reads a 2018 record.
- **Illustrative:** the examples in `contracts/examples/`; their values are not results.

## Sources

- INE Guatemala, *Censos Nacionales XI de Población y VI de Habitación 2002: Características de la población y de
  los locales de habitación censados*, July 2003 (with UNFPA).
- INE Guatemala, *XII Censo Nacional de Población y VII de Vivienda 2018*, public microdata. Only aggregates derived
  from it are kept here; no record-level data is in this repository.
- Municipal boundaries: geoBoundaries (Runfola et al. 2020), from CONRED and OCHA, CC BY 3.0 IGO; dissolved to 2002
  municipalities and to departments by this study. Border with Mexico: made with Natural Earth. Details in
  [`data/geo/LICENSES.md`](data/geo/LICENSES.md).

Cite INE as the source of every census figure.

Copyright HMotaA. All rights reserved (see the repository [LICENSE](../../LICENSE)).
