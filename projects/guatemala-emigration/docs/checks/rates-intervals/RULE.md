# Rule: can an interval hold the average rate in departments like these, in all six settings, with 18 departments?

Written on 2026-12-30, before any interval below was made, on made-up data or on the real cells.

**Designed after earlier results were seen**, so this is descriptive, computed after. Already known (`../rates-coverage/`, `../map-refit/`, `coverage.csv` of both):
- The cautious interval (departments left out one at a time, map refitted, t with 8.6 degrees of freedom) held the average rate in departments like these 97.4% to 99.2% of the time in five settings, and 84.7% in `heavy`.
- **In `heavy` every miss is on one side:** the truth lies above the interval in 15.3% of cases and below it in 0.0%. In the other five the cautious interval is wider than it needs to be. So there may be room: a longer upper arm paid for by shorter ones elsewhere.
- Its upper end is 10.7 times its lower end in the median group of `closest`.

## Estimands

As in `../map-refit/RULE.md`: the yearly rate of leaving of each of the 250 groups of crossings 1 to 7.
1. **Departments like them** (the question here): the average rate over new draws of place effects, same people and sizes.
2. **These 18 departments:** the true rate in them. A method that gives this up to gain the first is not good enough.

**The first truth is now computed by numerical integration**, not from 4,000 draws, whose error in `heavy` reaches 25% in single groups. The effects and slopes of a cell add up to one normal variable, or in `heavy` to the sum of two t variables, so its average chance is a one-dimensional integral.
It must agree with the mean of the 4,000 saved draws within their Monte Carlo error (at most 1 group in 10 outside twice that error, in every setting but `heavy`, where the error itself is not reliable and the gap is only printed). If not, nothing is read until the reason is found. Coverage against the old truth is given beside it in `heavy`.

## Which methods have a chance, and why

In `heavy`, the average is raised by places so extreme that 18 departments and 266 municipalities seldom hold one. When none is drawn, the rate comes out low and the departments also look alike, so the interval is low and short at once.
A method can only repair this if it (a) learns the skew from that link between rate and spread, or (b) brings in what it cannot see: a tail for the places not drawn.

| Tried | Known as | Why it has a chance |
|---|---|---|
| **B, studentised bootstrap** | cluster bootstrap-t on the log rate, map refitted | (a): it learns how far a low rate goes with a small error, and gives a longer upper arm |
| **T3, assumed tail** | jackknife t interval, upper end raised by a random-effects average with t effects, 3 degrees of freedom | (b): it adds what extreme places would add to the average |
| **TL, learned tail** | the same, with the degrees of freedom estimated from the 266 municipality effects | (b) without assuming it: 18 departments cannot show a tail, 266 municipalities may |

| Not tried | Why |
|---|---|
| Wild cluster bootstrap-t (Rademacher or Webb weights) | its weights are symmetric, so it cannot give the longer upper arm that is missing; its gain is in tests of a coefficient with few clusters |
| Fractional (Dirichlet) weights, percentile | keeps every department in, so the maps settle, but its spread is no larger than R2's, and it sees no unseen place |
| Wider t, other degrees of freedom, a variance multiplier | symmetric on the log scale: to reach `heavy` the lower arm grows too, and the interval is wider than the cautious one by construction |
| Skew-corrected t (Johnson, Hall), BCa | the same information as B, by an expansion that is poor with 18 units |
| Conformal by department | it aims at one new department's rate, not at the average; and with 18 departments a 95% set is infinite (0.95 × 19 is over 18) |
| Width calibrated by leaving one department out | the same target problem, and it scores 18 points that lack the extreme places too |

## The three intervals, exactly (95%, log scale)

Common: point = the corrected rate with its own map, as in map-refit. `jack` = its delete-one-department error, map refitted. t17 = 2.110.

- **B:** for each of the 200 published resamples, the log rate L* with its map refitted (nested, as in map-refit) and its own error s*. s* is the jackknife over the distinct departments of the resample, each left out with all its copies:
  s*² = Σ_j (18 − m_j)² (L*₍₋ⱼ₎ − L*)² / (m_j · 18 · 17), m_j = copies. With every department once this is `jack`². The map of L*₍₋ⱼ₎ is fitted on the held-out predictions without department j, as the published jackknife does.
  Pivot q = (L* − L) / s*. Ends: L − q(97.5%) × jack and L − q(2.5%) × jack. A resample that fails is dropped; over 10 of 200, the dataset is a miss.
- **T3:** lower end L − t17 × jack. Upper end L + t17 × jack + log A(3).
  A(ν) = the group's average rate when department and municipality effects are t with ν degrees of freedom, over the same with normal effects; both with the SDs of the fit, its coefficients, and the person-years of the group. Never under 1.
- **TL:** as T3 with A(ν̂). ν̂ = the heaviest tail among 3, 4, 5, 7, 10, 15, 30 and normal whose log-likelihood is within 1.92 of the best one, for the municipality effects predicted by the fit, scaled to SD 1.

**T3 is told the answer in `heavy`**, whose tail is t with 3. If only T3 passes, that shows what knowing the tail is worth. It is not a method for a tail that nobody knows, and the README must say so.

