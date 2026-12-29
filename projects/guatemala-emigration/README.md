# Guatemala emigration: what 2002 conditions went with leaving, 2008–2018

**Question:** which 2002 conditions of a municipality went with more emigration in 2008–2018, beyond what
earlier emigration predicts?

**Answer: knowing those conditions did not predict emigration detectably better than the department's earlier emigration alone.**

- **How sure:** not settled. With 18 departments, a real gain could be missed. In 4 more, kept as a test, one model beat earlier emigration by
  more than the bar set in advance. If no model were really better, some model would still pass that bar in 30% to 63% of groups of 4, so this
  questions the answer only weakly and names no winner. The yardstick is weak too (finding 1).
- **Firmest link:** more urban municipalities had less emigration. Only suggestive: part of it rests on one department.
- **Where:** 4.03% of households had someone who left in 2008–2018 and was still abroad in 2018, by department from 0.73% in
  Sacatepéquez to 11.28% in Huehuetenango (published municipalities of all 22).
- **Who:** men aged 15–29 left at about 0.4% a year, roughly four times the rate of women of the same age, among those
  listed by households in 18 departments. Outside sources disagree on that gap's size (finding 5).
- **Missing:** households that left entirely and people who came back, so shares are probably too low.
- **Why trust it:** rules were committed before the results they judge; exceptions are disclosed. AI read the 2002 tables from a scan; no AI reader was accurate enough
  alone, so values are checked against the report's printed totals.
  **[Review it in 5 minutes](docs/REPRODUCE.md#review-it-in-5-minutes).**

Every finding is an association between places or groups, never a cause, a fact about a person or household, or a trait of the
people who left. **Status:** results for all four parts; website not online.

## What we found

**Words:** *Test* departments: the 4 kept aside, opened once for the prediction and once for Part 4 (people). *Development*: the other 18,
on which models were built. *Points*: percentage points of the share of households with someone who left. *Holm*: corrects for testing many
conditions. *Spatial term*: lets neighbouring municipalities resemble each other. *Leaving out departments*: an interval built from the
spread of 18 refits, each without one (a jackknife). *Boosting*: many small decision trees. *Computed after*: once results were seen.

### 1. No model based on 2002 conditions predicted detectably better than earlier emigration

Each model predicted departments it had not seen ([prediction](docs/results-prediction.md)). The baseline, the department's 1992–2002 emigration
alone, missed by 3.45 points on average. The best model gained 0.32 points (95% interval −0.13 to +0.72); the rule asked for 0.5.

- **The baseline is weak too:** against one national rate it was 0.56 points better, 95% interval −0.02 to 1.11.
- **What the test could see:** it finds a real gain 4 times in 5 only from 0.70 to 1.31 points, depending on the model (computed after).
- **It is fragile** (exploratory): without one of the 18 departments, boosting, refitted, gains 0.73 points
  (0.1 to 1.2) and passes the rule. That shows too little data, not a winner.
- **The 4 test departments question it, but weakly:** there, boosting did better by 0.79 points, over the bar;
  chance alone passes it in 30% to 63% of groups of 4 ([computed after](docs/checks/committee/README.md)).
- **A municipality's own record does better** (exploratory, computed after): its share for 2002–2007 would
  miss by 2.04 points instead of 3.45. It comes from the same 2018 census, so it is not a forecast. Uneven reporting
  could explain part of the gain, roughly a fifth at the unevenness the census suggests.
- **With that record known, the 2002 conditions do add** (exploratory, computed after): a model with both does 0.64 points better than the
  record alone (0.35 to 0.94), over the bar. It is still not a forecast, and reporting that is uneven along those conditions could look the same.

### 2. The urban share is the firmest association, still only suggestive, and leans on one department

Within a department, municipalities with a 20-point higher urban share had about 20% lower odds of a household with a recent
emigrant ([Part 2](docs/results-part2.md)). When the association may differ by department, the odds are about 15% lower (1% to 27%).
**That assumes no gap between town and country in reporting:** if 20 points more urban meant 1% fewer recorded, the interval would include no
association. Two rough outside sources suggest 3% to 8%.

Four conditions passed the first rule; later checks narrow them:

| 2002 condition | Emigration was | Holm, 12 conditions, published intervals | With a spatial term | Interval, leaving out departments |
|---|---|---|---|---|
| Urban share | lower | survives | holds | excludes no association |
| Earlier emigration (between departments) | higher | survives | loses its signal | excludes no association |
| Education | higher | does not survive | holds with one of two ways to define neighbours | includes no association |
| Distance to the Mexican border | lower | does not survive | loses its signal | includes no association |

- **Not adjusted for a municipality's own past.** With its 2002–2007 record held fixed (exploratory, 2018 census),
  the urban share keeps its association (13% lower odds, 8% to 17%), the border distance halves and education changes sign.
- **What the table cannot rule out:** an unmeasured condition could explain the whole urban gap. In [simulations](docs/checks/committee/README.md)
  with two such conditions, the urban share still passed the spatial check 93% to 100% of the time; with a third, 59%. If associations differ by department, the Holm
  column reports a finding in 22% to 46% of simulations where nothing is there.
- **Destination was never asked:** the border row mixes moves to Mexico and to the United States.
- **Leaving out departments,** all four intervals widen and none survives Holm (computed after). Per 2002 resident, all four
  include no association.
- **One department carries part of it** (computed after): without it, the odds are about 13% lower (3% to 23%), not 20%, and the urban share no
  longer survives Holm (p = 0.13). It still excludes no association. Earlier emigration survives Holm in each of the 18 refits.
- **Part 4's model of people points the same way,** but on the same census, so it is not a second confirmation. The urban share passes Holm there
  only if it is the same in every department (0.71, p = 0.005; [corrected on 2026-12-26](docs/checks/part4-variance/README.md), this said p =
  0.17), which is [unlikely](docs/checks/part4-coverage/README.md). It rests on the same department
  ([check](docs/checks/part4-jackknife/README.md)).

### 3. Municipalities do not fall into stable types

No number of types passes the rule ([Part 3, municipalities](docs/results-part3-municipios.md)). Its fallback, 2 types, is unstable.

- **The gap between the two:** one had 2.1 times the other's share of households with an emigrant (95% interval 0.91 to 3.61, resampling
  departments), so the data cannot rule out no gap. Without some departments, types change: do not read its size (computed after).
