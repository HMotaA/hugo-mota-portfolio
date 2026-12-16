# Rule: stability refits of the spatial sensitivity (ds-audit E1 open item), committed before the run (2026-12-15)

The Parts 1–3 audit (`docs/ds-audit-parts1-3.md`, E1 and "Still open" item 1) found that the spatial sensitivity of
Part 2 (`reports/espacial/`, `reports/espacial_knn5/`) was fitted once, on all 266 development municipalities, while the
plan's stability rule (plan §5 step 8; `docs/prereg-part2.md` §5) asks for 200 subsets that each drop 3 whole
development departments. This file fixes how those refits are run and read, before any refit exists.

## What is fitted (`src/spatial_stability.py`)

- **Models:** the 10 per-theme spatial models of the sensitivity, `src/part2.py` `model_specs()[:10]`, each with
  `src/spatial.R` mode `sens` (the primary form plus an intrinsic Gaussian Markov random field term on the graph,
  `gam`, REML). The two direct models are not part of the spatial sensitivity and are not refitted.
- **Subsets:** the same 200 department triples as the non-spatial stability run: `src/part2.py`
  `subsets(depts, 200, 3, 20261208)` (seed stream 2). Each refit drops those 3 departments' municipalities.
- **Graphs:** both pre-registered graphs: Delaunay with edges over 100 km dropped (`data/derived/vecinos_2002.csv`)
  and the k = 5 nearest-neighbour sensitivity (`data/derived/vecinos_knn5_dev.csv`). In each refit the graph keeps only
  edges between the remaining municipalities (as `spatial.R` already does).
- **Total:** 2 graphs × 10 models × 200 subsets = 4,000 fits. Measured cost: 135 s and 1.5 GB for one fit on one
  thread, so about 150 processor-hours; run in parallel with as many workers as memory allows, leaving room for the
  loaded Qwen.
- **Failures:** a refit that fails in R is recorded with its error and not retried with other settings. It is left out
  of that model's sign share, and the number of failed refits is reported beside the share. If more than 10% of a
  model's 200 refits fail on a graph, that model's spatial stability on that graph is reported as **not assessable**.
- **Fit warnings:** R's stderr is kept for every fit (`src/rlog.py`, `R_STDERR_LOG`) and checked with
  `fit_warnings.py` (ds-audit C1).

## What a result means

For each model and each of its own variables (the terms `src/part2.py` `summarise` keeps), on each graph:
- **Sign share:** the share of successful refits whose estimate has the same sign as the full spatial fit's
  estimate (`reports/espacial*/sensibilidad_espacial.csv`).
- **Spatially stable:** the full spatial fit's 95% interval excludes 0 **and** the sign share is at least 0.8: the
  plan's stability rule, applied to the spatial model.
- **Held / changed** (the card's E1 wording): a finding of Part 2 (`estable` in `reports/part2_models.csv`) **held**
  on a graph if it is also spatially stable there, and **changed** if not. A term not stable in Part 2 is reported
  with its spatial result too, but "held / changed" is read only for Part 2's stable findings.

Nothing in Part 2's pre-registered results changes. Every number here is labelled "sensitivity, computed after".

## Outputs

- `reports/espacial_estabilidad/estabilidad_{grafo}.csv` for `grafo` in `delaunay`, `knn5`: one row per model and own
  term: estimate, 95% interval, sign share, successful and failed refits, `estable_espacial`, Part 2's `estable` and
  `lectura` (`se mantiene`, `cambia`, or empty when Part 2 did not call it stable; `no evaluable` above 10% failures).
- `reports/espacial_estabilidad/resumen.json`: counts per graph.
- The per-fit estimates stay in a git-ignored work folder outside iCloud, resumable; they are aggregates of public
  municipal data but too many files to commit.
