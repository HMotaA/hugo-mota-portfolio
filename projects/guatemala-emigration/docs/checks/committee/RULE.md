# Rule: do the objections of a hostile review hold?

Written and committed on 2026-12-28, before any number of this check was computed. The commit is local, not pushed.
**Exploratory, computed after.** Every published result was known. **So were the reviewer's own numbers:** the author read the review in full
before writing this rule, so nothing below is blind. The guards are that the code is new, that the reviewer's scripts stay closed until it has
run, and that the lines that decide are fixed here. Associations, never causes. Development departments only, 266 municipalities in 18
departments. The outcome of the 4 test departments is not read; only how many municipalities each has (29, 20, 8 and 8). No sealed file is opened.

## Fitter

- **Model:** the study's (`src/glmm.R`, `src/spatial.R`): binomial, logit, department and municipality random effects, inputs in SDs over the
  266 municipalities, department means, Laplace REML. New code, `fitter.py`: every random term is a covariance matrix over municipalities.
- **It is used only if** it gives back, within 0.01, the published urban estimate and standard error in four fits: plain, random slope, and with a
  spatial term on each graph; and the same two numbers of mgcv on 3 simulated datasets with a spatial term. Otherwise mgcv does everything.

## a. An uneven undercount (objection 2)

- **Correction:** `docs/checks/undercount` says that households missing from the census are missing from the emigrant households and from the base, so
  observed odds = true odds × share recorded. Share recorded = (1 − g)^(urban share / 20 points), 1 in a place with no urban people, with g = 0,
  2%, 3% and 8%. Corrected emigrant households = counted / share recorded; the households added also enter the base.
- **Refitted, not shifted:** the plain model, the 18 fits without one department, and the random slope, on corrected counts. **Beside it,** the
  shift by hand, and a version where the base does not change.
- **Intervals:** published kind (normal), departments left out (t, 17 degrees of freedom), random slope (t, 17), the one to quote.
- **Also:** the smallest g at which each interval reaches 0, and the Holm p over the 12 conditions with the other 11 as published.
- **Confirmed** if the interval to quote includes 0 at 3%, the lower of the two outside sources: README finding 2 then says so.
  **Refused** if all three intervals exclude 0 at 8%.

## b. How often the rule says "questioned" by chance (objection 4)

- **Data:** published held-out predictions of the 18 departments (`reports/prediccion/predicciones.csv`). For each choice of 4 of 18
  departments (3,060), each model's gain over (b) is averaged over the municipalities. "Questioned" = any model at 0.5 points or more.
  The rule's text covers all 5 models other than (b), with (a), one national mean; (a) is also left out as a variant.
- **No model better, four ways:** (1) subtract each model's mean gain over the 266 municipalities; (2) scale each model's errors so that their mean equals
  (b)'s; (3) flip the sign of all gains of a department at random, all 16 patterns of each choice; (4) as (1), only for models with a gain above 0:
  the others stay worse.
- **Real sizes:** each choice again, its department means weighted 29, 20, 8 and 8, over all 12 different orders.
- **Confirmed,** and the opening of the README changes, if every way gives 20% or more; the page quotes the range. **Refused** if every
  way gives under 10%. In between: said in the results page only.
- Also given: how often a model reaches the observed 0.79. The 3,060 choices overlap, so this is no p-value.

## c. What the spatial term can show (objection 3)

- **Moran's I inside departments** of urban share, education index and border distance: department means removed, both graphs of the study (links over 100
  km dropped), with the value expected when places are shuffled inside departments (999 shuffles), and also over links inside departments only.
- **Simulation:** real inputs, bases and fitted coefficients of the urban model, except the urban slope, which is set. Department and municipality
  effects drawn from the variances of the real spatial fit (Delaunay). A missing condition replaces part of the municipality effect, so the total spread stays the same
  when it can. It has a set correlation r with the urban share inside departments and is made **as patchy as the urban share** (same average Moran's I).
  Its effect is set so that it makes the whole published −0.29, or a third.
- **Worlds, 400 datasets each:** (1) slope 0, nothing missing; (2) slope 0, patchy, r 0.5, whole; (3) slope 0, patchy, r 0.3, whole; (4) slope 0, patchy, r 0.5, a third;
  (5) slope 0, missing condition **as smooth as the border distance**, r 0.3, whole, or as near as can be made; (6) true slope −0.29, nothing missing;
  (7) border-distance model, its published slope true; (8) earlier-emigration model, its published slope true.
- **Counted:** among datasets whose plain 95% interval excludes 0 with the published sign, how often the spatial fit's does too ("holds"), on Delaunay, and on both graphs. The
  study also asks for 80% of 200 refits to keep the sign; that is not simulated. Wilson intervals.
- **Time:** one mgcv spatial fit is timed. If `fitter.py` fails its test, the number of datasets is what 20 minutes on 3 processes allow, and is stated.
- **Confirmed** if the urban share's Moran's I is under half the border distance's, and the spatial fit still says "holds" in half or more of the datasets of worlds 2 and 3. **Refused** if it
  holds in under 20% of them. "Losing there is weak evidence" is written only if worlds 7 and 8 lose a true association in 20% or more.

## d. A municipality's own past (objection 1)

- `docs/checks/municipal-history`, main version: urban share, education and border distance with history and its department mean added, departments left out, t 17,
  Holm over the study's six rows (the other three as published there). The input is that check's own municipal table, which stays outside the repository.
- **Also:** the plain urban and education models without earlier emigration, to see whether it moves a within-department estimate.
- **Confirmed** if urban share keeps its sign with an interval that excludes 0, border distance loses 40% or more of its size, education changes sign, and leaving earlier
  emigration out moves urban share and education by less than 0.01.

## e. Smaller claims with numbers

- Urban share with farm work, with the age index, with all other municipal conditions, and with both Maya variables, each with its department mean: plain and with departments left
  out. A page may say that part of the association travels with farm work and age if either moves it by a fifth or more.
- Objections with no new number (Amendment 1, "jackknife", Part 4 as support, the level of finding 5, the year pattern, destination, labels) are judged by reading the rule,
  page or table that they cite. Each verdict and its reason goes in the README of this folder.
- **Not run:** the paired comparison of objection 5. It needs sealed predictions.

## What is published

`undercount.csv`, `chance.csv`, `moran.csv`, `simulation.csv`, `history.csv`, `conditions.csv`, `fitter_check.csv`, `summary.json`. No municipality's count or history,
and no estimate without one department. Nothing in the pages changes for a claim that is not confirmed. Published numbers stay
visible. Any change to this rule is a dated amendment at its end.
