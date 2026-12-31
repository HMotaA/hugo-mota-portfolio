# Rule: suppression audit across published tables (T-P305a, D-33)

Written 2026-12-15, before `src/suppress.py` exists and before it is run on any published table.

## What it checks

For each **family** of published tables that share cells (one measure, one set of fine cells):

1. **Minimums:** every shown cell meets its table's minimum. Minimums come from the rules that made the tables:
   - emigrants by area, department, sex and age (design-part3 §6): at least 10 per cell;
   - Part 4 cross-tabs (`reports/probabilidades/cruce_*.csv`, design-part4): at least 10 events and at least 1,000
     person-years per cell;
   - municipal remittance share (`docs/rule-remittances.md`): at least 10 households answering yes.
2. **Recoverability:** a hidden cell must not be recoverable from the shown cells of the family by adding and
   subtracting. The audit solves two linear programmes per hidden cell (`scipy.optimize.linprog`, HiGHS): the
   smallest and the largest value it can take over non-negative fine cells that reproduce every shown cell exactly.
   A hidden cell whose range is narrower than 0.5 is **recoverable**. Shown cells that cannot all hold together are
   an error, not a pass.

## Families audited (`config/suppression_families.json`)

- **remesas:** fine cells are the 331 municipalities with their set; the municipal table (`si`), the development
  total already published in `reports/tipos_hogares/bienes.csv` (row `todos`, indicator `remesas`) and the national
  total in `reports/remesas/resumen.json`.
- **emigrantes:** one family per table and period column (the three tables are margins of different cuts with no
  hidden cells; the check is the minimum).
- **probabilidades:** one family per cross-tab and measure (events; person-years).
- **Not audited, and why:** `reports/parecidos/parecidos_municipio.csv` holds expected counts (model sums, not
  people counted), and the model tables (coefficients, predictions) hold no counts.

## Pass rule

The audit passes when no shown cell is under its minimum and no hidden cell is recoverable. It is a gate line; a
failure stops the push. The audit's own tests plant recoverable cells (one hidden cell under a published total; a
cross-table subtraction; a lone hidden cell in a set with a published set total) and a clean look-alike (two hidden
cells sharing the remainder), and each must be caught or passed as planted.

## What it is not

It checks sums and differences of published counts. It does not cover recovery from shares with published bases (the
remittance rule handles that by its two-sided minimum), from model outputs, or from outside sources.

## Amendment 1 — 2026-12-19, after results (incident, D-35)

**What happened.** The families above left out the municipal tables that carry the 2018 emigrant count: the gap map
and five prediction files. "The model tables (coefficients, predictions) hold no counts" was wrong: the prediction
files carry `y` (households with an emigrant) and `n` (households). 17 municipalities were shown under the municipal
limits (at least 1,000 households and at least 10 households with an emigrant), since 2026-12-08.

**Change.** Those municipalities' emigrant count, observed share and gap are emptied by `scripts/mask_municipal.py`.
`tests/test_municipal_suppression.py` fails if a shown row is under either limit, if a hidden row still shows a
column that gives the count back, or if a tracked table under `reports/` with `muni_2002` and `y` is not on its list.
Household counts and predictions stay. Study inputs in `data/derived/` are not published tables and are not masked
(D-35). The families and the pass rule above do not change.

**Disclosed.** The values stay in git history; no history was rewritten. The counts come from INE's public 2018
microdata.

## Amendment 2 — 2026-12-23, after results (incident, D-40)

**What happened.** "What it is not" above left out recovery from model outputs. That was a real gap: figures taken over
all municipalities, published beside the shown rows, gave hidden counts away. The final review found it.

**Change.**
- Department errors, and the test calibration slopes and coverages, are taken over the municipalities whose count is
  shown. Overall scores, gains and shares by type are rounded. Hidden rows' municipal effects are empty.
  `scripts/mask_municipal.py` does this.
- One pre-registered verdict is withheld: whether model (d) is calibrated on the test departments.
- `tests/test_suppression_attack.py` runs the attack on every push. For each hidden test municipality, every count from
  0 to 9 must stay possible.
- The audit is stricter. A hidden cell whose range is narrower than its table's minimum fails (it was 0.5). An empty
  table, a filter that matches nothing, a cell on an unknown level and a missing cell are errors. The shown cells are
  checked against each other even when nothing is hidden. A table that covers part of a grid must say so (`covers`).
- Every tracked table with 2018 counts must be in a family or a mask list, or hide nothing and meet the minimums. The
  extended model's schooling cross-tab was in no family; it now is, and it passes.

**Not covered.** The attack is run on the 2 hidden test municipalities. The other 15 are development ones, and the
study's input files in `data/derived/` hold their counts (D-35), so masking the reports does not protect them. Some
development figures elsewhere (the error-budget reports) keep full precision for the same reason.

**Disclosed.** The figures stay in git history; no history was rewritten (Hugo's decision, 2026-12-23).

## Amendment 3 — 2026-12-26, after results (incident, D-43)

**What happened.** The attack of Amendment 2 left out two published things: the gap map's flags, which say on which side of an
interval a municipality lies, and the intervals of the shares by type, whose resampling can be replayed from its public
seed. With other public files, they could narrow at least one hidden test count.

**Change.**
- The 95% flag is empty for every hidden municipality, and its counts cover the development municipalities only. The 90%
  flag, the study's main one, stays.
- The intervals of the test departments' shares by type have 3 decimals.
- The attack test reads both flags, replays the resampling, and checks the summary and the assistant's saved query results.
- When the attack test fails, it says only that it failed. Before, it printed which counts were still possible, and this
  repository's CI logs are public.
- What is written about an incident is read as part of the attack: it does not say which counts, how many, or how far.

**Disclosed.** The figures stay in git history. Whether to rewrite it is Hugo's decision.

## Amendment 4 — 2026-12-30, after results: a stricter audit

**Why.** A review of the code tried the audit on made-up tables and found cases that it would let through. No published table changed, and
every one passes the stricter audit. It came after the results and after publication, so it is no evidence about how strict the first audit was.

**Change.**
- **Second pass, for the municipal remittance table.** A reader knows this rule and the published number of households, so the audit now uses
  both. A place below the base limit may hold any count. In any other hidden place one of the two answers, "yes" or "no", is below the
  minimum of 10. Where a set has exactly two hidden cells, either may be the one that the rule added. The audit solves the linear programmes
  for each of these cases. It fails unless every value below the minimum stays possible for one of the two answers. A place below the base
  limit must keep ten possible counts, or all that its base allows.
- **Tables that share totals are audited together:** crossings 1 to 4 in one family per measure, and the three emigrant tables by period.
- **The report names tables only.** A failure says which table, and no cell, value or range.
- **A shown cell that is not a plain number is an error.** Before, text such as "7*" counted as hidden.
- **The assistant's second check** now also knows the columns of the emigrant tables.

**Not covered.** The second pass reads the reasons of the remittance table only: the other tables have the first pass. The audit
does not try every way of combining tables: only those listed together in a family.
