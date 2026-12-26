# Rule: the three promised sensitivity runs (F18), committed before any of them ran (2026-12-25)

The study plan (`docs/plan-emigration-drivers.md` §3 and §5) promised three checks that were never run. Hugo approved
running them on 2026-12-24 (`docs/plans/REVIEW-FIXES.md`, part C). They ask one question: **do the published findings
hold when the target or the set of municipalities is defined another way?**

**What was already known.** All main results were known when this rule was written: Part 2's 16 coefficients
(`docs/results-part2.md`) and Part 1's comparison (`docs/results-prediction.md`). So these are sensitivity checks, not
new tests. No model had been fitted to any of the three alternatives; the project history and logs show none.

## What is run

Development departments only (266 municipalities, 18 departments). The 4 test departments and the 2018 microdata are not
read: every column already exists in `data/derived/dataset_dev.csv`.

| Run | What changes | Municipalities |
|---|---|---|
| `base` (control) | Nothing | 266 |
| `sin_divididos` | Leaves out the municipalities that later lost territory to a new one: 507, 1302, 1322, 1613, 1705, 1708, 1901. The plan names 9; the other 2 (1002, 1218) are in test departments | 259 |
| `ventana_2009` | The target counts departures in 2009 to 2018 (`hogares_emig_2009_2018`) | 266 |
| `cota_superior` | The target is the upper bound for undeclared years (`hogares_emig_cota_sup`, plan §3, Amendment 1) | 266 |

The published target is already the lower bound (declared years only), so the second of the plan's "two bounds" is
`base`.

Each run repeats the published code unchanged on the changed table: Part 2's theme models with their 200 department
subsets (`src/part2.py`) and Part 1's comparison of (a) to (e) over 18 folds (`src/compare.py`). Same seeds, inputs,
theme indices (refitted on the municipalities present), neighbour graph and settings. No tuning and no other
specification is tried.

**Control.** `base` must reproduce `reports/part2_models.csv`, `reports/prediccion/puntajes.csv` and
`reports/prediccion/comparacion.csv` at the decimals they print. If it does not, stop and find out why before reading the
other three.

**If a run fails or warns.** An error is fixed only if it is in the new code; otherwise the run is reported as "did not
fit". R's warnings are kept and reported.

## How it is read

Each row is compared with the published one: 16 rows of Part 2 and 5 gains over (b). **A row "changed"** when any of
these holds, on unrounded values:

1. the sign of the estimate flips;
2. its 95% interval starts or stops including 0;
3. (gains only) the model clears or loses the published bar: a gain over (b) of at least 0.5 points with the interval's
   lower bound above 0.

- **Findings:** the five that matter are border distance, urban share, earlier emigration and education (Part 2), and "no
  model beat (b)" (Part 1). For each run the results say "held" or "changed" for each of the five, by the rows above.
  "No model beat (b)" changes only by condition 3.
- **Rows with no signal:** a sign flip where both intervals include 0 is marked "changed" but described as "no signal in
  either".
- **Size:** every row is shown beside the published one. A finding that holds but whose estimate moves by more than half
  its published size is said to have "held, but moved".
- "Held" means it survived these three checks, not that it is right. The three runs share most of their data with the
  published one, so they are not independent evidence. Intervals are 95% each, with no adjustment for three runs.
- The department-subset share (`signo_estable`) and the calibration verdict are shown and decide nothing.

## What is published

`reports/sensibilidad/`: coefficients, scores and gains, never a municipal row, prediction or count. Predictions stay in
a temporary folder and are deleted. Rounding follows `docs/rule-suppression.md`: errors, slopes, gains and their
intervals at 2 decimals, coverage at 3, coefficients at 4. `tests/test_suppression_attack.py` covers the new files.

A changed finding is reported as changed in the results docs and, if it is one of the README's five findings, there too.
Nothing here replaces a published number.
