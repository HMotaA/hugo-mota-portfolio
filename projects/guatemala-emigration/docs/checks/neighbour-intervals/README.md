# Is there an interval that keeps the 5% also when neighbours are alike?

**Exploratory, computed after** (2026-12-30). Rule: `RULE.md`, committed before any result; one dated amendment, for a fault found after the first tables were read (below). Corrected on 2026-12-31 after a cold audit: the first text claimed too much. Association, never cause.

## Verdict

**One of the four tried passes the rule, but only for neighbours that are alike in the way it assumes.** It is A, a random slope for the condition in a model that also has effects alike between neighbours. With every average association at zero and Holm over the 12
conditions, it reports something in at most 2.5% of plain datasets and 1.8% of hard ones, at every spread from 0 to 0.35, in
simulated worlds whose neighbours are alike in the way A assumes, or not at all. The recommended intervals reach 7.9% in the hard setting, the published ones 61.7%.

- **No power is lost on average:** a real condition passes Holm's first step in 29.6% (plain) and 25.9% (hard) of datasets, against 29.0% and 24.1% with the recommended intervals. **But not for every condition:**
  for the border distance in the hard setting it falls from 13.7% to 5.7%.
- **With other neighbours it holds only in part.** With a likeness that fades over 50 km, Holm stays at 4.0% and 3.9%, but A's single intervals for the distances to the capital and the border miss the truth in 9.5% to 14.7% of
  datasets. An outside check with 150 km (computed after, no rule) found 6.9% to 9.9% after Holm.
- **The other three fail.** B reports too much in 12 of 12 cells. C (CR2) and D keep Holm at 5% but their single intervals cover too little for some condition: 87.5% and 87.7% at worst, where the rule asks 93%.
- **On the real 12 conditions, still none survives Holm.** With A, the intervals of earlier emigration and the border distance include 0. The urban share's still excludes it, narrowly.
  **The distance to the capital newly excludes 0,** but only with A's own neighbour graph, and it is the condition for which A is least reliable.
- **No published number changes.** The intervals recommended by `../interval-coverage` stay on the study's pages; whether to replace them is a decision for its author.

## False findings

Percent of 2,000 datasets with any condition reported after Holm, with 95% Monte Carlo (Wilson) intervals. Every finding here is false. The limit for one cell is 6.0%. "Other" is the hard setting with
a correlation between municipalities that falls with distance, which no method assumes; it is not part of the pass rule.

| Setting, spread | Published | Recommended | A. Spatial slope | B. Spatial jackknife | C. CR2 | D. Between df |
|---|---|---|---|---|---|---|
| plain, 0 | 6.5 (5.5–7.6) | 1.2 (0.8–1.7) | 0.8 (0.5–1.2) | 7.0 (6.0–8.2) | 2.6 (1.9–3.3) | 0.6 (0.3–1.0) |
| plain, 0.05 | 6.2 (5.2–7.3) | 1.3 (0.8–1.8) | 0.8 (0.5–1.2) | 8.1 (7.0–9.4) | 3.2 (2.5–4.1) | 0.7 (0.4–1.1) |
| plain, 0.1 | 11.3 (9.9–12.7) | 1.3 (0.9–1.9) | 1.0 (0.6–1.5) | 7.4 (6.3–8.6) | 2.8 (2.1–3.6) | 0.8 (0.5–1.2) |
| plain, 0.17 | 22.8 (21.0–24.6) | 2.7 (2.1–3.5) | 1.5 (1.0–2.1) | 9.1 (7.9–10.4) | 3.9 (3.1–4.8) | 1.5 (1.1–2.1) |
| plain, 0.25 | 36.5 (34.4–38.6) | 3.2 (2.5–4.0) | 2.5 (1.9–3.2) | 9.3 (8.1–10.6) | 3.9 (3.1–4.8) | 2.2 (1.6–2.9) |
| plain, 0.35 | 51.6 (49.4–53.8) | 3.0 (2.3–3.8) | 1.9 (1.3–2.5) | 8.3 (7.2–9.6) | 3.1 (2.4–4.0) | 2.0 (1.5–2.7) |
| hard, 0 | 35.7 (33.6–37.8) | 7.6 (6.5–8.8) | 0.9 (0.6–1.4) | 7.8 (6.7–9.1) | 4.0 (3.2–4.9) | 5.7 (4.8–6.8) |
| hard, 0.05 | 36.7 (34.6–38.8) | 7.6 (6.5–8.8) | 1.1 (0.7–1.7) | 8.9 (7.7–10.2) | 3.9 (3.1–4.8) | 5.7 (4.7–6.7) |
| hard, 0.1 | 39.8 (37.7–42.0) | 7.9 (6.8–9.2) | 0.9 (0.6–1.4) | 9.1 (7.9–10.4) | 5.3 (4.4–6.4) | 5.8 (4.9–6.9) |
| hard, 0.17 | 45.1 (42.9–47.2) | 6.8 (5.8–8.0) | 1.4 (1.0–2.0) | 7.6 (6.5–8.8) | 4.1 (3.3–5.1) | 4.6 (3.8–5.6) |
| hard, 0.25 | 52.2 (50.0–54.3) | 5.8 (4.8–6.9) | 1.6 (1.1–2.2) | 7.2 (6.1–8.4) | 3.8 (3.0–4.7) | 4.5 (3.6–5.4) |
| hard, 0.35 | 61.7 (59.5–63.8) | 5.1 (4.2–6.1) | 1.8 (1.3–2.5) | 8.2 (7.0–9.4) | 3.9 (3.1–4.8) | 3.8 (3.0–4.7) |
| other, 0 | 48.6 (46.4–50.8) | 10.0 (8.7–11.3) | 4.0 (3.2–5.0) | 8.7 (7.5–10.0) | 4.0 (3.2–5.0) | 8.3 (7.1–9.5) |
| other, 0.17 | 56.8 (54.6–58.9) | 10.2 (8.9–11.6) | 3.9 (3.1–4.8) | 8.7 (7.5–10.0) | 5.4 (4.4–6.4) | 8.3 (7.2–9.6) |

