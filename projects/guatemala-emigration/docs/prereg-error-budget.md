# Rule: the error budget of the 2002 report (Guatemala emigration, M4 T-401)

This rule was committed before results. Every field below is required; amendments go at the end, never in this text.
Paths in this file are from the project folder unless they start with `projects/`. It writes out the sampler of
EVALS section 5, adds the 10% downgrade rule and the timing rule (BUILD-ORDER M4), and lists where it interprets or
departs from the plan. Dates are UTC.

**What is known before any draw, and why it matters.** These counts come from the cell index, the reading records
named under **Data** and the model configuration only; no draw and no refit has been made (`scripts/m4_inventory.py`,
run on 2026-12-19):
- Of the report's 75,468 cells, 68,997 were accepted on one Vision OCR reading plus the column sum, 4,827 on two
  agreeing readers, 1,247 are derived, 323 are "one variant that makes the column sum" and 74 are empty (`dudoso`).
  Every cell is at risk under rule 1 (none was accepted on three agreeing readers). In the record sets named under
  **Data**, 961 cells have a value other than the published one, plus the 74 empty cells.
- All 5,016 columns have a printed department total, so rule 3 applies to every column. Of the 421 columns holding a
  cell with another recorded value, 28 have a combination of recorded values other than the published one that still
  meets the printed total; the other 393 can only keep their published values. Because a column must meet its total
  exactly, a single misread can never be drawn: only recorded misreads that cancel within a column can.
- None of those 28 columns, and none of the 8 columns that hold the 74 empty cells (all in table A3, relationship to
  the household head), is a column any model reads. The models' 2002 inputs are the 58 columns named in
  `config/themes.json`; the other inputs (geography, the 1992–2002 rate of table 16, the 2018 target) are not cells
  of the report index. A cold review (round 1, 2026-12-19, recorded in `docs/plans/BUILD-LOG.md` M4) rebuilt `data/derived/dataset_dev.csv` from the index (0
  differences on the 266 development rows) and added the record sets this rule leaves out (below): the movable
  columns rose to 38, still none a model input.

So the expected outcome is that no draw changes any model input, and every claim holds in 200 of 200 draws by
construction. That outcome also looks like a sampler that moves nothing, so the rule fixes how often the sampler
must move a cell: under the weights below, a draw moves at least one of the 28 movable columns with probability
0.195446 (exact, each column conditioned on meeting its total; `moving_chance` in `scripts/m4_inventory.py`), so about
39.1 of 200 draws should move a filled cell. The run is still made, because the draws are cheap and the counts are
the checks: a draw that does change a model input is refitted, and the claims are scored as written below. What this budget cannot measure is
said under **Failure**, and the line each finding carries says it too.

**Plan:** projects/guatemala-emigration/docs/plans/EVALS.md section 5, with `docs/plans/PLAN.md` section 4.5 and
`docs/plans/BUILD-ORDER.md` M4 (T-401 to T-405).

**Data:** the cell index `data/cells/index.jsonl` (75,468 cells; published value and acceptance label per cell);
the printed department totals in `data/ine2002/cuadro_*_departamentos.csv` (read by `src/eval_sets.printed_checks`);
the values readers recorded for a cell, from three record sets: `extraction/records/tilt/run1_rowshift/muni_a1_r5.json`
(Vision OCR, Qwen and Claude in the two-reader acceptance), `extraction/records/page89/a3_a1.json` (the same for page
89) and M1's readings (`scripts/m1_score.load_reads`: Vision OCR, Qwen, Claude and the row reader). They are
collected by `scripts/m4_inventory.py` into `data/budget/candidates.jsonl` (ignored, rebuilt by that script). Left
out, so their values are never drawn: the doubtful-cell rounds (`extraction/records/qwen_doubtful.jsonl`,
`eye_doubtful.jsonl`), `tilt/vision.json`, the manual reads (`manual_read*/a*_result.json`), the readings on record
for the empty cells, and the page reader's variants from the first extraction, which are not on record. They are
intermediate rounds keyed by column number in formats the M1 scorer does not read, and the cold review found that
adding them moves no model input. The models read the development dataset (`data/derived/dataset_dev.csv`, 266
municipalities) as Parts 1 and 2 did; the 4 test departments are not used and no locked file is opened.

