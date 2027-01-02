# Do the study's intervals do what they claim with 18 departments?

**Descriptive, computed after** (2026-12-26). The Part 2 results were already known. The plan and script were committed
before the main run (`PLAN.md`, commit b089148); the rules below are the plan's.

## Verdict

**Updated by the second addendum (below):** the random slope stands for the urban share and education, not for the border
distance. No interval here is wide enough if neighbouring departments have alike slopes, or if a condition is missing.

**For the urban share, trust the random-slope interval with t on 17 degrees of freedom: −0.22 (−0.42 to −0.01),
p = 0.039.** By the rule fixed in the plan (coverage of 93% to 97% at an SD of slopes of 0.15 and 0.3), three of the
five intervals hold: this one, the jackknife and CR2. This one has the most power.
It also held on data its own model did not generate (below).

- **The published interval, −0.29 (−0.43 to −0.15), is right only if every department has the same slope.** It then
  covers 94.9%. With slopes that differ by a standard deviation (SD) of 0.15 it covers 90.0%, and with 0.3, 78.2%. Its
  false-positive rate goes from 4.8% to 9.5% and 21.3%, against the 5% it claims.
- **Do slopes differ?** The real data gave an SD of 0.24. With equal slopes, an estimate that large came up in about 5% of
  simulations; with a true SD of 0.15, in 18%; with 0.3, in 65%. So equal slopes are unlikely, though not ruled out.
- **The jackknife (t on 17) is about right for the urban share, not too wide:** it covers 93.2% to 94.3%, so it is slightly
  too narrow if anything. It has less power than the random slope: 65.0% against 72.0% at an SD of 0.3.
- **The random slope with z,** as the later check computed it, is slightly too narrow: 92.0% at an SD of 0.3.
- **The study could miss an effect of this size.** At an SD of 0.3, the trusted interval has 72.0%
  power for an effect the size of the published one; at 0.5, 46.6%.

**For earlier emigration, the jackknife is somewhat too wide, with 17 or 12 degrees of freedom.** Its standard error is about
20% larger than the real spread of the estimate. It covers 95.6% to 97.3%, and its false positives are 2.4% to 3.8%, not
5%. The published z interval is slightly too narrow (89.4% to 92.8%), because it ignores that only 12 degrees of freedom
are left between departments. CR2 is the only one within 1 point of 95% at every SD: 94.3% to 95.5%. On the real data it gives +0.72
(+0.09 to +1.34), p = 0.030 (`border_cr2.csv`). With t on 12, the model-based interval is +0.72 (+0.27 to +1.16), and it holds up to an
SD of 0.3. The real data cannot show the SD here, since each department has one value.

## Results

Percent of 5,000 simulated datasets, with 95% Monte Carlo (Wilson) intervals. "Coverage" and "Power" use a true effect the
size of the urban share (−0.293 for the urban share, +0.293 for earlier emigration). "False positives" use a true effect
of 0. The last column is power for earlier emigration's own published size, +0.717. An interval that is too narrow has high
power only because it also finds effects that are not there.

