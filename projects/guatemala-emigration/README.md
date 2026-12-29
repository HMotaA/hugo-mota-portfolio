# Guatemala emigration: what 2002 conditions went with leaving, 2008–2018

**Models using 2002 conditions did not detectably beat each department's earlier emigration, which did not detectably beat one
national rate.** Four test departments question this (finding 1).

- **Where:** 4.03% of households had someone who left in 2008–2018 and was still abroad in 2018. By department it runs from
  0.73% in Sacatepéquez to 11.28% in Huehuetenango ([table](site/public/data/tablero.json), published municipalities).
- **Who:** men aged 15–29 left at about 0.4% a year, roughly four times the rate of women of the same age among
  the people households listed, in 18 departments. That gap is probably too wide (finding 5).
- **What went with it:** more urban municipalities had less emigration, the firmest link found, still only suggestive, and part
  of it rests on one department.
- **What is missing:** households that left entirely and people who came back are not in the census, so shares are
  probably too low.
- **How it was built:** AI read the 2002 tables from a scan. No reader met its accuracy bar alone, so the values are checked
  against the report's printed totals.

Every finding is an association between places or groups, never a cause, a fact about a person or household, or a trait of the
people who left. **Status:** results for all four parts; site in progress.

## The question

**Which 2002 conditions went with more emigration in 2008–2018, beyond what earlier
emigration already predicts?**

**Words used below.** Models were built on 18 *development* departments; the 4 *test* departments were opened once
for the prediction and once for Part 4. *Points* are percentage points of the share of households with someone who left.
*Holm* corrects for testing many conditions at once. A *spatial term* lets neighbouring municipalities resemble each
other. *Leaving out departments* refits the model without each one in turn, a stricter check. *Computed after* means once
results were seen.

## What we found

### 1. No model based on 2002 conditions predicted detectably better than earlier emigration

Each model predicted departments it had not seen ([prediction](docs/results-prediction.md)). The baseline, the department's
1992–2002 emigration alone, missed by 3.45 points on average. The best model gained 0.32 points (95% interval −0.13 to
+0.72); the rule asked for 0.5.

- **The baseline is weak too:** against one national rate it was 0.56 points better, 95% interval −0.02 to 1.11.
- **What the test could see:** it finds a real gain 4 times in 5 only from 0.70 to 1.31 points, depending on the model
  (computed after). Smaller gains could be missed.
- **It is fragile** (exploratory, computed after): without one of the 18 departments, boosting, refitted, gains 0.73 points
  (0.1 to 1.2) and passes the rule. That shows too little data, not a winner, nor useless models.
- **The 4 test departments question it:** there, gradient boosting did better by 0.79 points, over the bar. By the rule set in
  advance, that names no winner.
- **A municipality's own record does better** (exploratory, computed after): its share for 2002–2007 would
  miss by 2.04 points instead of 3.45. It comes from the same 2018 census, so it is not a forecast. Uneven reporting
  could explain part of the gain, roughly a fifth at the unevenness the census suggests.

### 2. The urban share is the firmest association, still only suggestive, and leans on one department

Within a department, municipalities with a 20-point higher urban share had about 20% lower odds of a household with a recent
emigrant ([Part 2](docs/results-part2.md)). That gap is the usual spread inside a department. When the association may differ by
department, the odds are about 15% lower (1% to 27%).

Four conditions passed the first rule; later checks narrow them:

| 2002 condition | Emigration was | Holm, 12 conditions, published intervals | With a spatial term | Interval, leaving out departments |
|---|---|---|---|---|
| Urban share | lower | survives | holds | excludes no association |
| Earlier emigration (between departments) | higher | survives | loses its signal | excludes no association |
| Education | higher | does not survive | holds with one of two ways to define neighbours | includes no association |
| Distance to the Mexican border | lower | does not survive | loses its signal | includes no association |

- **The stricter check:** when each department is left out in turn, all four intervals widen and none survives Holm (computed after).
- **One department carries part of it** (computed after): without it, the odds are about 13% lower (3% to 23%), not 20%, and the
  urban share no longer survives Holm (p = 0.13). It still excludes no association, also with a spatial term. Without any other department it survives.
  Earlier emigration survives Holm without any one of the 18, but still loses its signal with a spatial term.
