# Guatemala emigration: what 2002 conditions went with leaving, 2008–2018

**Question:** which 2002 conditions of a municipality went with more emigration in 2008–2018, beyond what
earlier emigration predicts?

**Answer: no condition is firmly established. More urban municipalities had less emigration, but that link is only suggestive: part of it rests on one department. None of the study's main models
predicted detectably better than earlier emigration, itself a weak guide.**

- **How sure:** not settled. With 18 departments, a real gain could be missed. In 4 test departments one model passed the bar set in advance, but that can be chance: we took every possible
  group of 4 from the other 18 departments, with the models' own gain taken away in several ways, and some model still passed in 30% to 63% of those groups. So it is weak evidence. The yardstick is weak too: a municipality's own
  2002–2007 record does better (exploratory, finding 1).
- **Where:** of households still in Guatemala in 2018, 4.03% had someone who left in 2008–2018 and was still abroad: a share of households, not people.
  By department: 0.73% in Sacatepéquez to 11.28% in Huehuetenango (published municipalities of all 22). Households listed 180,356
  people who left in those years, and 12,368 with no year; probably an undercount. Destination was never asked.
- **Who:** in 18 departments, households listed men aged 15–29 as leaving at about 0.4% a year, roughly four times the rate of women of the same age. One US survey points to a narrower gap, returns from the United States to a wider one (finding 5).
- **Missing:** households that left entirely and emigrants nobody listed, so shares are probably too low. People who came back are not counted. Set against one US survey, the census
  misses 17% to 57% of Guatemalans who arrived in the United States in 2010–2018 and still lived there, depending on assumptions; this is not about
  all emigrants.