**Hypotheses:**
- B1 (correctness check, exact): in every draw, every column's cells sum to its printed department total; any column
  that does not is a bug in the sampler. Checked by the judge's scorer, not by the sampler.
- B0 (correctness check of the sampler): the number of draws that move at least one filled cell lies in 22 to 58,
  the 99.9% range of a binomial count with 200 draws and probability 0.195446. Outside it, the sampler is treated
  as wrong, as for a B1 miss. Every drawn value must be another candidate of its cell (an empty cell: a
  non-negative integer), never its published value.
- B2 (one-sided, per claim): each claim below holds in at least 180 of the 200 draws (fails in at most 10%). The
  expected direction is "holds", for the reason given above.

The claims (the published results they are read against):
- Part 2, 4 "stable" rows (`reports/part2_models.csv`, `docs/results-part2.md`): distance to the Mexican border,
  negative (model Geography and its repeat Geography_directo, both rows must hold); urban share, negative (Urban);
  earlier emigration, positive (Earlier); education index, positive (Education).
- Part 1 (`reports/prediccion/comparacion.csv`, `docs/results-prediction.md`): no model beats baseline (b), that
  is no model has a gain of at least 0.5 points with a 95% interval above zero.

**Candidates:**
- The sampler of EVALS section 5 as written out under **Scorecard** (T-402, `src/budget_draws.py`, local coder).
- Baseline: draw 0, the published values, against which every draw is compared.

**Departures from EVALS section 5, decided before any draw:**
1. Weights. EVALS gives each other value the weight of its reader's error rate. This rule does so, and splits a
   reader's rate equally among the distinct other values it recorded in the same cell, so a reader that wrote three
   values does not count three times. A model in which the chance that a reading is right also depends on the
   published value's own source (mostly one Vision OCR reading) would weight differently; it is not used because the
   plan fixes the weights and because no movable column is a model input under either.
2. The 0.5 cap on the summed weight of a cell's other values is added as a guard; with the rates below no cell
   reaches it (largest sum 0.19).
3. Vision OCR has no M1 score (its decoy gate failed, so M1 counts none of its readings). Its rate here is computed
   from its M1 readings of the representative set against the published values, which most often came from an earlier
   Vision OCR reading; it is a sampler weight, not a reader score. All four rates use the same base: parsable
   readings only, so a missing reading is no reading, as under **Exclusions**.
4. Derived cells are drawn like other cells; the row identities they came from are not re-imposed (19 derived cells
   have another value on record).
5. PLAN section 4.5 allows "mgcv on a pre-registered subsample if the timing run says so"; this rule replaces that
   path with the stop-and-amend timing rule below.
6. The 74 empty cells' residual is split with equal weights, as EVALS says, though their municipalities differ in
   size and readings of some of them are on record; harmless here because table A3 is not a model input.

**Scorecard:**
- Rule 1, cells at risk: every cell.
- Rule 2, candidates and weights. A cell's candidates are its published value and every other value recorded for it
  in the three record sets. Each reader's error rate for the cell's table family (the first letter of the table code)
  is split equally among the distinct other values that reader recorded for the cell; an other value's weight is the
  sum of the shares of the readers that recorded it. If the other values' weights sum to more than 0.5 they are scaled
  to sum to 0.5. The published value keeps 1 − the sum. Error rates, wrong / parsable readings on M1's representative
  set, computed by `reader_rates` in `scripts/m4_inventory.py`:

  | Reader (letter) | A | B | C | D |
  |---|---|---|---|---|
  | Vision OCR (V) | 56/853 | 55/645 | 42/309 | 44/528 |
  | Qwen (Q) | 3/901 | 2/677 | 6/308 | 3/563 |
  | Claude (E) | 3/904 | 1/655 | 7/294 | 1/564 |
  | Row reader (R) | 1/882 | 0/487 | 5/323 | 2/507 |

- Rule 3, by column. Columns in their order of first appearance in `data/cells/index.jsonl`; cells in the order of
  their row. A cell is movable when it has a value and at least one other value. For a column with movable cells,
  each try draws every movable cell in row order with `rng.choice(len(values), p=weights)` (values: the published
  one first, then the others ascending); the try is kept if the column's cells sum to the printed total (or, in a
  column with empty cells, leave a residual of 0 or more); otherwise draw again, up to 1,000 tries; after 1,000
  failures the column keeps its published values and counts as "kept". For the 393 columns that can only keep their
  published values the count means the published combination was not drawn in 1,000 tries, so it is reported
  beside the number of draws in which any of the 28 movable columns moved. A column with no movable cell draws
  nothing.