**Compared on the same datasets:** the cautious interval; departments left out with t17 (T3 without its tail); R1 and R2 of map-refit.
**Planted:** the cautious interval at half its width on the log scale. It must be called too narrow for both truths in `equal`.

## Settings, size, seeds

- **Six settings decide**, unchanged: `equal`, `low`, `high`, `heavy`, `alike`, `closest`.
- **`rare`, a seventh, does not decide the pass.** As `equal`, but each department and each municipality has 1 chance in 50 of an extra +2.5 on the log-odds. It is another kind of extreme place than the t of T3. A passing interval that is too narrow there for departments like them is described as "holds only for the tail it was built for".
- **Development seeds:** datasets 200,000 to 200,099 of each setting, for finding faults. The definitions above may change only for a fault of the code or a definition that cannot be computed, by a dated amendment before the fresh run. No constant is tuned to coverage.
- **Fresh seeds, one run:** datasets 300,000 on. **1,000 per setting** for everything but B, R1 and R2. **400 per setting** for these three, the first 400 of the same datasets (each needs 2,525 fits and their maps).
  If time is short the numbers are cut for all settings alike, before any fresh coverage is read, and said.
- Monte Carlo errors take a dataset as one draw.

## Pass bar

As in map-refit. Coverage is the average over the 250 groups. **Stands:** its Monte Carlo interval is all at 93% or more. **Near:** it crosses 93%. **Too narrow:** all under.
An interval **passes** if all three hold:
1. it stands or is near for both truths in all six settings;
2. at most 1 group in 10 is held less than 90% of the time, in every setting and for both truths;
3. it is **not wider than the cautious interval:** the median over groups and datasets of (its log width / the cautious one's) is at most 1.00 in each of the five settings without `heavy`. In `heavy` the ratio is only reported: an interval that widens when places look extreme is doing its work.

"Near" with 400 datasets is a weak word. A pass that has an average under 93% anywhere is written as "passes, but not shown to hold 93%".

**Choice.** Among those that pass, the lowest median upper over lower end in `closest`. **Tie** (within 2%): the simpler one, in the order TL, T3, B.
T3 is recommended only if `rare` does not find it too narrow either. If none passes, the cautious interval stays and the next section says how strong the "no" is.

## Is it possible at all?

Two bounds, computed on the fresh datasets whatever the candidates do.

1. **Best fixed margins.** For each group, the shortest interval point × (e^−l, e^u), with l and u the same in all six settings, that holds the average rate 95% of the time in each of the six. It is an oracle: its margins are fitted to the truth, on the datasets that score it.
   - Median log width over the cautious interval's (mean over datasets of each setting) above 1 in all five settings without `heavy`: "no interval with fixed margins can do it".
   - Below 1 in some: room exists in principle, and the README must say that the failure is of the three methods, not a proof.
2. **What no data can tell apart.** `heavy` and the same setting with every place effect kept under a cut c are the same whenever no drawn place passes c. That happens with a probability P(c) that is known. Any interval that holds 95% in both must then hold both averages in at least 1 − 0.05/P(c) of those datasets for each.
   So its log width is at least log(average in `heavy` / average under the cut) in at least 1 − 0.10/P(c) of them. Given for the c with P(c) = 0.5 and 0.8, the median group and the group with the largest gap, beside the cautious width.
   This holds for every method, but it only bounds the width. A small bound does not prove that a method exists.

**"No method can work" is written only if** bound 2 is over the cautious interval's median log width in `heavy`. Otherwise: "none of the three does", with what bound 1 says.

## Order

This rule; code and tests; development seeds; amendment if needed; the fresh run; coverage read once for all settings; the real cells once (crossings 1 to 7 only, widths and ends); README.

## Expected, so that it can be wrong

- B: a longer upper arm, better than R1 and R2 in `heavy` but still under 93%, and in `alike` or `closest` wider than the cautious interval.
- TL: narrower than the cautious interval, passes in the five settings, better in `heavy` than t17 but near or under 93%.
- T3: near 93% in `heavy`, with more than 1 group in 10 under 90%; at the edge of the width bar.

## Privacy

Real cells: only intervals of the groups already shown and totals over groups. No value of a fit without one department, no municipality effect and no estimate for a single department is written or printed. ν̂ on the real cells is one number over all municipalities.
**No published interval or rate is replaced.**

## Note of 2026-12-30, 14:05, after the development datasets and before the fresh run

- **No definition, bar or number of datasets changes.** The 100 development datasets per setting were read. No fit failed and no fault was found after the code was committed. Their coverage is not a result and is not quoted as one.
- **The integral agrees with the drawn averages** (`truth.csv`): at most 2.4% of the groups are over two errors away, `heavy` apart (6.4%).
- **The bootstrap's shortcut**, not named above: in a resample, the rates without each department are taken from a second-order curve of the log rate in the coefficients. Against every rate computed in full (`proof.csv`, 6 datasets), the median group's interval is 0.994 to 1.009 times as wide. One group in `heavy` is 1.50 times as wide.
