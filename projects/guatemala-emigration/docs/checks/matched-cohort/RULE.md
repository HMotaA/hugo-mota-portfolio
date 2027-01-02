# Rule: how far apart are the census of 2018 and the US survey (ACS) when both count the same people?

Written 2027-01-01, before any new figure of this check was computed. **Exploratory, computed after the study's results.** Association, never cause.
It answers points 1 to 3 of `~/gtm-work/w02/referee5/report.md`. Study version: fedad579. Made by an AI agent (Claude Opus 5.6).

## What is in hand, and what is not

- Census: INE's 2018 files, read by program, 18 development departments; totals only, none under 20, nothing about one department.
- ACS: **no microdata on this Mac** (searched by file name), so no replicate weights. In hand: weighted counts copied by hand from the bureau's table page
  into the study's `external-validation/sources.csv`. Survey of 2018, by sex and single year of entry 2008-2018, for ages 10-59 and **26-59**, and all ages
  (also interviews, all ages). That is enough for the main comparison. It is not enough for a split by marriage. Nothing is downloaded.
- 2016, 2017 and 2019 are in hand only as totals for ages 10-59, or by entry year for all ages.

## Already known

Women in ACS 2018, ages 26-59, entered 2008-2018: 44.6%; ages 10-59: 41.5%; pooled 2016-2019: 40.1%. I have seen the women's yearly cells at 26-59, so I expect 44% to 46% for 2008-2017.
Census, departures 2008-2017 at ages 10-59 *at departure*: 20.7% women; 18 and over: 21.5%; crude odds ratio 0.24, model 0.23. Table 2's ratios by age at departure lie between 0.19 and 0.41.
I expect 20% to 22% by attained age, so a gap that matching does not close. The published implied ratios: 0.59 (0.45 newcomers) from the model, 0.61 (0.47) crude.
The referee's sums: 0.48 with all returns of 2017-2018 added back, 25% of men missed under "newcomers". Not yet seen: any census count by age in 2018, and the men's totals at 26-59 for 2008-2017.

## Main comparison (M1) and its pair (M2)

