# Step 9: opening the 4 test departments once (rule, committed before opening)

Written and committed 2026-12-09, after Hugo's word ("yes do it") and before any test department's 2018 outcome is
read. Plan §5 step 9: "Open the 4 test departments once, as a sanity check only (4 clusters cannot rank models);
report the result." The test departments are San Marcos, El Progreso, Suchitepéquez and Baja Verapaz
(`config/test_departments.json`, drawn under `docs/rule-test-lock.md`).

**Data.**
- The test target is `sealed/target_2018_test.csv`: 65 municipalities on 2002 boundaries, built by `src/target2018.py`
  on 2026-12-08 and never printed or read since.
- It is joined to the 2002 inputs with `src/dataset.py` `build`, exactly as for the development rows.
- The combined file (266 development + 65 test municipalities) is written to `sealed/` only.

**Fit.** Each of the 6 models of the comparison (a, b, c, d, e, e_lineal) is fitted **once**, on all 266 development
municipalities, with the same code as one fold of `src/compare.py`:
- The training rows are the 18 development departments and the held-out rows are the 4 test departments.
- Theme indices are fitted on the training rows only.
- Model (d) is tuned by its inner leave-one-department-out over the 18.
- The GP seed is `SeedSequence(20261208).spawn(6)[5]`, stream 5, new and used only here.

**Scores, reported whatever they are.**
1. `compare.scores` on the 65 test municipalities: municipality-weighted MAE (primary), household-weighted MAE,
   pooled calibration slope, and 90% coverage.
2. The municipality-weighted MAE of each model in each test department.
3. Each model's difference from (b), as the mean of (b)'s error minus the model's error over the 65 municipalities.
   This is **descriptive only**: with 4 departments there is no bootstrap and no ranking (plan §5 step 9).

**Sanity rule (fixed now).** A model is **consistent with development** if its test municipality-weighted MAE is no
larger than the largest of its 18 per-department development MAEs (`reports/prediccion/errores_departamento.csv`).
Otherwise it is flagged. The development conclusion ("no model beats (b)") is called **confirmed** if no model's
difference from (b) on the test departments is at least 0.5 points, and **questioned** otherwise.

**What does not change.** Neither model choice nor any development result changes, and nothing is refitted after
reading. The test outcomes are not used for any later tuning. The PCA refit on all 331 municipalities (plan §4) is a
separate later step.

**Outputs.**
- `reports/prueba/predicciones.csv` (per test municipality: model, prediction, interval, observed counts);
- `reports/prueba/puntajes.csv`;
- `reports/prueba/errores_departamento.csv`;
- `reports/prueba/sanidad.json`.

These are aggregates of public census tables, committed once the run is judged.