- Rule 4, empty cells. In a column with empty cells, the residual (printed total minus the column's other cells, after
  their draw) is split among its empty cells by one `rng.multinomial(residual, [1/k] * k)` draw, in row order, made
  inside that column's turn of the column loop right after its tries; one empty cell gets the whole residual. Every
  try, kept or not, uses its random numbers from the one generator of the draw. The 8 such columns have residuals of 2,501 to 161,245, none negative.
- Rule 5, seeds. Run seed 20261219. Draw d (1 to 200) uses `numpy.random.default_rng` on
  `numpy.random.SeedSequence(20261219).spawn(201)[d]`; draw 0 is the published values and draws nothing.
- Output of each draw: `data/budget/draws/draw_<d>.json` (ignored), written as
  `json.dumps(draw, ensure_ascii=False, sort_keys=True)` plus a newline, holding `draw` (its number), `changed` (only
  the cells whose drawn value differs from the published value, with that value; every empty cell) and
  `columns_kept_published` (the number of columns kept after 1,000 tries); a manifest
  `data/budget/draws/manifest.json` with the SHA-256 of each draw file. Rebuilding with the same seed gives the same
  manifest.
- B0 and B1 are checked by `check_draws` in `scripts/m4_score.py`: the manifest lists draws 1 to 200, every draw
  file matches its hash and holds its own number, changes only cells of the index, gives each changed filled cell
  another of its candidates and each empty cell a non-negative integer, and leaves every column at its printed total
  (an empty cell left empty counts as off). It counts the moving draws for B0 and reports the total and the largest
  per-draw count of kept columns. A miss of B0 or B1 stops the scorer before any claim is scored.
- Model inputs and refits. A draw changes a model input when it changes a cell of a column named in
  `config/themes.json` in a development department. Draw 0 is refitted once in full: `src/part2.py` and
  `src/compare.py` on the published dataset, into `reports/budget/refits/0/`, through the runner `src/budget_run.py`
  (T-403) and `src/rlog.py` with stderr kept; it must reproduce `reports/part2_models.csv` and
  `reports/prediccion/comparacion.csv` (estimates, interval bounds and sign agreement equal to 6 decimals, checked by
`check_refit0` in `scripts/m4_score.py`, which refuses to score otherwise or when the refit is missing). A draw
  that changes no model input then takes the published results; a draw that does is refitted the same way into
  `reports/budget/refits/<d>/`. The runner empties `reports/budget/refits/` before a run and writes every refit of
that run after the draws are made, so no refit from an earlier run is read; a Part 1 refit must hold exactly the
published models (a, c, d, e, e_lineal), or the scoring stops.
- Timing rule. The draw-0 refit is timed as run (Part 2 with its 8 threads, Part 1 with its 9 processes, one refit
  at a time). If the number of draws to refit times that time exceeds 10 hours, M4 stops before any other refit and
  the way forward is decided by a dated amendment; no reduced path is pre-registered.
- What decides B2 is the count of draws in which a claim holds. Grading per draw (`grade` in `scripts/m4_score.py`)
  recomputes every grade from the numbers, never from the stored flags: a Part 2 claim holds when each of its rows
  has a 95% interval that excludes 0, sign agreement of at least 0.8 over the leave-3-departments-out refits, and the
  published sign. The Part 1 claim holds when no model has a gain of at least 0.5 points with its interval above 0.
  Any missing number grades that claim as not holding in that draw; a refit that lacks a claim's row, or holds it
  twice, stops the scoring like a failed refit. Reported per claim: "holds in X of 200", and
  the 2.5th and 97.5th percentiles over the draws of its estimate (the first row's estimate for Part 2; the best gain
  over (b) for Part 1).