## The rule, line by line

| Line | A | B | C | D |
|---|---|---|---|---|
| 1. At most 6.0% in each of 12 cells | yes, 2.5 at worst | **no**, 9.3 | yes, 5.3 | yes, 5.8 |
| 2. At most 5.4% on average, plain and hard | yes, 1.4 and 1.3 | **no**, 8.2 and 8.1 | yes, 3.2 and 4.2 | yes, 1.3 and 5.0 |
| 3. Average coverage at least 94%, none under 91.9% | yes, 96.3 and 94.5 | **no**, 93.8 and 91.1 | **no**, 94.0 and 87.5 | **no**, 93.9 and 87.7 |
| 4. Power at most 10 points under the recommended | yes | yes | yes | yes |
| Holm at most 6.0% with other neighbours, 50 km (not in the rule) | yes, 4.0 at worst | no, 8.7 | yes, 5.4 | no, 8.3 |
| Lowest single coverage there (not in the rule) | 85.3 | 90.3 | 89.8 | 81.2 |

- **Where C fails:** earlier emigration, which has one value per department. Alone, C rejects it in up to 12.5% of hard datasets.
- **Where D and the recommended intervals fail:** the distances to the capital and to the border, rejected alone in 9% to 13% of hard datasets (A: 4% to 5%).
- **A is cautious in the 12 cells of the rule:** its single intervals cover 96% to 97% on average, so it reports less than the 5% allowed.

## Power

Percent of 2,000 datasets in which the one real condition, at its published size, passes Holm's first step (p at most 0.05 / 12). Spread 0.17.

| Real condition, setting | Recommended | A | B | C | D |
|---|---|---|---|---|---|
| Urban share, −0.293, plain | 34.6 | 30.8 | 35.6 | 26.0 | 30.9 |
| Urban share, −0.293, hard | 39.9 | 46.6 | 50.3 | 28.6 | 35.0 |
| Border distance, −0.517, plain | 15.3 | 12.1 | 16.2 | 10.5 | 13.8 |
| Border distance, −0.517, hard | 13.7 | 5.7 | 14.3 | 5.7 | 12.6 |
| Earlier emigration, +0.717, plain | 37.1 | 46.0 | 37.2 | 34.6 | 31.9 |
| Earlier emigration, +0.717, hard | 18.9 | 25.3 | 18.3 | 17.0 | 15.3 |

A finds the urban share a little less often in the plain setting (30.8% against 34.6%) and earlier emigration more often in both. Power is low with every method, so "none survives Holm" stays weak evidence
that nothing is there.

## The real 12 conditions

Exploratory, computed after. Estimates per SD, 95% intervals.

