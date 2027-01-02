# Does a hostile review of the study hold?

**Exploratory, computed after** (2026-12-28). Rule: [RULE.md](RULE.md), committed before any number here; that commit is only on the author's computer. The public copy was made on 2026-12-28; the public history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)). The author had read the
reviewer's numbers before writing it, so nothing is blind. The code is new, and the reviewer's scripts were opened only when parts a, b, d, e and Moran's I had run.
Development departments only (266 municipalities, 18 departments). No sealed file was opened. Associations, never causes.

## Verdicts

| Objection | Verdict | What decides it |
|---|---|---|
| 1. Finding 2 is not adjusted for a municipality's own past | **confirmed** | with it, urban share −0.18 (−0.25 to −0.10), border distance −0.26 (about half as strong), education −0.09 (sign changes) |
| 2. A small uneven undercount undoes the urban interval | **confirmed** | the interval to quote includes 0 at 3% (−0.38 to +0.03), and already at 1% |
| 3a. "Holds with a spatial term" is weak support | **confirmed, and stronger than the reviewer said** | it holds in 100% of simulations where a patchy missing condition makes the whole gap, and in 93% where a smooth one does |
| 3b. "Losing there" is weak evidence against the others | **declined** | a true border association is lost in 37%, but a true earlier-emigration one in 4%; the rule asked for 20% in both |
| 4. The sanity rule says "questioned" by chance far too often | **confirmed** | 30% to 63% over 16 versions |
| 5. Amendment 1 removes the reason why the network lost | **confirmed by reading** | true by construction of the pooled map; the paired comparison was not run |

## a. An uneven undercount (`undercount.csv`)

