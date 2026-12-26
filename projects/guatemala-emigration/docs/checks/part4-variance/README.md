# Part 4's fits lost their department effect (found 2026-12-26)

**Status: method, committed before any corrected number was computed.** What was known by then: a review of other scripts, not published here,
suspected the fault on made-up traits; on the real development cells, the published fit has a department SD of 0.02 and a score (fREML, lower is
better) of 2,301,150.05, and fixing the SDs at 0.5 and 0.8 gives 2,301,124.89. Those trial fits also showed women against men unchanged (−1.474), urban share near
−0.33 (published −0.245) and education near 0.31 (published 0.401).

## The fault

`src/part4_glm.R` and `src/part4_coef.R` call `bam(..., method = "fREML", discrete = TRUE)`, as the pre-registration says. On 2.28 million sparse rows the search for
the variances stopped with the department SD near 0 and still reported convergence. The model written in the rule has a department effect; the fitted one
in effect had none. `docs/results-part4.md` section 7 said that these variances had not been checked.

## The correction

- **Same model, data, terms and engine.** Only the search changes: the SDs are fixed, the score is read, and a quadratic on the log SDs finds the lowest
  score (`fit.R`), repeated until the SDs move by less than 10%.
- **Data:** the 18 development departments, from a file of cells extracted before (not in this repository). No sealed file is read again, so the
  score on the 4 departments set aside is **not** redone here.
- **Outputs:** the 41 coefficients; intervals leaving out each department (t, 17 degrees of freedom) with Holm over the 12 conditions; the four slopes that may differ by department; the
  held-out predictions of the 18 folds with their calibration; the recalibration map of Amendment 1 and the rates it gives; then the 200 refits behind the published intervals.
- **Reading:** this is a correction of a computing fault, made after the results. The published tables stay, marked as superseded where they differ. A published statement changes if its number moves beyond
  its last printed digit, and a verdict changes if its interval or its Holm value crosses the line it was judged by. Everything that changes is listed.

## Can it be trusted?

`validate.R`: simulated data with known SDs, once with few rows (where the usual call works) and once with every cell split into many sparse rows (where it fails). The corrected fit must give the same answer in both.

---

# Result (added after the runs, 2026-12-26)

**The fault was real, and it touched the municipal rows, not the people.** The department SD is 0.60, not 0.02 (both SDs here are rounded: 0.60 and 0.80). The corrected fit scores 25 points better.
**A second program, written from scratch and run blind, agrees** (`docs/checks/part4-replication/`): 0.591 and 0.818, and the same four conditions pass Holm.

| | Published | Corrected |
|---|---|---|
| 29 coefficients of people's traits and years | | the same to 3 decimals |
| Rates by sex and age (20 groups) | | 1.2% lower to 1.1% higher |
| All published rates (286) | | 0.76 to 1.22 times; every one inside its published interval |
| Departures expected in 2008–2017, against 126,202 observed | 117,883 (−6.6%) | 118,692 (−6.0%) |
| Log loss in departments held out | 0.011137 | 0.011133 |
| Map (a, b) | −0.847, 0.836 | −0.797, 0.840 |

Municipal conditions, odds ratio per standard deviation:

| Condition | Published | Holm | Corrected, same kind of interval | Holm | Corrected, departments left out | Holm |
|---|---|---|---|---|---|---|
| Earlier emigration | 1.76 (1.51–2.04) | <0.0001 | 1.69 (1.20–2.39) | 0.024 | 1.69 (0.96–2.99) | 0.67 |
| Education | 1.49 (1.21–1.85) | 0.002 | 1.35 (1.11–1.64) | 0.024 | 1.35 (1.06–1.72) | 0.21 |
| Farm work | 1.43 (1.20–1.70) | 0.0006 | 1.35 (1.15–1.60) | 0.005 | 1.35 (1.07–1.71) | 0.16 |
| **Urban share** | 0.78 (0.63–0.97) | **0.17** | 0.71 (0.59–0.86) | **0.005** | 0.71 (0.49–1.03) | 0.67 |
| Housing | 1.33 (1.08–1.64) | 0.07 | 1.12 (0.90–1.41) | 1.00 | 1.12 (0.80–1.58) | 1.00 |

- **One published verdict changes:** with the published kind of interval, the urban share survives Holm. With departments left out, none of the 12 does, before or after the correction.
- **The verdict on earlier emigration is fragile:** its Holm value goes from 0.0002 to 0.40 as the department SD goes from 0.39 to 0.95. Farm work, the urban share and education pass at both ends.
- **Slopes that may differ by department** (t, 17 degrees of freedom): women against men 0.25 (0.19–0.34), education 1.50 (1.03–2.17), farm work 1.32 (1.04–1.67), urban share 0.78 (0.60–1.02). 
- **Validation:** on made-up data, the usual call finds a department SD of 0.46 with few rows and 0.0006 when the same data are split into many sparse rows, and says "converged" both times (`validacion.csv`). The corrected search gives
  0.4639 in both, and the same urban coefficient to seven decimals.
- **Precision:** in our trials the score carried noise of about 0.1 from the fitting tolerance, so the search does not pin the SDs down better than a few percent. The data say much less: with 18 departments, the 95% interval of the department SD is 0.39 to 0.95 (`docs/checks/part4-replication/profile.csv`).

**Not redone:** the 200 refits behind the published intervals of the rates; the comparison of the three models with its inner recalibration; the robustness runs and the run without the add-back, whose municipal rows have the
same fault; and the score on the 4 departments set aside, which would mean reading the sealed file again.

**How it was missed.** The fit reported convergence, and the audit card noted that the variances had not been read (C3, a flag). **Rule for the next fit:** print every variance, and fail a fit whose variance is near 0 until a second search agrees.