People who left Guatemala / entered the US in 2008-2017, were alive and still abroad / there in 2018, by **age in 2018**: M1 26-59, M2 10-59.
- Census: age in 2018 = age at departure (PEI4) + 2018 - year of leaving (PEI5). Dated records only. ACS: age at interview in 2018, entry years 2008-2017, survey of 2018 alone.
- Measures: women's share in each; **R = census odds of a woman / ACS odds of a woman** (the odds ratio census against survey); crude odds ratio of leaving, women against men, of each
  = odds of a woman x (men / women living in the 18 departments' households in 2018 at the same ages). The census ratio over the ACS ratio is R.
- Same-base check: with the census's published base (ages at departure, person-years) the program must return 100,089 men, 26,113 women and 0.24.

**Who the survey keeps.** Those still there in 2018. The census also keeps only those not returned. So the main comparison adds back no returns on either side.
*Second view:* returns from the US in 2017-2018 (75,595 men, 8,614 women, events of all ages, any arrival year) added to the survey: none, half, all. This is for "who left", and then the census needs the same addition, so it does not change R's meaning. Returns of 2008-2016 are not in hand, so "all" is not an upper limit for everyone who ever left.

## What cannot be matched, and the bound used

| Mismatch | Bound |
|---|---|
| Destination: the census asks none | 89% to 97% of emigrants are in the US (study's figures). Same mix (no change); all the others men; all the others women |
| Returns | none added in the main; second view above. Listed people who came back or died unknown to the household: not bounded |
| 4 set-aside departments | closed. Census odds of a woman moved by the published national against 18-department share, all ages, all years: 22.5% against the same base in the 18 |
| Undated records | added at their own sex mix, all with age at departure 10-59 (upper limit for their number); also extreme: undated women only |
| People declared but not described (no sex) | the share of women they would need for R = 1 |
| Year of entry against year of leaving | census window moved a year each way (2007-2016, 2009-2018) with the same ages; and both sources without 2008 (heaping); latest entry, not first, cannot be bounded |
| Age, one year of rounding | census ages 25-58 and 27-60 |
| Survey year | 2018 has the highest women's share of four years: odds also scaled by pooled over 2018 at ages 10-59 |
| The survey's undercount | readings below |

**Readings of the survey, for both age groups, by entry year:** (A) as counted; (B) 10% of men and 1% of women missed; (C) the study's "newcomers": 10% and 1% are the rate at 10+ years, twice that for entry 2008-2013, three times for 2014-2018;
(D) the referee's: the same 2 : 3 gradient rescaled so that 10% of all true men and 1% of all true women are missed. For each: the share of men and women missed in all, the implied odds ratio, R.

**What the census misses** under each reading: 1 - (census count x scale to 22 departments x share in the US) / true US number, by sex. Scale: national over 18-department dated departures of 2008-2017 (published table). Share in the US 89% and 97%. Dated only, and with undated and undescribed people added in proportion, as the study does.

## Uncertainty

- Survey: no replicate weights, so the study's approximation: B05008 margins scaled by the root of the population, log-odds scale. Because the tables come from the public sample, smaller than the full one behind B05008, a wide version multiplies the error by 1.25 (from memory, not checked). A second check: interviews x 1/design effect of 1.5, interviews at 26-59 estimated from the all-age ones.
- Departments: delete-one jackknife over the 18 on the log scale, t with 17 degrees of freedom, and a bootstrap of departments (10,000 draws, seed 20270101, percentile). It means "departments like these", not error of the count.
- Interval of R: both errors, independent. Interval of the ACS implied ratio: the survey's error and the departments' error of men per woman. Undercount readings are not in any interval.

## Marriage before entry

The ACS asks the year of last marriage. In hand: only for women aged 10-59, entered 2008-2018, living with a spouse. Married-by-entry wives = wives with spouse - those last married after entry. Not in hand: men, absent spouses, ages 26-59.
So the referee's split can only be bounded in part: women without those wives, over men without none, or without all, who live with a spouse. Women's share in that range. People whose spouse stayed behind or who parted stay in both groups, so it is not a true limit.
Test on it: both ends 25% or less, "census describes those not married at entry"; both ends 35% or more, "census misses women whom a household could list"; else "can't tell".

## What would weaken or strengthen the lean to the survey, fixed now (M1, reading A then C)

- **Weakens:** R of 0.70 or more in M1 as counted (the bases made most of the gap), or the interval of R reaches 1; or the marriage test gives 25% or less.
- **Survives this objection:** R under 0.70 in M1 and M2 as counted and its interval under 1. If R is under 0.49 in both, matching explains none of the "too uneven" reading.
- **Strengthens:** only if, besides, R stays under 0.70 under C in both, and the marriage test gives 35% or more at both ends. Matching alone cannot strengthen it: it does not say which source is right.
- Anything else: "can't tell".

The referee holds on **0.48** if the same sum gives 0.47 to 0.49 on his base; on matched people it is given too. He holds on **25%** if reading C misses 23% to 27% of men.

## Checks

`second.py`, separate, without pandas or DuckDB, reads INE's file with Python's csv module and recomputes M1 and M2. Planted errors: ages at departure instead of 2018; sexes swapped; the set-aside departments kept in (must be refused before counting). Changes to this rule go below as dated amendments.

## Amendment 1 (2027-01-01, after the first run had been read; commit before this one holds those results)

- **Reading D was empty.** Rescaling the gradient so that this same group is missed at 10% and 1% gives back reading B by construction. Added reading **E**: the same gradient (1 : 2 : 3) rescaled so that 10% of men and 1% of women are missed
  among *all* people born in Guatemala in the survey of 2018, whatever their year of entry (590,135 men and 448,258 women; all ages). Newcomers are then missed more than average, and the average stays the source's.
- **A mistake in the rule.** It said that the year of marriage was in hand only for women. It is for men too. Added: women's share without husbands and wives who were married by the year of entry, and how many more women who lived without a spouse would have to have been married at entry for 35% and 25%. The rule's two ends stay as they were.
- **Added to break the result:** the bounds stacked against the survey (reading C, 11% elsewhere and all men, undated women only, survey at its pooled level); returns added to both sides; the women needed among people not described, under C.
