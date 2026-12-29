# Rule: the gap map (plan §5 step 10), committed before the map is computed (2026-12-15)

Plan §5 step 10: "Gap map ('more / less emigration than 2002 conditions predicted'): published only with intervals;
only municipalities whose interval excludes 0 are flagged." Plan §5 step 0 says the all-themes model of step 4 is the
one used for prediction (5c) and for this map. This file fixes how the gap, its interval and the flag are computed,
before `reports/gap_map.csv` exists.

## What is used (no new fit)

- **The prediction of each municipality is model (c)'s out-of-sample prediction,** already computed and committed:
  - the 266 development municipalities: `reports/prediccion/predicciones.csv`, rows `modelo == "c"`, each predicted
    by the fit that left its whole department out (18 folds, `src/compare.py`);
  - the 65 test municipalities: `reports/prueba/predicciones.csv`, rows `modelo == "c"`, predicted once by the fit
    on the 18 development departments (`docs/rule-step9.md`).
- **Why out-of-sample:** a municipality's prediction then never saw its own department's 2018 outcomes, so "what 2002
  conditions predicted" means exactly that. A refit on all 331 municipalities would pull each prediction towards its
  own outcome and shrink the gaps.
- **What the prediction leaves out:** the held-out department's random intercept is 0, so a department-wide
  difference from the national pattern shows up as gaps in all of its municipalities. That is part of the gap, and
  is said beside the map.

## The gap, its interval and the flag

For each of the 331 municipalities (2002 boundaries), with observed share `s = y / n` (households with an emigrant,
2008–2018) and model (c)'s prediction `pred` with its 90% prediction interval `[lo, hi]`:
- **gap** = `100 · (s − pred)`, in percentage points;
- **interval** = `[100 · (s − hi), 100 · (s − lo)]`. The interval is model (c)'s own: its variance holds the fixed
  part's uncertainty, the department, municipality and spatial variance components (`src/glmm_pred.R`);
- **flag:** `mas` if the interval lies wholly above 0 (`s > hi`), `menos` if wholly below 0 (`s < lo`), otherwise
  `ninguno`. Only `mas` and `menos` are coloured on the map.
- **Level: 90%**, the level whose coverage was pre-registered and measured (plan §5 step 6).
- **Sensitivity (fixed now):** the same flag at 95%, from the same prediction on the logit scale:
  `eta = logit(pred)`, `sd = (logit(hi) − logit(lo)) / (2 · 1.6448536269514722)`, interval
  `expit(eta ± 1.959963984540054 · sd)`. Reported as counts beside the 90% map; the map itself uses 90%.

## Disclosures written beside the map

- **Model (c) is miscalibrated on the development folds** (pooled slope 0.70, outside 0.8–1.2;
  `reports/prediccion/puntajes.csv`), with 88.3% coverage of its 90% intervals there and 96.9% on the test
  departments (`reports/prueba/puntajes.csv`). Those coverages were already published, so the number of municipalities
  outside their interval (the number flagged at 90%) follows from them and was known before this rule was written.
- The interval leaves out the binomial noise of the observed share (each municipality has at least 545 households in
  the target), so it is slightly too narrow for the smallest municipalities.
- The map describes places, not people: "more emigration than 2002 conditions predicted" is a statement about a
  municipality's share of households, not about who leaves.

## Outputs

- `reports/gap_map.csv`: one row per municipality: `muni_2002, departamento, conjunto (desarrollo | prueba), y, n,
  observado, predicho, brecha, brecha_lo, brecha_hi, marca, marca_95` (shares and gaps in percentage points).
- `reports/gap_map_resumen.json`: counts of `mas`, `menos` and `ninguno` at 90% and 95%, by set.
- The results section in `docs/results-part3-municipios.md` quotes only numbers from these two files, and its
  intervals are checked by `interval_check.py` in `.gates`.

Every number on the map is labelled "descriptive, computed after the comparison".
