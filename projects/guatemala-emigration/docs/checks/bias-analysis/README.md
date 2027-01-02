# How would the census undercount have to vary to change the main findings?

A quantitative bias analysis: tipping points, then Monte Carlo draws with refits. Descriptive, computed after the results.
Rules and priors: `plan.md`, committed at e7eb3e9 before any result, with two amendments.
18 development departments, 266 municipalities. An even undercount changes nothing here; only one that differs by place or group does.

## Answer

| Finding (published) | Gap that brings the estimate to "no association" | Gap that brings the published interval to it | Same, leaving departments out | Corrected estimate, main priors (bias alone; with random error) | Draws where the published interval includes no association |
|---|---|---|---|---|---|
| Urban share, -0.29 per 26.7 points | 20 points more urban records 19% fewer | 10% fewer | 2% fewer | -0.26 (-0.39 to -0.11; -0.47 to -0.05) | 8% |
| Earlier emigration, +0.72 per 3.4 points | recording from about 10% in low departments to 100% in high ones | 3.4 points higher records 36% more | 2% more | +0.64 (+0.45 to +0.86; +0.17 to +1.10) | 1% |
| Education, +0.23 per 1 SD | 1 SD higher records 24% more | 5% more | already included | +0.18 (-0.02 to +0.39; -0.10 to +0.46) | 51% |
| Distance to the Mexican border, -0.52 per 58.8 km | recording from about 100% near to 15% far | 16 km farther records 2% fewer | already included | -0.40 (-0.62 to -0.20; -0.89 to +0.09) | 62% |
| Women against men, odds ratio 0.23 | women recorded 77% less often than men | 69% less often | the published interval is already this one | 0.33 (0.21 to 0.50; 0.19 to 0.56) | 0% |

**Dated note, 2026-12-28:** for the urban share with departments left out, the exact gap in this model is 2.5% (rounded down to 2% in the table). At 2% that interval still ends just below 0. If only the gap is corrected, and not the half of all
departures missing everywhere, it is 3%, and 11% for the published interval (`docs/checks/committee/`).

Gaps are ratios of recording rates: "19% fewer" means 81 recorded for every 100 the other place records, of equal true numbers.
"Low" and "high", "near" and "far" are the 5th and 95th percentiles of municipalities. Random error is the published one, and
leave-one-department-out for women against men. Municipal draws: 1,000 per set; sex: 5,000.

- **Most fragile, by the rule fixed in advance: the border distance (62%), then education (51%).** The order depends on the priors: with
  gradients centred on no difference it is education 32%, border 20%. Only education changes sign, in 4% of draws.
- **Most solid: the gap between men and women**, in no main draw, although its prior is assumed. **Dated note, 2026-12-26:** solid in direction only. Its size is not: see the note under "Men and women" below.
- **Leaving departments out, none of the four place findings is safe:** that interval includes no association in 52% of draws for the urban
  share, 78% for earlier emigration, 86% for education and more than 99% for the border.
- **Most plausible direction: all five are somewhat overstated**, in 69%, 75%, 64%, 86% and 95% of draws (table order).
  This comes from the priors: centred on no difference, it disappears.

## Each finding in plain words

**Urban share.** Cities would have to miss clearly more than villages. The two sources read put the gap at 4% (Mexico; 3.5% before rounding, and other pages say 3%) and 8% (IOM
survey) per 20 points, under the 10% and 19% needed. The estimate never reached zero in the main draws. But 2.5% to 3% (corrected 2026-12-28; this said 2%) is enough for the interval that leaves
departments out, which was close to zero from the start.

**Earlier emigration.** No modest gap removes it. The simple arithmetic (2.0 times the recording per 3.4 points) is not enough, because
recording cannot pass 100%: refits needed about 10% in the lowest departments and full recording in the highest. Households there do date departures
better, which overstates the association a little. The study plan expected the opposite, more loss where emigration is high; that would understate it.

**Education.** One SD more education with 5% better recording is enough for the published interval, 24% for the estimate. Within the census,
among departures households reported, more educated places give the year and details more often (about 6% per SD), so the likely bias inflates this finding. It should not carry weight alone.

**Distance to the border.** The estimate is hard to erase, but its interval is not: 2% fewer per 16 km. Within the census, places farther from
the border give the year and details less often, by about 4% per 16 km. This is the finding for which the undercount matters most.

**Men and women.** Women would have to be 53% of all who left, against 21% of those recorded, for the gap to vanish, or 46% for its interval to
reach 1. If women are recorded 30% less often [assumed], the odds ratio is 0.33: smaller, same direction. Differences between places hardly
touch it, because it compares women and men in the same places.