- **Corrected 2026-12-26:** a better 2-type split exists (ratio 2.28, 0.98 to 3.74). It is not stable either: in 7 of 18 refits without one
  department the first is best again.
- **The gap map** flags 33 of 331 municipalities with more or less emigration than 2002 conditions predicted, about what a 90% interval flags
  by chance: "less" in 11 of Alta Verapaz's 16 (one department-wide difference, not 11 findings), "more" mostly in the western highlands (12 of 15).
- **Its model** missed calibration limits (slope 0.70, limits 0.8 to 1.2). The site hides 8 of the 33: counts too small to show.

### 4. Large households with young children had an emigrant about twice as often, but only by one way of counting

The type with the largest households had an emigrant in 7.2% of them (4.1% to 10.7% when whole departments are resampled). In all
18 development departments it was 3.83% ([Part 3, households](docs/results-part3-households.md)). It is one of 3
types; 99% of these households have 5 or more people.

- **It depends on the count:** the 7.2% counts emigrants back into their household. Without that, the type's share is 3.95%, and in
  Part 4 the size association reverses.
- **Part of the gap is size alone:** more people could leave.

### 5. Men aged 15–29 left at about 0.4% a year in 2008–2017 as households listed them, and probably more

These are people still abroad in 2018 ([Part 4](docs/results-part4.md)).

- **Fewer women than men left, by an uncertain margin** (computed after). Among people whom households listed as having left in 2008–2017
  and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model, 0.29 in the published rates. One US survey points
  to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse
  there, closest to those a household can still list (groups chosen after the figures were read). Border arrests, returns and a remittance
  survey, each taken whole, do not clearly: 0.10 to 0.31. We lean towards the US survey, a judgement: it counts people living there, while
  arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that
  left whole explain the difference. Average department: 0.25 (0.19 to 0.34). Recalibration moves 0.23 to 0.29.
  ([Sources](docs/checks/external-validation/README.md), [households](docs/checks/whole-households/README.md))
- **No 2002 condition** of the municipality survives Holm when each department is left out (computed after).
- **On the 4 test departments** the model was calibrated overall (slope 1.04, limits 0.9 to 1.1) and predicted 7.6% fewer departures than
  observed. By 5-year age band it predicted 12% to 19% fewer for men aged 15–29, and 25% to 32% fewer for women aged 15–24. Those departments'
  municipal shares had already been opened for the prediction, so they are not a fully unseen test for the municipal level (disclosed after the
  results). They were scored with the faulty fit described next; not redone.