| Condition | Interval | SD of slopes | Coverage (should be 95) | False positives (should be 5) | Power at 0.29 | Power at 0.72 |
|---|---|---|---|---|---|---|
| Urban share | model-based, z (published) | 0 | 94.9 (94.2–95.5) | 4.8 (4.2–5.4) | 98.3 (97.9–98.6) |  |
| Urban share | model-based, z (published) | 0.15 | 90.0 (89.1–90.8) | 9.5 (8.7–10.4) | 95.8 (95.2–96.3) |  |
| Urban share | model-based, z (published) | 0.3 | 78.2 (77.0–79.3) | 21.3 (20.1–22.4) | 89.2 (88.3–90.0) |  |
| Urban share | model-based, z (published) | 0.5 | 63.3 (61.9–64.6) | 37.9 (36.6–39.3) | 78.4 (77.2–79.5) |  |
| Urban share | jackknife, t17 (later check) | 0 | 94.3 (93.7–94.9) | 5.2 (4.7–5.9) | 95.7 (95.1–96.2) |  |
| Urban share | jackknife, t17 (later check) | 0.15 | 93.9 (93.2–94.5) | 5.6 (5.0–6.3) | 87.3 (86.3–88.2) |  |
| Urban share | jackknife, t17 (later check) | 0.3 | 93.4 (92.7–94.1) | 5.9 (5.3–6.6) | 65.0 (63.6–66.3) |  |
| Urban share | jackknife, t17 (later check) | 0.5 | 93.2 (92.5–93.9) | 6.5 (5.9–7.3) | 37.9 (36.6–39.3) |  |
| Urban share | random slope, z (later check) | 0 | 95.7 (95.1–96.2) | 4.0 (3.5–4.5) | 96.9 (96.4–97.3) |  |
| Urban share | random slope, z (later check) | 0.15 | 93.6 (92.9–94.3) | 6.0 (5.4–6.7) | 91.7 (90.9–92.4) |  |
| Urban share | random slope, z (later check) | 0.3 | 92.0 (91.2–92.7) | 6.8 (6.1–7.5) | 76.8 (75.6–77.9) |  |
| Urban share | random slope, z (later check) | 0.5 | 93.0 (92.3–93.7) | 7.0 (6.3–7.7) | 52.3 (51.0–53.7) |  |
| Urban share | random slope, t17 | 0 | 97.2 (96.7–97.6) | 2.7 (2.3–3.2) | 95.3 (94.7–95.9) |  |
| Urban share | random slope, t17 | 0.15 | 95.5 (94.9–96.0) | 4.4 (3.8–5.0) | 89.2 (88.3–90.0) |  |
| Urban share | random slope, t17 | 0.3 | 94.1 (93.5–94.8) | 5.2 (4.6–5.8) | 72.0 (70.8–73.3) |  |
| Urban share | random slope, t17 | 0.5 | 94.6 (93.9–95.2) | 5.3 (4.7–6.0) | 46.6 (45.2–48.0) |  |
| Urban share | CR2, Satterthwaite t | 0 | 95.0 (94.4–95.6) | 4.5 (4.0–5.2) | 95.1 (94.4–95.6) |  |
| Urban share | CR2, Satterthwaite t | 0.15 | 94.7 (94.0–95.3) | 4.9 (4.4–5.6) | 86.3 (85.3–87.2) |  |
| Urban share | CR2, Satterthwaite t | 0.3 | 94.1 (93.4–94.7) | 5.4 (4.8–6.1) | 63.1 (61.8–64.5) |  |
| Urban share | CR2, Satterthwaite t | 0.5 | 93.8 (93.1–94.4) | 6.2 (5.5–6.9) | 36.6 (35.3–37.9) |  |
| Earlier emigration | model-based, z (published) | 0 | 92.8 (92.1–93.5) | 7.5 (6.8–8.3) | 32.2 (30.9–33.5) | 93.1 (92.4–93.8) |
| Earlier emigration | model-based, z (published) | 0.15 | 92.1 (91.3–92.8) | 7.1 (6.5–7.9) | 32.8 (31.6–34.2) | 92.4 (91.6–93.1) |
| Earlier emigration | model-based, z (published) | 0.3 | 92.1 (91.3–92.8) | 8.7 (7.9–9.5) | 29.3 (28.1–30.6) | 89.4 (88.5–90.2) |
| Earlier emigration | model-based, z (published) | 0.5 | 89.4 (88.5–90.2) | 10.0 (9.2–10.8) | 27.6 (26.4–28.9) | 81.8 (80.7–82.8) |
| Earlier emigration | model-based, t12 | 0 | 95.2 (94.6–95.8) | 5.1 (4.5–5.7) | 25.6 (24.4–26.8) | 90.0 (89.1–90.8) |
| Earlier emigration | model-based, t12 | 0.15 | 94.9 (94.2–95.5) | 4.8 (4.3–5.5) | 26.0 (24.8–27.2) | 88.5 (87.6–89.4) |
| Earlier emigration | model-based, t12 | 0.3 | 94.5 (93.8–95.1) | 6.2 (5.5–6.9) | 23.2 (22.1–24.4) | 84.9 (83.9–85.9) |
| Earlier emigration | model-based, t12 | 0.5 | 92.3 (91.5–93.0) | 7.2 (6.5–7.9) | 21.7 (20.6–22.8) | 75.9 (74.7–77.1) |
| Earlier emigration | jackknife, t17 (later check) | 0 | 97.0 (96.5–97.4) | 3.3 (2.8–3.8) | 16.7 (15.7–17.8) | 77.8 (76.6–78.9) |
| Earlier emigration | jackknife, t17 (later check) | 0.15 | 96.9 (96.4–97.4) | 2.8 (2.4–3.3) | 17.4 (16.4–18.5) | 74.9 (73.7–76.1) |
| Earlier emigration | jackknife, t17 (later check) | 0.3 | 96.7 (96.2–97.2) | 3.6 (3.1–4.1) | 15.0 (14.1–16.1) | 69.3 (68.0–70.6) |
| Earlier emigration | jackknife, t17 (later check) | 0.5 | 95.6 (95.0–96.1) | 3.8 (3.3–4.4) | 13.1 (12.2–14.0) | 57.7 (56.3–59.1) |
| Earlier emigration | jackknife, t12 | 0 | 97.3 (96.9–97.8) | 2.9 (2.5–3.4) | 15.3 (14.3–16.3) | 75.5 (74.2–76.6) |
| Earlier emigration | jackknife, t12 | 0.15 | 97.2 (96.7–97.6) | 2.4 (2.0–2.8) | 15.5 (14.6–16.6) | 72.3 (71.1–73.6) |
| Earlier emigration | jackknife, t12 | 0.3 | 97.1 (96.6–97.6) | 3.1 (2.7–3.7) | 13.6 (12.7–14.6) | 67.2 (65.9–68.5) |
| Earlier emigration | jackknife, t12 | 0.5 | 96.2 (95.6–96.7) | 3.5 (3.0–4.0) | 11.9 (11.0–12.8) | 55.1 (53.8–56.5) |
| Earlier emigration | CR2, Satterthwaite t | 0 | 95.5 (94.8–96.0) | 4.6 (4.1–5.2) | 21.6 (20.5–22.8) | 84.5 (83.4–85.4) |
| Earlier emigration | CR2, Satterthwaite t | 0.15 | 95.2 (94.6–95.8) | 4.4 (3.9–5.0) | 23.0 (21.9–24.2) | 82.4 (81.4–83.5) |
| Earlier emigration | CR2, Satterthwaite t | 0.3 | 95.0 (94.4–95.6) | 5.0 (4.4–5.7) | 19.2 (18.2–20.4) | 76.6 (75.4–77.8) |
| Earlier emigration | CR2, Satterthwaite t | 0.5 | 94.3 (93.6–94.9) | 5.6 (5.0–6.3) | 16.8 (15.8–17.8) | 65.4 (64.1–66.7) |