| Condition | Recommended | p | Holm | A. Spatial slope | p | Holm |
|---|---|---|---|---|---|---|
| Urban share | −0.22 (−0.42 to −0.01) | 0.039 | 0.43 | −0.22 (−0.41 to −0.04) | 0.024 | 0.28 |
| Distance to the capital | +0.04 (−0.36 to +0.43) | 0.849 | 1.00 | +0.63 (+0.06 to +1.20) | 0.034 | 0.37 |
| Education | +0.32 (−0.04 to +0.67) | 0.077 | 0.69 | +0.25 (−0.05 to +0.54) | 0.095 | 0.95 |
| Maya language | −0.51 (−1.23 to +0.20) | 0.148 | 1.00 | −0.41 (−0.95 to +0.14) | 0.129 | 1.00 |
| Housing | −0.17 (−0.50 to +0.16) | 0.292 | 1.00 | −0.20 (−0.50 to +0.09) | 0.155 | 1.00 |
| Services | +0.23 (−0.04 to +0.51) | 0.089 | 0.71 | +0.16 (−0.09 to +0.42) | 0.185 | 1.00 |
| Labour | +0.06 (−0.17 to +0.29) | 0.603 | 1.00 | +0.10 (−0.09 to +0.29) | 0.275 | 1.00 |
| Earlier emigration 1992–2002 | +0.72 (+0.02 to +1.41) | 0.044 | 0.44 | +0.20 (−0.25 to +0.65) | 0.357 | 1.00 |
| Farm work | +0.09 (−0.11 to +0.29) | 0.338 | 1.00 | +0.06 (−0.11 to +0.24) | 0.435 | 1.00 |
| Maya self-identification | −0.40 (−1.03 to +0.23) | 0.198 | 1.00 | −0.15 (−0.60 to +0.30) | 0.484 | 1.00 |
| Distance to the Mexican border | −0.53 (−1.01 to −0.05) | 0.032 | 0.39 | −0.18 (−0.82 to +0.46) | 0.559 | 1.00 |
| Age structure | +0.14 (−0.11 to +0.38) | 0.249 | 1.00 | +0.04 (−0.16 to +0.25) | 0.654 | 1.00 |

- **What would change in the reading:** three recommended intervals exclude 0: the border distance, which `../interval-coverage` already withdrew, the urban share and earlier emigration. With A, two do: the urban share, and the distance to the capital, which was near 0
  before. With 12 looks and no finding after Holm, that new one is no finding.
- **Earlier emigration goes from +0.72 to +0.20.** This need not mean that the first was wrong. A map-like condition and a map-like term compete for the same pattern, and part of a true association can go to the
  neighbours. The simulation does not test that: its neighbour effects are drawn without regard to the conditions.
- **The border distance also moved,** from −0.53 to −0.18, and its interval is wider. For it, low power is as good an explanation as neighbours: A would find a true −0.52 alone in only 35% of hard datasets. An interval that includes 0 does not
  show that the association is absent.
- **The real data have strong likeness between neighbours,** so the plain rates should not be relied on. They do not show that it has the form A assumes: a likeness that fades with distance fits somewhat better (`audit/kernels.txt`).

### The same model with other kinds of neighbours

By the cold auditor's own program (`audit/real_kernels.csv`), exploratory, computed after. **The urban share excludes 0 with all three kinds, narrowly, and passes Holm with none;** the lowest p after Holm over the three kinds is 0.28.
Earlier emigration and the border distance include 0 with all three. The distance to the capital excludes 0 only with A's graph. Education is at the edge: it just excludes 0 at 50 km.

| Condition | A's graph | Fading over 50 km | Fading over 150 km |
|---|---|---|---|
| Urban share | −0.22 (−0.41 to −0.04) | −0.20 (−0.40 to −0.01) | −0.21 (−0.40 to −0.03) |
| Earlier emigration 1992–2002 | +0.20 (−0.25 to +0.65) | +0.32 (−0.14 to +0.77) | +0.21 (−0.25 to +0.68) |
| Distance to the Mexican border | −0.18 (−0.82 to +0.46) | −0.26 (−0.94 to +0.42) | −0.17 (−1.06 to +0.72) |
| Distance to the capital | +0.63 (+0.06 to +1.20) | +0.20 (−0.45 to +0.85) | +0.23 (−0.66 to +1.12) |

## Methods

- **Simulator:** `../holm-spread/study.py`, with fresh seeds. Hard: municipality effects from an intrinsic autoregression on the 5-nearest-neighbour graph, slopes from a t with 3 degrees of freedom. Other: a
  correlation of exp(-distance / 50 km) in place of the graph.