**Selection steps:**
1. Build the inventory and check its counts against the ones above; if any differs, stop and amend before drawing.
2. Make the 200 draws; rebuild them once and compare the two manifests (equal or stop); check B0 and B1.
3. Refit draw 0 and check it reproduces the published results; stop and report if it does not.
4. List the draws that change a model input; apply the timing rule; refit them.
5. Score every claim; apply the downgrade rule.

**Pass thresholds:** B1: columns off their printed total = 0 in every draw. B2: draws in which a claim holds >= 180
of 200 (a share >= 90%); a Part 2 "stable" claim that holds in fewer than 180 is downgraded to "not stable under
reading error" in the README and the results docs (`downgraded` in `reports/budget/claims.csv`); for Part 1, a
verdict that changes in more than 20 draws is stated as such in `docs/results-prediction.md`
(`verdict_changes_stated`).

**Levels:** B1 is exact, with no tolerance. Each claim's spread is shown as a 95% range of its estimate over the
draws. B2 is a point bar at 90% on a count from a fixed number of draws (the Monte Carlo standard error of a share
near 0.9 over 200 draws is about 0.021); no interval or family-wise correction, because the bar decides a wording,
not a finding, and each claim is reported whatever the others do.

**Sample size:** 200 draws, as EVALS section 5 and PLAN section 4.5 set.

**Smallest effect:** a change of grade (stable to not stable, or a model beating (b)) in more than 10% of draws.

**Stopping rule:** one inventory, one set of 200 draws, one refit of draw 0, one refit of each draw that changes a
model input, one scoring run. No draws added and no seed changed after any result is seen.

**Exclusions:** fixed before any draw: readings that do not parse, and missing readings, count as no reading (they
add no candidate and are not counted in a rate); a refit that returns a missing estimate or interval grades that
claim as not holding in that draw; a refit that fails to run stops the scoring until it is rerun (the scorer refuses
a missing refit file); the test departments' municipalities are not refitted (the models never read them); table 16
and the geography are not perturbed (not cells of the index).

**Analysis script:** projects/guatemala-emigration/scripts/m4_score.py (committed with this rule and dry-run on
placeholder draws in `tests/test_m4_score.py`); the inventory and the reader rates are `scripts/m4_inventory.py`;
the sampler is `src/budget_draws.py` (T-402, local coder); the refit runner is `src/budget_run.py` (T-403, local
coder), which runs `src/part2.py` and `src/compare.py` unchanged.

**Results:**
- reports/budget/claims.csv: confirmatory
- results/budget/run_result.json: confirmatory
- docs/results-error-budget.md: confirmatory
- reports/budget/refits/0/part2_models.csv: descriptive
- reports/budget/refits/0/comparacion.csv: descriptive

Every file above cites the rule commit: the results doc in its text, the CSV and JSON files in a `rule_commit`
column or field, and the draw-0 refits in a sidecar file next to each, named after it with `.rule` added.

**Not governed:** none listed. `reports/` and `results/` are shared with earlier parts, whose files are governed by
the rules their results docs cite; this rule governs only the files listed above and the refits of other draws
under `reports/budget/refits/`.

**Locked data:** none.

**Success:** B0 and B1 pass, and each finding carries this line in the results docs, with its numbers: "Reading
error: X of 200 draws changed a model input, and the claim held in Y of 200. Not covered: table 16, the
department totals, single misreads (the column totals rule them out) and readings not on record."

**Failure:** a B0 or B1 miss stops M4 until the sampler is fixed through a fix brief. A claim under 180 is downgraded as
written above. Whatever the counts, the results doc says what this budget does not cover: (a) table 16, the
1992–2002 department rate, which is the only input of baseline (b) and of the "earlier emigration" claim and was
itself read from the scan (Zacapa's "23" was 2.3, `data/ine2002/README.md`); (b) the printed department totals that
pin every column, also readings from the report; (c) single misreads, which the column totals rule out by design;
(d) misreads whose alternative is not in the three record sets named under **Data**, including two misreads in one
column that cancel and that no reader wrote down (M1's compensating-error check, `docs/results-extraction.md`
section 3, is the estimate of that risk).

**Definitions:** SHA-256 values are of the files' bytes as written. A "column" is one (table, department, variable)
of the index; its "printed total" is the department value of the report table's CSV. Draw numbers are 0-based with
draw 0 the published values; table families are the first letter of the table code (A to D); row numbers (`fila`)
are 0-based as in the index.