All arms, with bias, widths, the jackknife with t on 12 for the urban share and the sensitivity arms: `coverage.csv`.

## Data the random-slope model did not generate (2026-12-26)

A statistician who refereed the work pointed out that the simulation above partly favours the random slope, because it
draws data from that same model. The addendum to `PLAN.md` (commit 01c45bc) fixed five new arms and what would withdraw the
recommendation, before any was run: random-slope coverage under 93% in any of arms 1 to 4. Descriptive, computed after.

**The recommendation stands.** The random slope with t on 17 covers 94.3% to 95.1% in all five arms. The jackknife (93.6%
to 94.5%) and CR2 (94.2% to 94.9%) also hold, with less power: with all three problems together, 80.8% for the random
slope against 74.0% and 73.2%. The published interval covers 81.5% to 85.5%, and its false positives are 14.1% to 18.7%.

Percent of simulated datasets, with 95% Monte Carlo intervals. The SD of slopes is 0.24, the data's estimate. Coverage pools a
true effect of 0 and one of −0.293 (4,000 datasets); false positives and power have 2,000 each.

| Arm | Interval | Coverage (should be 95) | False positives (should be 5) | Power |
|---|---|---|---|---|
| 0. Plain, reference | model-based, z (published) | 83.3 (82.1–84.4) | 16.2 (14.7–17.9) | 91.7 (90.4–92.8) |
| 0. Plain, reference | jackknife, t17 | 93.8 (93.0–94.5) | 6.3 (5.3–7.5) | 73.2 (71.3–75.1) |
| 0. Plain, reference | random slope, t17 | 94.3 (93.5–95.0) | 5.7 (4.8–6.8) | 79.4 (77.6–81.1) |
| 0. Plain, reference | CR2, Satterthwaite t | 94.2 (93.4–94.9) | 6.0 (5.0–7.1) | 72.2 (70.1–74.1) |
| 1. Neighbours correlated | model-based, z (published) | 81.5 (80.2–82.6) | 18.7 (17.1–20.5) | 91.5 (90.2–92.6) |
| 1. Neighbours correlated | jackknife, t17 | 94.2 (93.4–94.9) | 5.2 (4.4–6.3) | 70.1 (68.1–72.1) |
| 1. Neighbours correlated | random slope, t17 | 94.4 (93.6–95.1) | 5.8 (4.9–6.9) | 78.8 (77.0–80.5) |
| 1. Neighbours correlated | CR2, Satterthwaite t | 94.6 (93.9–95.3) | 4.9 (4.0–5.9) | 68.8 (66.7–70.7) |
| 2. Heavy-tailed slopes | model-based, z (published) | 85.5 (84.4–86.6) | 14.1 (12.6–15.6) | 92.4 (91.2–93.5) |
| 2. Heavy-tailed slopes | jackknife, t17 | 94.0 (93.3–94.7) | 6.0 (5.0–7.1) | 78.5 (76.6–80.2) |
| 2. Heavy-tailed slopes | random slope, t17 | 95.1 (94.4–95.7) | 4.8 (4.0–5.9) | 81.5 (79.7–83.1) |
| 2. Heavy-tailed slopes | CR2, Satterthwaite t | 94.8 (94.0–95.4) | 5.3 (4.4–6.4) | 77.0 (75.2–78.8) |
| 3. Other slopes vary | model-based, z (published) | 83.5 (82.3–84.6) | 15.8 (14.3–17.5) | 91.9 (90.6–93.0) |
| 3. Other slopes vary | jackknife, t17 | 93.6 (92.8–94.3) | 6.3 (5.3–7.5) | 71.2 (69.2–73.2) |
| 3. Other slopes vary | random slope, t17 | 94.3 (93.5–95.0) | 5.5 (4.5–6.5) | 78.2 (76.3–79.9) |
| 3. Other slopes vary | CR2, Satterthwaite t | 94.2 (93.4–94.9) | 5.8 (4.8–6.9) | 70.0 (67.9–71.9) |
| 4. All three | model-based, z (published) | 82.2 (81.0–83.3) | 18.6 (16.9–20.3) | 92.3 (91.0–93.4) |
| 4. All three | jackknife, t17 | 94.5 (93.7–95.2) | 5.6 (4.7–6.7) | 74.0 (72.1–75.9) |
| 4. All three | random slope, t17 | 94.6 (93.9–95.3) | 5.7 (4.8–6.8) | 80.8 (79.0–82.5) |
| 4. All three | CR2, Satterthwaite t | 94.9 (94.2–95.5) | 5.3 (4.4–6.4) | 73.2 (71.2–75.1) |