**Added on 2026-12-26, a source for men and women.** After this analysis, a comparison of the 2000 Mexican census with the US census was read (Ibarraran and Lubotsky 2005,
IRP Discussion Paper 1308-05): leaving out people who had returned, the Mexican census held 70% of the men and 34% of the women. That is a recording ratio of 0.49, more uneven than the
0.70 assumed here and near the edge of its range. Dividing by it gives an odds ratio of 0.47 (0.35 to 0.64), still below 1. Without married people whose spouse was present, the shares are 90% and 64%,
a ratio of 0.71. These shares are the paper's; no table here holds them. It is another country and another census.

**Dated note, 2026-12-26, reworded 2027-01-01: if one US survey is right, the Mexican loss is not the most uneven one documented.** The US survey of 2018 implies a ratio of 0.37 for this census, outside the 95% range of the prior used here (0.45 to 1.08),
so if that survey is right, the draws above for women against men understate how much smaller the gap may be (sentence reworded 2026-12-28). If it is not, it gives no reason to change them. Among people whom households listed as having left and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model (2008–2018), 0.29 in the published rates (2008–2017). One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there (groups chosen after the figures were read). But in 2018 people living there without a spouse, partner, parent or child give about 0.25, close to the census (exploratory, one survey year; living so may itself select men). Border arrests, returns from Mexico and a remittance survey, each taken whole, do not clearly: 0.28 to 0.31. Returns from the United States point the other way, to a wider gap: 0.10. If the US survey is right, the gap is narrower than ours; if not, it may be near ours, or wider. Which source is right, we cannot tell: the survey counts people living there, arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference.
The numbers above stay as computed ([outside sources](../external-validation/README.md), [households that left whole](../whole-households/README.md)).

## Do algebra and refits agree?

Limit set in advance: at most 0.05 per SD left over.
- **Yes for all rows of the published interval, and the estimates of urban share and education**, with three assumptions about
  whole-household departure, and a second shape of the gradient at the middle one. The leave-one-out rows of urban share and earlier emigration
  agree too, checked with one assumption and one shape (corrected 2026-12-31: this claimed every assumption and shape for those rows too).
- **No for the estimates of earlier emigration and border distance** (0.12 to 0.16, and 0.08 to 0.11 left over). The table gives the refitted answer (`tipping_further.csv`).
- **Sex:** at the two tipping ratios, a model on the published department table gives 1.01, and an interval end of 1.02; before correction, 0.23 (0.17 to 0.32).

**The first shortcut failed.** A linear projection missed its limit (mean error up to 0.015 in one finding, limit 0.01), so every draw is a refit.
They use a faster fitter (`fitter.py`), accepted after it matched 196 mgcv fits within 0.0014 (`fitter_check.csv`; limit 0.002).

## Can it fail?

| Planted undercount | Truth in the full data | Recorded | Corrected, right gradient | Corrected, reversed gradient |
|---|---|---|---|---|
| No urban association; cities record less | 0.00 | -0.31 | -0.01 | -0.63 |
| Real education association, hidden | +0.22 | -0.03 | +0.22 | -0.28 |
| No gap by sex; women recorded 0.23 times as often (log odds) | 0.00 | -1.47 | 0.00 | -2.92 |

The right gradient gives the truth back and the wrong one does not, so an undercount can create or hide a finding. A wrong average (63%, not 51%) moved
the result by 0.01: the gradient matters, not the average.

## Limits

- **The priors are judgement.** Only the urban gradient has outside sources, one Mexican and one read harshly. The gradients for the other places come
  partly from departures with no year or details, which is not the same as households that vanished. The prior for sex has no source.
- **Part 4's own model was not refitted,** because its person-year cells are sealed. The sex check uses published tables by department and by age.
- The average recording rate counts people; it is applied to households. Gradients are smooth and only along these four conditions; loss
  tied to something else, such as language, is not covered.
- Corrected counts are treated as known, and the 18 departments remain few. Associations between places or groups, never causes, never about a person.
- One of 160 bam checks of the discarded shortcut logged "NaNs produced"; it feeds no result here.

Run: `.venv/bin/python docs/checks/bias-analysis/bias.py STAGE`, with STAGE `tipping`, `draws`, `further`, `check`, `refits`, `plant`.
Results: `tipping.csv`, `units.csv`, `sex_tipping.csv`, `draws_refitted.csv`, `plant.csv`. In `draws.csv` only the "Woman" rows are reported.
