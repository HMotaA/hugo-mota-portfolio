# The census and the US survey on the same people

Rule: `RULE.md`, kept as committed in a local repository on the author's computer on 2027-01-01 (6d97504), with its amendment 1 (81a5834), made after the first results. The public history cannot show that order.
**Exploratory, computed after the study's results.** Associations, never causes. Totals of the 18 development departments.

## Answer

**Matching ages and years does not close the gap between women and men. Which source is right can't be told.**

The study sets ages at departure against ages at interview, and its years differ a little too. Here both count people who left or entered in 2008–2017 and were still abroad in 2018, by their age in 2018.

| Age in 2018 | Women, census | Women, US survey of 2018 | Odds ratio, census | Odds ratio, if the survey's mix were true | Census odds of a woman over the survey's |
|---|---|---|---|---|---|
| 26–59 | 21.2% | 45.4% | 0.23 | 0.72 (0.61 to 0.85) | 0.32 (0.22 to 0.48) |
| 10–59 | 20.8% | 42.5% | 0.24 | 0.68 (0.60 to 0.77) | 0.36 (0.26 to 0.49) |

- **Odds ratios** are women against men, crude, with the people living in the same departments at the same ages as those who stayed. Other pages divide the model's 0.23 instead: 0.71 and 0.65.
- **The last column** is 1 if both see the same mix. For both sources to be right, the census would have to record 32 to 36 women for every 100 men, had equal numbers left.
- **Intervals:** the survey's sampling error and how much the 18 departments differ. They leave out whom the survey misses.

## If the survey misses people

It is thought to miss 10% of the men and 1% of the women among Mexicans without papers ([source](../external-validation/README.md)). The same authors take newcomers to be missed more. How much more depends on what the 10% is an average of, so both readings are here.

| Reading of the survey | Men it misses, 26–59 | Odds ratio, 26–59 | Census over survey, 26–59 | Men it misses, 10–59 | Odds ratio, 10–59 | Census over survey, 10–59 |
|---|---|---|---|---|---|---|
| As counted | 0% | 0.72 (0.61 to 0.85) | 0.32 (0.22 to 0.48) | 0% | 0.68 (0.60 to 0.77) | 0.36 (0.26 to 0.49) |
| 10% of men and 1% of women | 10% | 0.66 (0.56 to 0.77) | 0.36 (0.24 to 0.53) | 10% | 0.62 (0.54 to 0.70) | 0.39 (0.29 to 0.54) |
| Newcomers most; 10% is the rate after 10 years | 24% | 0.56 (0.48 to 0.67) | 0.41 (0.28 to 0.61) | 25% | 0.52 (0.46 to 0.59) | 0.46 (0.34 to 0.63) |
| Newcomers most; 10% is the average of all Guatemalans there | 15% | 0.62 (0.53 to 0.73) | 0.38 (0.25 to 0.56) | 16% | 0.58 (0.51 to 0.65) | 0.42 (0.30 to 0.57) |

The third row is the study's own "newcomers" reading. It makes the survey miss about a quarter of these men, about 2.4 to 2.5 times the source's average. The fourth keeps that average.

**What the census would miss if the survey is right, ages 26–59.** If it is not, these shares do not hold. Each range is for 97% to 89% of emigrants living in the United States, scaled to 22 departments.

| Reading of the survey | Men, records with a year | Women, records with a year | Men, everyone reported | Women, everyone reported |
|---|---|---|---|---|
| As counted | 15% to 22% | 72% to 75% | none: 2% to 12% more than the survey | 64% to 67% |
| Newcomers most; 10% after 10 years | 35% to 41% | 73% to 75% | 15% to 22% | 65% to 68% |
| Newcomers most; 10% on average | 28% to 34% | 73% to 75% | 5% to 14% | 64% to 68% |

"Everyone reported" adds people with no year or no details, and assumes that they have the same mix. This table and the one on marriage leave out the plain 10% and 1% reading, which is in `comparison.csv` and `marriage.csv`.

## The survey's error, three ways

There is no microdata of the survey here, so no replicate weights. The main intervals scale the published margins of a larger table. A design effect says how many times larger the variance is than in a simple random sample. About 962 people were interviewed at 26–59 and 1,702 at 10–59, estimated from the count of all ages.