- **Neighbours:** all the municipality variance follows the 5-nearest-neighbour graph. The fitted municipality effects
  then have an average Moran's I of 0.17, the same as the real urban model on that graph. An average of 0.20 could not be
  reached with this process.
- **Heavy tails:** slopes from a t with 3 degrees of freedom. **Other slopes:** those of earlier emigration and the two
  distances also vary by department, each with an SD of 0.24.
- No fit failed. The average error of every estimate is below 0.01. A second path, by p-values, gives the same table.
- What these arms left untested is in the next section.

### The recommended interval on every condition

Random slope with t on 17 for 11 conditions, and the jackknife with t on 17 for earlier emigration, which has one value per
department. Holm over the 12. Computed from `../cluster-intervals/part2_departments.csv`; values in
`recommended_intervals.csv`.

| Condition | Estimate (95% interval) | p | Holm |
|---|---|---|---|
| Distance to the Mexican border | −0.53 (−1.01 to −0.05) | 0.032 | 0.39 |
| Urban share | −0.22 (−0.42 to −0.01) | 0.039 | 0.43 |
| Earlier emigration 1992–2002 (jackknife) | +0.72 (+0.02 to +1.41) | 0.044 | 0.44 |
| Education | +0.32 (−0.04 to +0.67) | 0.077 | 0.69 |
| Services | +0.23 (−0.04 to +0.51) | 0.089 | 0.71 |
| Maya language | −0.51 (−1.23 to +0.20) | 0.148 | 1.00 |
| Maya self-identification | −0.40 (−1.03 to +0.23) | 0.198 | 1.00 |
| Age structure | +0.14 (−0.11 to +0.38) | 0.250 | 1.00 |
| Housing | −0.17 (−0.50 to +0.16) | 0.292 | 1.00 |
| Farm work | +0.09 (−0.11 to +0.29) | 0.338 | 1.00 |
| Labour | +0.06 (−0.17 to +0.29) | 0.603 | 1.00 |
| Distance to the capital | +0.04 (−0.36 to +0.43) | 0.848 | 1.00 |

