# Rule: Part 4 household size without the emigrants added back (T-710), before the run (2026-12-19)

Part 4's coefficient model reads household size from a rebuild that adds each emigrant back to their household for
the years before they left (`src/rebuild.py` `members_at`). Households that sent emigrants are therefore larger by
construction, so the published size odds ratios (4.57, 7.34 and 7.24 for 3-4, 5-6 and 7+ members against 1-2,
`reports/probabilidades/coeficientes.csv`) may come from the add-back itself. Part 3 had the same exposure: its
high-emigration household type held 7.2% of households with the add-back and 3.95% without.
`docs/results-part4.md` therefore reports size but does not read it. This file fixes how the missing run is built
and read before it runs. It was written and committed before the run; it is **descriptive, computed after** Part
4's results, and changes none of them.

## The run

- **Size and children without the add-back:** for each household in the rebuild and each year 2008-2018, count only
  the people listed in the 2018 household (ages moved back to that year, counted from age 0), not its emigrants. A
  household-year with no such person (everyone in 2018 was born later) has size 0 and 0 children and falls in the
  lowest band, 1-2, so no person-year is lost. Bands and every other trait are unchanged.
- **Same risk set:** emigrants still enter as the people at risk and as the events; only the size and children of
  their household change. The development frame's person-years and events in 2008-2017 must equal run (a)'s
  (`reports/probabilidades/resumen.json`: `persona_anios_ventana`, `eventos_ventana`); any difference stops the run.
- **Same model:** `src/part4_coef.R` (the core logistic model with department and municipality random intercepts,
  odds ratios with 95% intervals from mgcv's covariance) on the 18 development departments, keys `p4.CORE`, run (a)
  (year 9999 left out), unlisted households kept: exactly the inputs of the published `coeficientes.csv`.
- **Outputs:** `reports/robustez/sin_reagregar_coeficientes.csv` (every term) and
  `reports/robustez/sin_reagregar_comparacion.csv` (the size and children terms with and without the add-back, side
  by side), plus `sin_reagregar_resumen.json` with the totals. Aggregates only; no cell, person or household key.

## How it is read (fixed now)

Read only the three size odds ratios (3-4, 5-6 and 7+ against 1-2):

- **Size holds under both readings** if, without the add-back, each of the three odds ratios is above 1 with its
  95% interval above 1. Then the results doc reads size as an association that survives both ways of counting
  members, giving both sets of numbers, with the add-back run as the upper reading.
- **Size does not hold** otherwise (any of the three at or below 1, or an interval that reaches 1). Then the
  results doc keeps "reported but not read" and adds the numbers from both runs.

Children's odds ratios are reported beside, without a reading rule. No other output (crossings, rates, bake-off)
is recomputed, and no amendment to Part 4's rule follows from this run in either case.