| Survey's error | Odds ratio, 26–59 | Odds ratio, 10–59 |
|---|---|---|
| Published margins, as above | 0.61 to 0.85 | 0.60 to 0.77 |
| The same, 1.25 times | 0.59 to 0.89 | 0.58 to 0.79 |
| Design effect 1.5 | 0.62 to 0.85 | 0.60 to 0.76 |
| Design effect 2 | 0.60 to 0.87 | 0.59 to 0.78 |
| Design effect 2.5 | 0.59 to 0.89 | 0.58 to 0.79 |

## What cannot be matched

Each bound moves the last column of the first table, 0.32 and 0.36 (`bounds.csv`).

| What | 26–59 | 10–59 |
|---|---|---|
| 11% went to other countries: all women, or all men | 0.15 to 0.38 | 0.16 to 0.42 |
| People with no year added: all, or only the women | 0.34 to 0.38 | 0.37 to 0.39 |
| 22 departments instead of 18 | 0.33 | 0.37 |
| Years moved by one, 2008 left out, or ages moved by one | 0.32 | 0.35 to 0.36 |
| The survey at the level of its four years | 0.34 | 0.38 |
| Returns of 2017–2018 from the United States added to both | 0.39 | 0.39 |
| Several at once, against the survey | 0.60 | 0.63 |

- **Several at once** takes newcomers missed most, 11% elsewhere and all men, women with no year and no such men, and the four-year level. Even so the two do not meet, if the people reported but not described are left out. With them, they would meet if about 79% of those people at 26–59, or 69% at 10–59, were women (added later the same day).
- **People reported but not described** have no sex in the census. With the survey as counted, 140% of them would have to be women at 26–59 and 127% at 10–59, which cannot be; if newcomers are missed most, 110% and 96%.
- **Not bounded:** people who entered more than once, whose last entry the survey takes; deaths; and returned or moved people whom a household still lists.

## Married before entry

The referee's test: if few of those not married at entry are women, the census describes them well. The survey's tables in hand show it only for people living with their spouse, at ages 10–59, entered 2008–2018.

| Reading of the survey | Women's share without the wives married by entry |
|---|---|
| As counted | 36.4% to 40.5% |
| Newcomers most; 10% after 10 years | 30.5% to 34.2% |
| Newcomers most; 10% on average | 32.8% to 36.7% |

The low end keeps every man; the high end leaves out every man who lives with his wife.

**The rule's letter says "strengthens". We do not read it so.** It asked for both ends at 35% or more, as counted, and they are. But:

- with newcomers missed more, they are not;
- a husband or wife who stayed in Guatemala, and a marriage that ended, are not seen, and could move the share either way;
- these are ages 10–59, with daughters who came with their parents, not the adults the referee asked for.

So on marriage too: can't tell.

## How the rule was kept

- **Results seen before it** are listed in the rule, among them the survey's share of women at 26–59 for 2008–2018 (44.6%) and its yearly counts of women. We expected a gap that matching would not close.
- **Amendment 1, after the first results:** one reading was empty, because rescaling to the group's own average gives back the second row above; the fourth row replaces it. The rule also said wrongly that the year of marriage was in hand only for women.
- **Outside any amendment:** the ends of the marriage test with newcomers missed most came in the last commit (015e4a4), after everything else had been read. Those with the 10% average, and the design effects of 2 and 2.5, came later still, with this page.
- **Two small departures, so that no new total of the departments set apart can be worked out:** the step to 22 departments uses people who left in 2008–2018 or with no year, not all years; people with no year or details are added at the national rate, as in [whole households](../whole-households/README.md).
- **Checked:** a second program and a second AI agent's own code gave the same counts, shares and ratios. Planted errors: sexes swapped turned the result over, and the departments set apart were refused. Using age at departure changed almost nothing: 0.32 and 0.35.

## Files

`matched.py`; `census.csv` (counts from INE's files), `comparison.csv`, `intervals.csv`, `bounds.csv` and `marriage.csv`. The survey's figures are those of `../external-validation/sources.csv` and `../whole-households/sources.csv`.
`second.py` and the referee's report, named in the rule, are not in the repository.

Run: `.venv/bin/python docs/checks/matched-cohort/matched.py`. With the folder of INE's 2018 files after it, it counts `census.csv` again. Test: `tests/test_matched_cohort.py`.

Methods: ratio of odds; delete-one jackknife over departments (t, 17 degrees of freedom), with a percentile bootstrap beside it in `census.csv`; sampling error from scaled published margins, or from a design effect.