- **Per person:** counting emigrants per 2002 resident, all four of those intervals include no association.
- **In Part 4's model of people** the urban share points the same way. There it passes Holm only if the association is
  the same in every department (0.71, p = 0.005; [corrected on 2026-12-26](docs/checks/part4-variance/README.md), this said p = 0.17). If it may differ, as
  seems likely, it is 0.78 (0.60 to 1.02) and does not pass ([how far to trust these intervals](docs/checks/part4-coverage/README.md)).
- **There, it rests on the same department:** without it the odds ratio is 0.82 instead of 0.71 and no longer survives,
  even with the model's own interval ([check](docs/checks/part4-jackknife/README.md)).

### 3. Municipalities do not fall into stable types

No number of types passes the rule ([Part 3, municipalities](docs/results-part3-municipios.md)). Its fallback, 2 types, is
reported as unstable.

- **The gap between the two:** one had 2.1 times the other's share of households with an emigrant. When whole departments are
  resampled, the 95% interval is 0.91 to 3.61, so the data cannot rule out no gap. The 65 test municipalities point the same way.
- **Corrected on 2026-12-26:** a better 2-type split is even less stable (ratio 2.28, 0.98 to 3.74). The conclusion is the same.
- **The gap map** flags 33 of 331 municipalities with more or less emigration than their 2002 conditions predicted, about as many as
  a 90% interval flags by chance; what stands out is where they cluster. It flags "less" in
  11 of Alta Verapaz's 16 municipalities, and "more" mostly in the western highlands (12 of 15).
- **Reading the map:** Alta Verapaz's 11 are one department-wide difference, not 11 findings. The model behind the map missed
  its calibration limits (slope 0.70, limits 0.8 to 1.2). The site's map hides 8 of the 33, whose counts are too small to publish.

### 4. Large households with young children had an emigrant about twice as often, but only by one way of counting

The type with the largest households had an emigrant in 7.2% of them (4.1% to 10.7% when whole departments are resampled). In all
18 development departments it was 3.83% ([Part 3, households](docs/results-part3-households.md)). It is one of 3
types: 99% of its households have 5 or more people, and 75% have 3 or more children under 10.

- **It depends on the count:** the 7.2% counts emigrants back into their household. Without that, the type's share is 3.95%, and in
  Part 4 the size association reverses.
- **Part of the gap is size alone:** more people could leave.
- **The 4.03% above** is for the published municipalities of all 22 departments.

### 5. Men aged 15–29 left at about 0.4% a year in 2008–2017, and were still abroad in 2018

Among the people households listed, women of the same age left at roughly a quarter of that rate, in the 18 development departments ([Part 4](docs/results-part4.md)).

- **Fewer women than men left, by an uncertain margin** (added 2026-12-26, computed after). Among the people households listed, other listed traits equal, women's odds of leaving were 0.23 times men's (0.17 to 0.31) across
  the 18 departments pooled, and 0.25 times (0.19 to 0.34) in the average department. That gap is probably too wide: outside sources
  suggest roughly 0.3 to 0.7, a sensitivity range, not a confidence interval. Households that left whole may explain part of this, but probably not all. Women whom households did not list, and men whom the US survey missed, may also matter.
  The 0.23 holds when each department is left out in turn ([outside sources](docs/checks/external-validation/README.md), [households that left whole](docs/checks/whole-households/README.md)).
- **No 2002 condition** of the municipality survives Holm when each department is left out (computed after).
- **On the 4 test departments** the model was calibrated as a whole (slope 1.04, limits 0.9 to 1.1 in this part) and predicted
  7.6% fewer departures than observed. By 5-year age band it predicted 12% to 19% fewer for men aged 15–29, and 25% to 32%
  fewer for women aged 15–24. Those departments' municipal shares had already been opened for the prediction, so they
  are not a clean holdout for the municipal level (disclosed after the results). They were scored with the faulty fit
  described next, and that was not redone.
- **A fault corrected on 2026-12-26:** the fit behind Part 4 had lost its department effect. The rates by sex and age move by
  at most 1.2%; the [municipal rows changed](docs/checks/part4-variance/README.md).