- **Why trust it:** the study has four parts (prediction, 2002 conditions, types, and people). The rules of each were committed before the results they judge; exceptions are disclosed. For 11 later checks (26 to 29 December)
  and those since then, the public history cannot show that order ([why](CHANGELOG.md#2026-12-27-about-this-days-history)). Text recognition (OCR) and AI models read the scanned 2002 tables; no reader was accurate enough
  alone, so values are checked against printed totals.
  **[Review it in 5 minutes](docs/REPRODUCE.md#review-it-in-5-minutes).**

Findings are associations between places or groups, never causes or facts about a person or household. Of those who left, only sex, age and year are known: a place's conditions are not their traits. **Status:** results for all four parts; website not online.

By Hugo Mota, Senior Product Manager. Qwen, a local AI model, wrote most of the main code until 26 December 2026. Claude Code, another AI, wrote
the plans and tests, judged every Qwen result, and has written all new code since ([how](docs/how-the-coder-was-judged.md)).

## What we found

**Words:** *Parts*: 1, prediction (finding 1); 2, conditions (2); 3, types (3, 4); 4, people (5). *Test* departments: the 4 kept aside, opened once for the prediction and once for Part 4. *Development*: the other 18, used to build models. *Points*: percentage points of households with someone who left. *Holm*: corrects for many tests. *Spatial term*: lets neighbours resemble each other. *Leaving out departments*: an interval from 18 refits, each without one (a jackknife). *Boosting*: many small decision trees. *Computed after*: once results were seen.

### 1. None of the study's main models predicted detectably better than earlier emigration

Each model used 2002 conditions to predict unseen departments ([prediction](docs/results-prediction.md)). The baseline, the department's 1992–2002 emigration alone, missed by 3.45 points on average. The best model gained 0.32 points (95% interval −0.13 to +0.72); the rule asked for 0.5. With all 18 departments, no later model built on the same 2002 conditions passed the 0.5-point rule for this outcome (the best gained about 0.5, with an interval that includes zero); one passes when either of two departments is left out ([exploratory](docs/checks/finding3/README.md)). For another, an average, half the earlier-emigration baseline and half the mean of the four main models, the interval is above zero, but not after adjusting for the number of tries.

- **The baseline is weak too:** against one national rate it was 0.56 points better, 95% interval −0.02 to 1.11.
- **What the test could see:** it finds a real gain 4 times in 5 only from 0.70 to 1.31 points, depending on the model (computed after; the low end is optimistic).
  In [simulations](docs/checks/design-power/README.md), if conditions act in a simple, straight-line way (computed after), a gain of 1.5 points would probably have been found and one of half a point
  in roughly 3 to 4 of 10 cases; for 1 point the answer runs from under half to nearly always, depending on assumptions. So the result argues against a large, simple gain, not against a small one, nor against one that comes only from conditions in combination (there, 1 point would be found in roughly 1 to 4 of 10 cases).
- **It is fragile** (exploratory): without one of the 18 departments, boosting, refitted, gains 0.73 points
  (0.1 to 1.2) and passes the rule. That shows too little data, not a winner.
- **The 4 test departments question it, but weakly:** there, boosting gained 0.79 points, over the bar. By chance alone, some model passes it in 30% to 63% of groups of 4 development departments, and boosting itself in 14% to 25% ([computed after](docs/checks/committee/README.md)).
- **A municipality's own record does better** (exploratory, computed after; not a forecast): its share for 2002–2007 would
  miss by 2.04 points instead of 3.45. Uneven reporting could explain part of it, roughly a fifth at the unevenness the census suggests.
- **With that record known, the 2002 conditions do add** (same limits): a model with both does 0.64 points better than the
  record alone (0.35 to 0.94), over the bar. Reporting uneven along those conditions could look the same.

### 2. The urban share is the firmest association, still only suggestive, and leans on one department

Within a department, a 20-point higher urban share went with about 20% lower odds of a household with a recent emigrant ([Part 2](docs/results-part2.md)). When the association may differ by department, the odds are about 15% lower (1% to 27%).
That interval's end near 0 is not firm: with 135 [planted misreads](docs/checks/misread-stress/README.md) it includes 0 in 50 of 600 sets. By the pre-registered rule, the finding changed in none.
**That assumes equal reporting in town and country:** if 20 points more urban meant 1% fewer recorded, the interval would reach
"no association". Two rough outside sources suggest 3% to 8%.

Four conditions passed the first rule; later checks narrow them:

| 2002 condition | Emigration was | Holm, 12 conditions, published intervals | With a spatial term | Interval excludes "no association" with each department left out? |
|---|---|---|---|---|
| Urban share | lower | survives | holds | yes |
| Earlier emigration (between departments) | higher | survives | loses its signal | yes |
| Education | higher | does not survive | holds with one of two ways to define neighbours | no |
| Distance to the Mexican border | lower | does not survive | loses its signal | no |

- **Not adjusted for a municipality's own past.** With its 2002–2007 record held fixed (exploratory, 2018 census),
  the urban share keeps its association (20 points more urban: 13% lower odds, 8% to 17%), the border distance halves and education changes sign.
- **What the table cannot rule out:** an unmeasured condition could explain the whole urban gap. In [simulations](docs/checks/committee/README.md)
  with two such conditions, the urban share still passed the spatial check, with neighbours drawn in two ways, 91% to 100% of the time; with a third, 59% with the first way. If associations differ by department, or neighbours are alike, the Holm
  column, built on the published intervals, reports a finding in 22% to 46% of simulations where the average association is zero; [the rate depends on the spread assumed and on how alike neighbours are](docs/checks/holm-spread/README.md).
- **The border row** cannot separate moves to Mexico from moves to the United States.
- **Leaving out departments,** all intervals widen and none survives Holm with them (computed after). "Survives" in the table is with the narrower, published intervals. Per 2002 resident, none has a clear direction.
- **Allowing for alike neighbours, no condition passes Holm** (added 2026-12-31, exploratory, computed after, [check](docs/checks/neighbour-intervals/README.md)). The urban share's interval excludes 0 with all three kinds
  of neighbours tried, narrowly; earlier emigration and the border distance include 0; education and the distance to the capital each exclude 0 with one kind only. In simulations these intervals
  hold only in part when neighbours are alike in ways they do not assume. The range to use stays the 1% to 27% above.
- **One department carries part of it** (computed after). This page does not name it, so as not to single out a place. Without it, the odds are about 13% lower (3% to 23%), not 20%, and the urban share no
  longer survives Holm with the published intervals (p = 0.13). With the same intervals, earlier emigration passes Holm in each of the 18 refits.
- **Part 4's model of people points the same way,** but on the same census, so it is not a second confirmation. The urban share passes Holm there
  only if it is the same in every department (0.71, p = 0.005; [corrected on 2026-12-26](docs/checks/part4-variance/README.md), this said p =
  0.17), which is [unlikely](docs/checks/part4-coverage/README.md). It rests on the [same department](docs/checks/part4-jackknife/README.md).

### 3. Municipalities do not fall into stable types

No number of types passes the rule; its fallback, 2 types, is unstable ([Part 3](docs/results-part3-municipios.md)).

- **The gap between the two:** one had 2.1 times the other's share of households with an emigrant (95% interval 0.91 to 3.61, resampling
  departments), so there may be no gap. Without some departments, types change: do not read its size (computed after).
- **Corrected 2026-12-26:** a better 2-type split exists (ratio 2.28, 0.98 to 3.74). It is not stable either: in 7 of 18 refits without one
  department the first is best again.
- **The gap map** flags 33 of the 331 municipalities of 2002 with more or less emigration than 2002 conditions predicted, about what a 90% interval flags
  by chance: "less" in 11 of Alta Verapaz's 16 (one department-wide difference, not 11 findings), "more" mostly in the western highlands.
- **Its model** missed calibration limits (slope 0.70, limits 0.8 to 1.2). That reading stays the answer. With the map's neighbours drawn again
  ([computed after](docs/checks/fold-graph/README.md)) the model is calibrated in 4 of 4 runs and still beats the baseline in none (main run: 0.20 points, −0.13 to 0.52). The new slope is loosely known (0.87, 0.25 to 1.28), and the runs share most of their data, so this is close to one result. The new graph's advantage over the published one comes from one fold; over the others together it is slightly worse. The study's own record from before any prediction ([D-20](docs/data-decisions.md)) points to the published reading, though the rule does not say it. The site hides 8 of the 33 (small counts).

### 4. Household size gives no firm answer: it changes with the way of counting

The type with the largest households, one of 3, had an emigrant in 7.2% of them (4.1% to 10.7%, resampling departments), against
3.83% in all 18 development departments ([Part 3, households](docs/results-part3-households.md)). 99% of them have 5 or more people.

- **It depends on the count:** the 7.2% counts emigrants back into their household. Without that, the type's share is 3.95%, and in
  Part 4 the size association reverses.
- **Part of the gap is size alone:** more people could leave.

### 5. Men aged 15–29 left at about 0.4% a year in 2008–2017 as households listed them, and probably more

People still abroad in 2018 ([Part 4](docs/results-part4.md)).

- **Fewer women than men left, by an uncertain margin** (computed after). Among people whom households listed as having left and still being
  abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model (2008–2018). Outside sources, which do not count the same people, give 0.10 to 0.59: a wider gap or a
  narrower one. We lean towards the US survey, which gives a narrower gap (0.45 or 0.59; groups chosen after the figures were read), a judgement. But in the US survey of 2018, Guatemalans aged 10–59 who had entered since 2008 and lived without a spouse, partner, parent or child give about 0.25, close to the census (exploratory, one survey year; living so may itself select men). We cannot tell whether
  households that left whole explain the difference. These are odds, not shares: women were
  20.7% of listed emigrants aged 10–59 (2008–2017). Recalibration moves 0.23 to 0.29. ([Sources](docs/checks/external-validation/README.md), [households](docs/checks/whole-households/README.md))
- **Households in the census of 2002 reported a larger share of women** (added 2026-12-30, after the results, from outside sources; no result changes): 42.6% of the 276,215 emigrants reported,
  against 21.5% of the 150,278 in our 2018 tables (18 departments, left in 2008–2018; UNDP gives 22.5% for all 22,
  2002–2018). The two forms ask different questions, so the shares cannot be subtracted. Four readings, which can combine, are open and we choose none:
  emigration became more male; the 2018 form missed more women than the 2002 form; the forms counted different people ("permanently" may exclude temporary
  workers); or the 2002 split by sex may be wrong. ([Both questions](docs/checks/external-validation/README.md#the-census-of-2002))
- **No 2002 condition** of the municipality survives Holm in the main model when each department is left out (computed after). In one of four side runs education does; it is not read as a finding.
- **On the 4 test departments** the model was calibrated overall (slope 1.04, limits 0.9 to 1.1) and predicted 7.6% fewer departures than
  observed. By 5-year age band it predicted 12% to 19% fewer for men aged 15–29, and 25% to 32% fewer for women aged 15–24. Their municipal shares had already been opened for the prediction, so they are not a fully unseen test (disclosed after the results). They were scored with the faulty fit below; not redone.
- **A fault corrected on 2026-12-26:** Part 4's fit had lost its department effect. Rates by sex and age move at most 1.2%; the [municipal rows changed](docs/checks/part4-variance/README.md).
- **These rates' published intervals are too narrow** (computed after): in simulations they held the true rate about 68%
  to 82% of the time, not 95%, and 43% for departments like these with a few extreme places ([check](docs/checks/rates-coverage/README.md)).
- **A rule changed after the results were seen** (Amendment 1): how model scores become yearly rates. Both versions are published.

## How far to trust it

- **The census misses many departures.** Against one US survey, its dated records miss 37% to 57% of the matching arrivals of 2010–2018, or
  17% to 44% if emigrants with no declared year or not listed are counted. These are ranges over assumptions, not confidence intervals
  ([how](docs/checks/undercount/README.md)).
- **Exceptions to "rules first"** are disclosed in place; the one that changes a headline number is in finding 5.
- **All four parts were audited afterwards.** Six checks stay failed, five because a log is missing or proves
  nothing ([list, with what may not be claimed](docs/checks/open_fails.json)).
- **Made late:** three promised sensitivity runs for Part 2 and the prediction, where [the main findings held](docs/results-part2.md), and three
  last outputs. Parts 3 and 4 were not rerun.

## The AI parts, with the bars they missed

**Reading the scanned 2002 report** ([extraction](docs/results-extraction.md), [reader](docs/results-reader.md))

- **Easy cells** (a sample whose columns already added up): Qwen misread 2.8% and Claude 2.2%, against a bar of 0.5%.
- **Hard cells:** Qwen got 151 of 209 right and Claude 150 of 187.
- **So neither reads alone.** Of 21 misread cells corrected later, 15 broke a printed row total. The other 6 have no row total and cancelled in the column: a network trained here disagreed, and blind re-readings settled it. 3 more look wrong and stay published (in a test department; no model uses them).
- **Then read again.** Claude agents read blind 15,425 of the 15,428 municipal values used for the 18 development departments
  ([re-read](docs/checks/reread/README.md)); the inputs of the 4 test departments were not part of it. None was found wrong, 2 could not be read,
  3 were not opened, and all 448 planted errors were caught. Of the 45,146 other published values of those departments, which no emigration model uses, 45,131 were read too: none wrong, 53 unsettled, most on one blurred page. All readers are of one model family: a shared misread would not show.
- **A network trained on the Mac** misread 28 of 2,500 cells (1.12%) against a bar of 1.0%, so it is only a second opinion on those 6. Of the hard cells it got 133 of 209 right.

**"Ask the study"** ([results](docs/results-agent.md)), a local model answering from the published tables

- **One sealed run of 80 questions:** it passed three bars and missed four: exact numbers (29 of 40), right sources (35 of 45),
  wording (1 violation, none allowed) and valid answer format (75 of 80). A program fault may explain some of those 5.
- **In context:** always refusing would have passed four bars. Without the 10 table look-ups, exact numbers were 19 of 30.
- **On the site,** answers are recorded, not live.

## Reproduce

From this folder, with Python 3.14 (and R with `mgcv`):

```bash
python3.14 -m venv .venv && .venv/bin/pip install --require-hashes --no-deps -r requirements.txt
.venv/bin/python -m scripts.reproduce    # refits Part 2 and the prediction; prints PASS or differences
# about 30 minutes with 9 processes, over an hour with 3 (scripts.reproduce 3)
```

[REPRODUCE.md](docs/REPRODUCE.md): every report's command, and the site. [CHANGELOG](CHANGELOG.md).

**Not possible from a clone:** Part 3's household tables, Part 4 and a new count of the 2018 data need
[INE's public 2018 files](docs/REPRODUCE.md#the-2018-files-from-ine). Reading the scan needs its page images and local
models. The test departments' file is not published.

## Real and synthetic

- **Real:** every census figure in the results docs, from INE's 2002 report and 2018 census. The docs also hold figures from outside sources, each named, from simulations, said to be so, and the scores of the AI parts. Only aggregates of the 2018 microdata
  leave Hugo's Mac. Published tables hide 17 municipalities' small emigrant counts. **Exception:**
  the study's input files in `data/derived/` still hold 15 of those counts ([D-35 and D-40](docs/data-decisions.md)).
- **Synthetic or illustrative, not results:** test fixtures and `contracts/examples/`.

## Sources

- INE, *Censos Nacionales XI de Población y VI de Habitación 2002*, July 2003.
- INE, *XII Censo Nacional de Población y VII de Vivienda 2018*, public microdata.
- Municipal boundaries: geoBoundaries (Runfola et al. 2020), from CONRED and OCHA, CC BY 3.0 IGO; dissolved by this study
  ([licences](data/geo/LICENSES.md)).

Cite INE for every census figure.

Copyright HMotaA. All rights reserved ([LICENSE](../../LICENSE)).