- **A fault corrected on 2026-12-26:** the fit behind Part 4 had lost its department effect. The rates by sex and age move by
  at most 1.2%; the [municipal rows changed](docs/checks/part4-variance/README.md).
- **The published intervals of these rates are too narrow** (added 2026-12-28, computed after): in simulations they held the true rate about 70%
  to 80% of the time, not 95%, and 43% for departments like these when a few places are extreme ([check](docs/checks/rates-coverage/README.md)).
- **A rule changed after the results were seen** (Amendment 1): how the model's scores are turned into yearly rates. Both versions are published.

## How far to trust it

- **The census misses many departures.** Against US surveys, its dated records miss 37% to 57% of the matching arrivals of 2010–2018, or
  17% to 44% if emigrants with no declared year or not listed are counted. These are ranges over assumptions, not confidence intervals
  ([how](docs/checks/undercount/README.md)).
- **Exceptions to "rules first"** are disclosed where they occur; the one that changes a headline number is in finding 5.
- **All four parts were audited afterwards.** Six audit checks stay failed, five because a log is missing or proves
  nothing. Each is [listed with what may not be claimed](docs/checks/open_fails.json).
- **Made late:** three promised sensitivity runs for Part 2 and the prediction, where [the main findings held](docs/results-part2.md), and three
  last outputs. Parts 3 and 4 were not rerun.

## The AI parts, with the bars they missed

**Reading the scanned 2002 report** ([extraction](docs/results-extraction.md), [reader](docs/results-reader.md))

- **Easy cells:** on a sample whose columns already added up, the local Qwen model misread 2.8% and Claude 2.2%, against a bar of 0.5%.
- **Hard cells:** Qwen got 151 of 209 right and Claude 150 of 187.
- **So neither reads alone.** Of 21 misread cells corrected later, 15 broke a printed row total. The other 6 have no row total, and their
  errors cancelled in the column: a network trained here disagreed, and blind re-readings settled it. 3 more look wrong and are still published (no model uses them).
- **A network trained on the Mac** misread 28 of 2,500 cells (1.12%), missed its 1.0% bar and is not used.

**"Ask the study"** ([results](docs/results-agent.md)), a local model that answers from the published tables

- **One sealed run of 80 questions:** it passed three bars and missed four: exact numbers (29 of 40), right sources (35 of 45),
  wording (1 violation, none allowed) and valid answer format (75 of 80).
- **In context:** always refusing would have passed four bars. Without the 10 table look-ups, exact numbers were 19 of 30.
- **On the site,** the answers shown are recorded; there is no live demo.

## Reproduce

From this folder, with Python 3.14 (and R with `mgcv`):

```bash
python3.14 -m venv .venv && .venv/bin/pip install --require-hashes --no-deps -r requirements.txt
.venv/bin/python -m scripts.reproduce    # refits Part 2 and the prediction, about 30 minutes; prints PASS or differences
```

[REPRODUCE.md](docs/REPRODUCE.md) lists each report with its command and what came back in a clean clone, and how to build the site. Changes: [CHANGELOG](CHANGELOG.md).

**Not possible from a clone:** Part 3's household tables, Part 4 and a new count of the 2018 data need INE's public 2018 files
([where to get them](docs/REPRODUCE.md#the-2018-files-from-ine)). The readings of the scan need its page images and the models
on this Mac. The file with the test departments is not published.

## What is real and what is synthetic

- **Real:** every number in the results docs, from the INE 2002 census report and the 2018 census. Only aggregates of the 2018
  microdata leave Hugo's Mac. Published tables hide the emigrant counts of 17 small-count municipalities. **Exception:**
  the study's input files in `data/derived/` still hold 15 of those counts ([D-35 and D-40](docs/data-decisions.md)).
- **Synthetic or illustrative, not results:** the test fixtures and the examples in `contracts/examples/`.

## Sources

- INE, *Censos Nacionales XI de Población y VI de Habitación 2002*, July 2003.
- INE, *XII Censo Nacional de Población y VII de Vivienda 2018*, public microdata.
- Municipal boundaries: geoBoundaries (Runfola et al. 2020), from CONRED and OCHA, CC BY 3.0 IGO; dissolved by this study
  ([licences](data/geo/LICENSES.md)).

Cite INE for every census figure.

Copyright HMotaA. All rights reserved ([LICENSE](../../LICENSE)).