- **A, `spatial_slope`:** linear mixed model on the working values of the published binomial fit (penalised quasi-likelihood, one step), with department intercepts, a department slope for the condition, independent
  municipality effects and the intrinsic autoregression. Variances by restricted maximum likelihood (REML), average-information Newton steps, L-BFGS-B if they stop. Student's t with Satterthwaite degrees of freedom, at most the between-department
  ones (10 to 15); in practice nearly always that cap, and in all 12 real tests.
- **B, `spatial_jackknife`:** the same without the slope; delete-one-department jackknife with the variances held, t on 17.
- **C, `cr2`:** Bell-McCaffrey CR2 by department on the published fit, Satterthwaite degrees of freedom.
- **D, `between_df`:** the recommended errors, t on the between-department degrees of freedom.
- **Published and recommended:** as in `../holm-spread`.

## Checks

- **Reproduction first:** on the seeds of `../holm-spread`, this program gives the published intervals' 35.0% and the recommended ones' 7.2, 6.8, 7.4, 7.3, 6.3 and 5.5% back exactly (18,000 datasets). The fits are that check's code, so this proves the wiring, not
  the model. On fresh seeds all 24 rates agree (`reproduction.csv`).
- **Real data:** the published and recommended fits come back within 0.0004, the known CR2 interval within 0.005, and the linearised slope model without neighbours is within 0.003 of the full fit (`real_data_check.csv`).
- **mgcv, a second program,** fits A in full for the urban share and the border distance: estimates within 0.001, errors within 0.003 (`second_fit.csv`).
- **Planted methods, both fail as they must:** the jackknife with 1/18 reports something in 99.9% of datasets at worst, the published intervals in 61.7%.
- **A fault, found after the results were read:** in 15 of 32,000 datasets one step had not reached its answer and was not flagged, which gave absurd estimates for A, B and C. It was fixed and the 15 parts that held them were run again. No verdict changed
  and no rate moved by more than 0.1 points (`verdicts_before_the_fix.csv`).
- **A cold audit** (2026-12-31, another agent, its own program): every figure of the tables recomputed with no difference, and A's 12 real estimates given back. Its simulations are outside the rule:

  | World, spread 0.17 | Datasets | Any false finding after Holm, % | Capital alone, % | Border alone, % |
  |---|---|---|---|---|
  | The hard setting (here: 1.4) | 1,676 | 1.6 (1.1–2.3) | 3.2 | 4.1 |
  | Fading over 150 km, the SDs of the rule | 1,676 | 9.9 (8.6–11.4) | 21.7 | 18.1 |
  | Fading over 150 km, SDs fitted to the real data | 882 | 6.9 (5.4–8.8) | 16.1 | 15.1 |
  | Fading over 50 km, SDs fitted to the real data | 882 | 2.7 (1.8–4.0) | 10.3 | 7.5 |

  Its scripts and outputs are in `audit/`: `mysim.txt` holds the first and last lines of its log, `kernels.txt` was made again from its script, and `real_kernels.csv` came back with the same bytes.
- **Seen before the judged run:** A's real results for the urban share and the border distance, in the planned comparison with mgcv. No limit or setting changed after it.
- **Fits that did not converge:** at most 20 of 2,000 datasets in a cell, only in the recommended intervals and D. They were kept. For A, B and C, in the parts not run again, the step for the working values was checked by comparing estimates, not by its flag.

## Limits

- **A has an advantage:** its neighbour graph is the one the hard setting draws from. With other kinds it holds only in part (above).
- **Not tested:** slopes alike between neighbouring departments, which no interval repaired before, a missing condition that follows the map, and neighbour effects related to the conditions.
- **Power** was measured for three conditions, one at a time, at one spread. Only the average over the three was held to the rule.
- **"None of the others" means these three,** not that no other method would pass. The wild cluster bootstrap was not tried here.
- The rule expected 95% Monte Carlo errors of about 1 point for a rate of 5%, and that is what 2,000 datasets give.

## Run it

From the project root, with `OPENBLAS_NUM_THREADS=1`: `intervals.py check WORK`, `reproduce WORK`, `simulate WORK` (under 2 hours with 4 processes on a busy Mac, resumable; no new part after 20:00 local time),
`tables WORK`, `real WORK`; for mgcv, `frame WORK`, then `Rscript second_fit.R WORK second_fit.csv`. Test: `tests/test_neighbour_intervals.py`.
