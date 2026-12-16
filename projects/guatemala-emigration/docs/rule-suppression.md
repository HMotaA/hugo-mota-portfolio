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