- **Amendment 1,** made after the results were seen, changed how scores become rates. Both versions are published.

## How far to trust it

- **The census misses many departures.** Set against US survey data, its dated records miss 37% to 57% of the matching arrivals
  of 2010–2018, or 17% to 44% if emigrants with no declared year or not listed are counted. These are ranges over assumptions, not confidence intervals
  ([how](docs/checks/undercount/README.md)).
- **Rules were committed before the results they judge.** The exceptions are disclosed where they occur; the one that changes a
  headline number is in finding 5.
- **All four parts were audited afterwards.** Six audit checks stay failed, five because a log is missing or proves
  nothing. Each is [listed with what may not be claimed](docs/checks/open_fails.json).
- **Promised runs made late:** three sensitivity runs for Part 2 and the prediction, where
  [the main findings held](docs/results-part2.md), and three last outputs on 2026-12-26. Parts 3 and 4 were not rerun.

## The AI parts, with the bars they missed

**Reading the scanned 2002 report** ([extraction](docs/results-extraction.md), [reader](docs/results-reader.md))

- **Easy cells:** on a sample whose columns already added up, the local Qwen model misread 2.8% and Claude 2.2%, against a
  bar of 0.5%.
- **Hard cells:** Qwen got 151 of 209 right and Claude 150 of 187.
- **So neither reads alone.** The printed totals can't catch misreads that cancel: 15 such cells were corrected, and 9 more look
  wrong and are still published (no model uses them).
- **A network trained on the Mac** misread 28 of 2,500 cells (1.12%) and missed its 1.0% bar, so it is not used.

**"Ask the study"** ([results](docs/results-agent.md)), a local model that answers from the published tables

- **One sealed run of 80 questions:** it passed three bars and missed four: exact numbers (29 of 40), right sources (35 of 45),
  wording (1 violation, none allowed) and valid answer format (75 of 80).
- **In context:** always refusing would have passed four bars. Without the 10 table look-ups, exact
  numbers were 19 of 30.
- **On the site:** 12 recorded answers, chosen from the 60 of 80 that passed every automatic check. There is no live demo.

## Reproduce

From a clone, in this folder, with Python 3.14 (and R with `mgcv` for the second command):

```bash
python3.14 -m venv .venv && .venv/bin/pip install --require-hashes --no-deps -r requirements.txt
.venv/bin/python -m scripts.reproduce    # refits Part 2 and the prediction, about 30 minutes; prints PASS or every difference
```

More commands, a 5-minute review path and a file map: [REPRODUCE.md](docs/REPRODUCE.md). Every change: [CHANGELOG](CHANGELOG.md).

**Not possible from a clone:** Part 3's household tables, Part 4 and a new count of the 2018 data need INE's public 2018 files, which
are not kept here ([where to get them](docs/REPRODUCE.md#the-2018-files-from-ine)). The readings of the scan need its page images and the models on this Mac. The step-9 test departments
stay in one sealed file.

## What is real and what is synthetic

- **Real:** every number in the results docs, from the INE 2002 census report and the 2018 census. Only aggregates of the 2018
  microdata leave Hugo's Mac. Published tables hide the emigrant counts of 17 small-count municipalities. **Exception:**
  the study's input files in `data/derived/` still hold 15 of those counts (D-35, D-40).
- **Synthetic:** the test fixtures. No test reads a 2018 record.
- **Illustrative:** the examples in `contracts/examples/`; their values are not results.

## Sources

- INE Guatemala, *Censos Nacionales XI de Población y VI de Habitación 2002: Características de la población y de
  los locales de habitación censados*, July 2003 (with UNFPA).
- INE Guatemala, *XII Censo Nacional de Población y VII de Vivienda 2018*, public microdata. No record-level data is in this repository.
- Municipal boundaries: geoBoundaries (Runfola et al. 2020), from CONRED and OCHA, CC BY 3.0 IGO; dissolved by this
  study ([licences](data/geo/LICENSES.md)).

Cite INE for every census figure.

Copyright HMotaA. All rights reserved (see the repository [LICENSE](../../LICENSE)).