- **Smallest gap per 20 points of urban share that brings each interval to 0:** 0.9% (random slope, the one to quote), 3.1% (departments left out), 10.8% (published kind).
- Refitting, shifting by hand, and leaving the base as it is agree within 0.01.
- **Two models, two answers** (corrected on 2026-12-28; this page first called the other check's 2% a rounding error against 3.1%). `docs/checks/bias-analysis` also assumes that about half of all departures are missing everywhere, which makes the associations
  between places a little wider. Solved exactly in its model, the gaps are 2.5% (departments left out) and 10.1% (published kind), and 2.4% to 2.6% and 9.8% to 10.5% over its other assumptions (`tipping.py`, `tipping.csv`; not in the rule). It printed 2%, at which the interval
  still ends just below 0. So the page says 2.5% to 3%.
- At 8% the published kind keeps an interval below 0, but its Holm p is 0.12.

## b. The sanity rule (`chance.csv`)

| How the gain is removed | All 5 models, as the rule says | Without (a) | Same, with the sizes of the real 4 |
|---|---|---|---|
| Mean gain subtracted | 63% | 49% | 61%, 48% |
| Errors scaled to (b)'s mean | 53% | 42% | 49%, 38% |
| Sign flipped by department | 60% | 45% | 55%, 45% |
| Only gains above 0 subtracted | 39% | 36% | 34%, 30% |
| Nothing removed | 51% | 49% | 47%, 43% |

- **Boosting alone** reaches its observed 0.79 in 4% to 15%. **Some model** reaches it in 12% to 37%, over the same 16 versions. The second is the fairer one here: boosting was not named in advance, it was the best on the test departments.
  So its result is less ordinary than the rule's verdict, but not rare (the second range added 2026-12-31; the rule asked for it and only the table had it).
- The 3,060 choices share departments, and the predictions come from models trained on 17 departments, not 18. These are rates, not p-values.
- **Rounded:** the table gives whole percents.

## c. The spatial term (`moran.csv`, `simulation.csv`)

**Moran's I inside departments** (Delaunay; k = 5): urban share 0.09; 0.07. Education 0.11; 0.08. Border distance 0.45; 0.42.
Shuffled inside departments 999 times, the average is −0.05 to −0.06. Over links inside departments only, 0.12; 0.10, 0.10; 0.08 and 0.57; 0.55, against −0.07 (added 2026-12-31).

400 datasets each. "Holds" is counted among those whose plain interval excludes 0 with the published sign; Wilson intervals.

| World | Plain interval excludes 0 | Holds, Delaunay | Holds, both graphs | Average estimate, plain and Delaunay |
|---|---|---|---|---|
| 1. No urban association, nothing missing | 4% | 4 of 16 | 4 of 16 | 0.00, 0.00 |
| 2. None; patchy missing condition, r 0.5, whole gap | 98% | 100% (99 to 100) | 100% (99 to 100) | −0.29, −0.29 |
| 3. None; patchy, r 0.3, whole gap | 100% | 100% (99 to 100) | 100% (99 to 100) | −0.29, −0.29 |
| 4. None; patchy, r 0.5, −0.09 of the −0.29 gap | 27% | 72% (62 to 79) | 62% (53 to 71) | −0.09, −0.09 |
| 5. None; smooth like the border distance, r 0.3, whole gap | 99% | 93% (90 to 95) | 91% (88 to 94) | −0.29, −0.18 |
| 6. True urban association, nothing missing | 97% | 100% (99 to 100) | 99% (98 to 100) | −0.29, −0.29 |
| 7. True border association | 61% | 63% (56 to 68) | 58% (52 to 64) | −0.53, −0.52 |
| 8. True earlier-emigration association | 82% | 96% (93 to 98) | 93% (89 to 95) | 0.73, 0.73 |

**Added 2026-12-29, an independent recalculation (computed after).** Other code, same Delaunay graph. The smooth condition of row 5 gave 92.6% (277 of 299). A condition just as smooth (Moran's I 0.45), built through the study's own
neighbour covariance, passed in 59% (147 of 248; 53% to 65%), and a rougher one (0.39) in 99.5%. So the share depends on how the missing condition is built. Passing stays weak support, because a missing condition
alone passes more often than not in all of them. That code is not in this repository.

- **The test cannot tell world 6 from worlds 2 and 3.** In world 5 the estimate shrinks by over a third; in the real data it moved from −0.29 to −0.28.
- **How strong the missing condition must be:** 0.42 (world 2) and 0.70 (worlds 3 and 5) log-odds per SD inside departments. No measured condition is that strong (`docs/checks/interval-coverage`). So this shows what the
  test cannot see, not that such a condition exists.
- **Time:** one spatial fit took mgcv 104 to 189 seconds on this busy Mac, so 6,400 would have taken about 260 hours of processor time. `fitter.py` takes under a second.

## d. A municipality's own past (`history.csv`)

All three rows of `docs/checks/municipal-history` came back to 3 decimals. Leaving earlier emigration out of the model moves the urban share and education by less than 0.001.
With history fixed the question changes, and history follows the 2002 conditions, so this is not a better estimate.

## e. Smaller claims

| Claim | Verdict |
|---|---|
| Part of the urban association travels with farm work and age | confirmed: −0.23 and −0.21 (`conditions.csv`); said on the Part 2 page |
| With all other municipal conditions at once (run as the rule asked, on no page until 2026-12-31) | the association stays with the interval to quote (random slope): −0.28 (−0.53 to −0.03). The published kind gives −0.38 (−0.57 to −0.19). With departments left out it is −0.38 (−0.78 to +0.03), which includes 0 (`conditions.csv`) |
| Maya identity does not explain it | confirmed, the estimate stays: −0.28 (−0.42 to −0.14, published kind). The interval to quote (random slope) gives −0.20 (−0.41 to 0.00), which just includes 0; said on the Part 2 page |
| "Leaving out departments" was not defined as one interval | confirmed: the README now says "a jackknife" |
| Part 4 is not a second confirmation | confirmed (same census, another model); README |
| The level of finding 5 is too low, and its title did not say so | confirmed (74 men listed with a year per 100 in the US survey, `docs/checks/external-validation`); README and Part 4 page |
| Destination was never asked | confirmed (data card); README |
| Dates pile up on 2008 | confirmed (`docs/checks/municipal-history/years_total.csv`); Part 4 page |
| "Total effect" needs "under the diagram" | confirmed; one line above the table, the pre-registered label stays |
| The US recession explains the year pattern | **declined:** no source in this repository, and no test of it |
| Finding 3 should lead with 2.28 | **declined:** 2.1 is the result of the rule; the correction is the next line |
| The study's question should be reworded | **declined:** it is the pre-registered one; finding 2 now says what it does not adjust for |
| Take the 4 test departments out of the opening | **declined:** a result against the answer stays there, now with its chance rate |

## Against the reviewer's scripts

Every number that both computed agrees at two decimals: the three intervals at each gap, 49% (their version: gain subtracted, without (a)), 23% and 8% for boosting alone, Moran's I, farm work, age and identity. Two differences:
- **The rule's own text counts model (a) too.** With it their 49% is 63%.
- They counted the undercount from the average place and kept the base; this check starts at 0% urban and lets the base grow. The third decimal moves.

## How to run it

`.venv/bin/python docs/checks/committee/run.py check` compares with mgcv (R needed; its three spatial fits took 7 minutes); the other parts are listed at the top of `run.py`.

## Methods, by exact name

- **Model:** binomial multilevel model, department and municipality random effects, Laplace REML (`fitter.py`: damped Newton steps for the coefficients, L-BFGS-B and Newton steps for the log SDs).
  With a spatial term: intrinsic Markov random field (mgcv's `bs = "mrf"`), on the Delaunay and k = 5 graphs.
- **Checked against:** mgcv 7 times (`fitter_check.csv`: 4 published fits, 3 simulated ones, largest difference below 0.0001) and `interval-coverage/fitter.py` 14 times (`second_fitter.csv`, a table the rule did not list).
  On the simulated datasets mgcv warned that the municipality SD was near 0; the estimates of both programs agree there too.
- **Intervals:** Wald (normal), delete-one-department jackknife and random slope (both t, 17 degrees of freedom); Holm; Wilson. Moran's I with 999 shuffles inside departments.
- **Missing condition:** a mix of an intrinsic Markov random field and noise, department means removed, tuned to the target Moran's I, with a fixed correlation with the urban share.

## Limits

- "Holds" was simulated as the interval alone, not the study's 200 refits as well. One size of association, one level of spread, one set of inputs.
- In worlds 3 and 5 the missing condition takes 70% of the spread between municipalities, which is a lot.
- The undercount is modelled as smooth in the urban share. The two outside sources are rough, and one is Mexican.
- 18 departments. The municipal table behind part d stays outside the repository, so that part cannot be repeated from a clone.
- The site's text was not changed; it does not have these sentences yet.