Three intervals exclude 0: the border distance, the urban share and earlier emigration. **None of the 12 survives the
Holm adjustment.** The next section withdraws the random slope for the border distance; with CR2 its interval includes 0.

## What the first addendum left untested (2026-12-26)

Second addendum to `PLAN.md` (commit a274bdc, before these arms ran; the plain and "all three" urban arms repeat and extend
the first addendum's). Descriptive, computed after. 3,600 datasets per arm and true slope, stopped by the clock at 12:00 as
planned, short of the 5,000 aimed for. Sixth interval: the wild cluster bootstrap of `../urban-shape`.

**Verdict by condition**

| Condition | Interval to trust | On the real data | Why |
|---|---|---|---|
| Urban share | random slope, t17: **stands** | −0.22 (−0.42 to −0.01), p = 0.039 | holds in both arms, with the most power |
| Education | random slope, t17: **stands** | +0.32 (−0.04 to +0.67), p = 0.077 | holds in both arms, with the most power |
| Distance to the Mexican border | CR2: **the random slope is withdrawn** | −0.52 (−1.21 to +0.18), p = 0.13 | with all three problems the random slope covers 90.1%; only CR2 (93.5%) holds in both arms, and the jackknife (93.0%) and the bootstrap (92.9%) miss the 93% line by a hair |

So the border distance's interval no longer excludes 0. Its random-slope interval (−1.01 to −0.05) should not be used.

**Two things no interval repairs:**
- **Slopes alike in neighbouring departments make every interval too narrow.** With a correlation of 0.3 between adjoining
  departments the random slope covers 85.9%. With 0.6 it covers 71.4%. The bootstrap covers 0.6 and 0.4 points more. No
  interval repairs this, so by the plan's rule the random slope stays for the urban share. The real data cannot say how
  alike slopes are. This concerns the average slope of a wider population of departments: for the
  average of the study's own departments, the random slope still covers 97.6% and 96.6%.
- **A missing condition biases the estimate itself** (below).

### Results by arm

Percent, with 95% Monte Carlo intervals. Coverage pools a true effect of 0 and one of the published size (7,200 datasets).

| Arm | Interval | Coverage (should be 95) | False positives (should be 5) | Power |
|---|---|---|---|---|
| Urban share, plain | published, z | 83.5 (82.6–84.3) | 15.9 (14.7–17.1) | 91.8 (90.9–92.7) |
| Urban share, plain | jackknife, t17 | 93.7 (93.1–94.2) | 6.3 (5.5–7.1) | 73.8 (72.3–75.2) |
| Urban share, plain | random slope, t17 | 94.5 (93.9–95.0) | 5.4 (4.7–6.2) | 79.7 (78.4–81.0) |
| Urban share, plain | CR2 | 94.3 (93.7–94.8) | 5.8 (5.0–6.6) | 72.7 (71.2–74.1) |
| Urban share, plain | wild bootstrap | 95.1 (94.5–95.5) | 4.9 (4.2–5.6) | 71.7 (70.2–73.1) |
| Urban share, all three | published, z | 82.3 (81.4–83.2) | 18.0 (16.8–19.3) | 91.6 (90.6–92.4) |
| Urban share, all three | jackknife, t17 | 94.3 (93.7–94.8) | 5.7 (5.0–6.5) | 73.6 (72.1–75.0) |
| Urban share, all three | random slope, t17 | 94.8 (94.2–95.3) | 5.6 (4.9–6.4) | 80.2 (78.9–81.5) |
| Urban share, all three | CR2 | 94.7 (94.1–95.2) | 5.5 (4.8–6.3) | 72.7 (71.2–74.2) |
| Urban share, all three | wild bootstrap | 94.8 (94.3–95.3) | 5.4 (4.7–6.2) | 72.5 (71.0–73.9) |
| Urban share, alike slopes 0.3 | published, z | 71.1 (70.0–72.1) | 28.7 (27.2–30.2) | 85.9 (84.7–87.0) |
| Urban share, alike slopes 0.3 | jackknife, t17 | 84.4 (83.5–85.2) | 16.2 (15.0–17.4) | 71.9 (70.4–73.3) |
| Urban share, alike slopes 0.3 | random slope, t17 | 85.9 (85.1–86.7) | 14.3 (13.2–15.5) | 74.9 (73.4–76.3) |
| Urban share, alike slopes 0.3 | CR2 | 85.4 (84.6–86.2) | 15.1 (13.9–16.3) | 70.6 (69.1–72.1) |
| Urban share, alike slopes 0.3 | wild bootstrap | 86.5 (85.7–87.3) | 13.8 (12.7–14.9) | 69.9 (68.4–71.4) |
| Urban share, alike slopes 0.6 | published, z | 58.4 (57.3–59.5) | 42.8 (41.2–44.4) | 79.4 (78.1–80.7) |
| Urban share, alike slopes 0.6 | jackknife, t17 | 69.0 (67.9–70.0) | 31.5 (30.0–33.1) | 70.6 (69.1–72.0) |
| Urban share, alike slopes 0.6 | random slope, t17 | 71.4 (70.4–72.4) | 29.6 (28.1–31.1) | 71.7 (70.2–73.1) |
| Urban share, alike slopes 0.6 | CR2 | 70.5 (69.4–71.5) | 30.0 (28.5–31.5) | 69.6 (68.1–71.1) |
| Urban share, alike slopes 0.6 | wild bootstrap | 71.8 (70.8–72.9) | 28.9 (27.4–30.4) | 68.8 (67.3–70.3) |
| Education, plain | published, z | 67.6 (66.5–68.7) | 31.9 (30.4–33.5) | 58.1 (56.5–59.7) |
| Education, plain | jackknife, t17 | 93.2 (92.5–93.7) | 6.8 (6.0–7.6) | 21.2 (19.9–22.6) |
| Education, plain | random slope, t17 | 94.6 (94.0–95.1) | 5.4 (4.7–6.1) | 23.8 (22.4–25.2) |
| Education, plain | CR2 | 94.1 (93.5–94.6) | 5.8 (5.1–6.6) | 19.4 (18.2–20.7) |
| Education, plain | wild bootstrap | 94.6 (94.1–95.1) | 5.4 (4.7–6.2) | 18.4 (17.2–19.7) |
| Education, all three | published, z | 68.3 (67.2–69.4) | 31.7 (30.2–33.2) | 56.8 (55.1–58.4) |
| Education, all three | jackknife, t17 | 94.2 (93.7–94.7) | 5.2 (4.6–6.0) | 22.5 (21.2–23.9) |
| Education, all three | random slope, t17 | 94.6 (94.0–95.1) | 5.1 (4.5–5.9) | 26.2 (24.8–27.7) |
| Education, all three | CR2 | 95.0 (94.4–95.5) | 4.6 (3.9–5.3) | 20.8 (19.5–22.1) |
| Education, all three | wild bootstrap | 94.9 (94.3–95.3) | 4.8 (4.1–5.5) | 21.6 (20.3–23.0) |
| Border distance, plain | published, z | 93.0 (92.4–93.6) | 7.1 (6.3–8.0) | 66.3 (64.7–67.8) |
| Border distance, plain | jackknife, t17 | 94.2 (93.7–94.8) | 5.7 (5.0–6.5) | 53.1 (51.5–54.8) |
| Border distance, plain | random slope, t17 | 96.4 (95.9–96.8) | 3.6 (3.1–4.3) | 54.8 (53.1–56.4) |
| Border distance, plain | CR2 | 94.7 (94.2–95.2) | 5.3 (4.6–6.1) | 51.9 (50.3–53.5) |
| Border distance, plain | wild bootstrap | 94.5 (94.0–95.0) | 5.6 (4.9–6.4) | 50.8 (49.1–52.4) |
| Border distance, all three | published, z | 73.5 (72.5–74.5) | 26.1 (24.6–27.5) | 61.8 (60.2–63.4) |
| Border distance, all three | jackknife, t17 | 93.0 (92.4–93.5) | 6.9 (6.1–7.8) | 29.4 (28.0–30.9) |
| Border distance, all three | random slope, t17 | 90.1 (89.4–90.8) | 9.9 (8.9–10.9) | 36.8 (35.3–38.4) |
| Border distance, all three | CR2 | 93.5 (92.9–94.0) | 6.4 (5.6–7.2) | 28.9 (27.4–30.4) |
| Border distance, all three | wild bootstrap | 92.9 (92.3–93.4) | 7.0 (6.2–7.9) | 29.8 (28.3–31.3) |

Power is low for education (26.2% at best) and the border distance (28.9% with CR2, all three), so an interval that includes
0 says little about whether they matter.

### A missing condition that follows the map

A smooth condition the model does not hold, correlated r with the urban share within departments. True slope 0:

| r, and how much it moves the estimate | Its effect per SD (log-odds) | Average published estimate | Average random-slope estimate | Published interval covers 0 | Random slope covers 0 | Bootstrap covers 0 |
|---|---|---|---|---|---|---|
| 0.3, a third | 0.24 | −0.09 | −0.09 | 67.6 (66.1–69.1) | 86.3 (85.2–87.4) | 87.6 (86.5–88.6) |
| 0.3, all of it | 0.73 | −0.29 | −0.28 | 8.7 (7.8–9.6) | 25.9 (24.5–27.3) | 33.1 (31.6–34.6) |
| 0.5, all of it | 0.44 | −0.29 | −0.27 | 7.6 (6.7–8.5) | 25.2 (23.8–26.6) | 31.0 (29.5–32.6) |

- **A missing condition can produce the published −0.29 from a true slope of 0,** if its effect is 0.73 per SD at r 0.3,
  0.44 at r 0.5 or 0.33 at r 0.65. The largest published effect per SD within departments is 0.22 (the urban share's own),
  then education's 0.18. **No measured condition is that strong.** That does not make a
  missing one impossible, and income is not measured.
- **Moving the estimate by a third is within reach:** at r 0.65, the correlation services has, it takes 0.11, as much as
  several measured conditions have. The random slope then has a false-positive rate of 13.7% in the case tested (r 0.3).

### Holm over the 12 conditions

Each dataset is tested as the study does (random slope with t17 for 11 conditions, jackknife for earlier emigration). "Four" are
the urban share, earlier emigration, education and the border distance, at their published sizes. "Hard" adds
correlated neighbours and heavy-tailed slopes (3,500 datasets).

| Conditions that are real | Test | Any false finding, % (should be 5 or less) | At least one real one found, % | Real ones found, average |
|---|---|---|---|---|
| None | recommended | 2.6 (2.1–3.2) |  |  |
| None | published | 22.0 (20.7–23.4) |  |  |
| Four | recommended | 1.1 (0.8–1.4) | 62.2 (60.6–63.8) | 0.9 |
| Four | published | 12.1 (11.1–13.2) | 96.6 (95.9–97.1) | 2.2 |
| All 12 | recommended |  | 62.6 (61.0–64.1) | 0.9 |
| All 12 | published |  | 97.6 (97.0–98.0) | 2.7 |
| None, hard | recommended | 6.8 (6.0–7.7) |  |  |
| None, hard | published | 45.9 (44.3–47.6) |  |  |
| Four, hard | recommended | 2.8 (2.3–3.4) | 58.8 (57.2–60.4) | 0.8 |
| Four, hard | published | 27.5 (26.1–29.0) | 94.8 (94.0–95.5) | 2.0 |

- **Holm keeps its promise in the ordinary case** (2.6%) and goes slightly over in the hard one (6.8%). With the
  published intervals it does not: 22.0% and 45.9%.
- **"None" means that every average association is zero,** not that there is nothing: the associations of 11 conditions still differ by department, with an assumed SD of 0.17 each (`PLAN.md`, last addendum).
- **The false findings depend on that spread, and on how alike neighbours are** (added 2026-12-29, the second part 2026-12-30). An independent recalculation with other code, 400 datasets each, gave 24% and 51% at 0.17 (Monte Carlo error 4 and 5 points, so the second is at the edge of agreement),
  10% at 0.10 and 5% with equal associations, the last two without neighbours alike. That code is not in this repository.
- **Repeated in this repository** (added 2026-12-30): `../holm-spread/`, with its own code and 3,000 datasets per spread, confirms the published 22.0% and 45.9% (21.4% and 45.1%) and shows that they run from 6.1% and 35.0% with no
  spread to 51.8% and 61.0% at 0.35, so much of the hard figure comes from neighbours alike, not from the spread; the real data put the spread at 0.235 (0.166 to 0.326), or 0 to 0.327 if neighbours may be alike.
- **An interval that keeps the 5% in this hard case too** (added 2026-12-30, exploratory): a random slope in a model with effects alike between neighbours, `../neighbour-intervals/`; only if neighbours are alike in the way that model assumes. The recommendation above is unchanged.
- **"None survives Holm" is weak evidence that nothing is there.** If all four were real at their published sizes, this
  procedure would still find none of them in 38% of datasets, and on average it finds 0.9 of the 4.
  The plan kept these words for power under 50%; here it is 62%, so this is our reading, not the plan's rule.
- Under the hard case, single tests at 5% reject too often for the border distance (11.1%), the distance to the
  capital (10.9%), earlier emigration with the jackknife (8.6%), housing (7.9%) and education (6.9%); for the urban share, 5.5% (`holm_by_condition.csv`).
- Holm was simulated with the random slope for the border distance, not with CR2, which replaced it afterwards.

### Checks

- The datasets shared with the first addendum came back the same, to 13 decimals. No fit failed.
- On the real data, this code gives back the 12 recommended p-values within 0.0005, and with all sign patterns the
  bootstrap p-values of `../urban-shape` within 0.0003.
- Coverage, false positives and power were recomputed from p-values by separate code and agree. In Part 5 the average
  estimates are within 0.04 of the truth set for each condition.
- **Still not tested:** the intervals of the other eight conditions one by one, slopes related to a department's size,
  the study's spatial models (one fit takes about 100 seconds), and earlier emigration alone in the hard case.

## Checks

- **The simulator is sound.** With equal slopes the urban share's model-based interval covers 94.9% and 95.2% (true
  effect −0.293 and 0); the plan asked for 94% to 96%. For earlier emigration the plan expected about 92% with z and 95%
  with t on 12; the runs gave 92.8% and 95.2%.
- **The fitter is mgcv's in all but speed.** On 20 simulated datasets (54 fits) every estimate and standard error agrees
  with the study's own R scripts within 0.0001, against the 0.01 required (`fitter_check.csv`); the slope SD agrees within
  0.006. It gives back the
  published fits and the published jackknife standard errors. One fit takes milliseconds instead of 24 seconds.
- **No fit failed** in the 110,000 simulated datasets.
- **Second path:** coverage and rejection rates recomputed from p-values, by separate code, agree exactly; CR2 agrees
  with a direct matrix calculation. A planted error, a truth moved by 0.1, lowers coverage from 94.9% to 72.9%.
- **Sensitivity:** if a department's own slope multiplies the input minus its department mean, at an SD of 0.3, the
  random slope with t on 17 covers 94.1% and the jackknife 93.6%. The verdict does not change.

## Limits

- **"The truth" is the average slope across departments like these 18,** not only the average of these 18. For the
  latter, the published interval of the urban share still covers only 88.2% at an SD of 0.3, and the other urban intervals cover 97% or more.
- **The simulation assumes the study's own model:** normal department and municipality effects and slopes, and independent
  neighbours. The five arms above relax the slopes' shape and the neighbours for the urban share, not for earlier
  emigration. Nothing here tests bias from households that left entirely, or from conditions the study does not measure.
- **Only the condition's own slope varies** in the main table. For the urban share, arms 3 and 4 above relax that.
- **One condition at a time.** No interval here is adjusted for the 12 coefficients. With Holm, a p-value of 0.039 for
  the urban share does not survive.
- **The two estimates differ:** the random slope weighs departments more evenly and gives −0.22 instead of −0.29. Both
  were close to unbiased here, so the simulation does not say which value is nearer the truth.
- The CR2 and t-on-17 intervals for the real data were computed while the simulation ran, before its results were read.
- **Corrected on 2026-12-30:** `border_cr2.csv` gave 0.3546 as the border distance's standard error; that was half the interval divided by 1.96. Refitted with this check's fitter it is 0.3082.
  The interval and its p value are unchanged. The row for earlier emigration was added the same day.
- The first row of "A missing condition that follows the map" pooled the runs with a true slope of 0 and of −0.293 until 2026-12-30; it now gives a true slope of 0 only, as its title says.
- The tolerances, the planted error and the run times on this page were printed by the scripts, not saved in a table.
- 12 degrees of freedom for earlier emigration: 18 departments minus the intercept, the condition and 4 department means.
