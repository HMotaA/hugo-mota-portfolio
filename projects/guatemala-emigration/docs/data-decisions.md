# Data decisions (data-audit, 2026-12-08)

One line per decision: what, why, and the number behind it. Every number that uses the 2018 outcome is computed on
the 266 development municipalities only. Counts are in `reports/data_quality.json`; the contract is
`tests/test_data_contract.py`.

| # | Decision | Why (the number) |
|---|---|---|
| D-01 | `MIGRACION_BDP.csv` is used as is | Its SHA-256 equals INE's published hash |
| D-02 | `HOGAR_BDP.csv` is used, **with an open provenance limitation** | Its SHA-256 differs from INE's published hash at the same size (417,491,714 bytes); `VIVIENDA_BDP.csv` (not used) differs too; both are dated 2024-04-11, after INE's February 2024 release. Its household total equals INE's published 3,275,931, and every listed emigrant's household is in it (167,767 of 167,767). What differs is unknown until a fresh copy from INE is compared |
| D-03 | Only municipal aggregates are committed; raw 2018 rows stay outside the repo | Privacy rule; INE's terms of use not yet checked (open) |
| D-04 | Unit = municipality on 2002 boundaries, keyed by its parent's 2018 code (`muni_2002`) | The 9 municipalities created after 2002 are folded into their parent (`docs/crosswalk-check.md`) |
| D-05 | 2002 tables joined through the row key `filas_2002_a_codigo.csv`, never by name or row alone | 172 of 331 rows are spelled differently across tables; A2 prints two Santa Rosa municipalities in the opposite order; 14 exact identities hold through the key |
| D-06 | Average columns (C1, B2 `promedio`) are dropped | Their decimal point was lost in the scan (547 for 5.47); averages are recomputed from counts when needed |
| D-07 | Household size for the "Age and households" theme = `d1__poblacion_particulares / c2__total_hogares`, not A3 or C1 | Both are complete for all 331 municipalities; A3 has 74 doubtful cells and C1's averages are unusable (D-06). Recorded as plan amendment 2 |
| D-08 | The 74 empty cells (Cuadro A3, five columns, in 26 municipalities: all of Zacapa and Chiquimula, 5 of Izabal) are **not imputed** | A3 feeds no theme after D-07; the cells are empty because page 89 is blurry, not because of their values |
| D-09 | The 9999 years and the emigrants without details are never inputs; they enter only the upper bound | They come from the same 2018 roster as the target (plan §3, amendment 1): 12,368 years not declared; 58,866 emigrants without details; 27,212 households said yes but listed nobody |
| D-10 | No rows dropped | 0 duplicate keys, 0 exact duplicate rows, 0 negative values, 0 violations of the target chain (2009–2018 ≤ 2008–2018 ≤ upper bound ≤ households that said yes ≤ households) |
| D-11 | Extremes kept | Target from 0.01% to 32.41% of households (median 3.26%); 6 municipalities with under 1,000 households (smallest 545), handled by the binomial weights; household growth 2002→2018 from 1.02 to 2.36 |
| D-12 | Split stays as locked: 4 whole departments, leave-one-department-out inside the 18 others | Entity = municipality, grouped by department (department-level inputs are shared) |
| D-13 | Drift reported, not gated | Whole-department split: adversarial AUC 0.87 and 207 of 223 inputs with PSI > 0.1 on 2002 shares (no outcomes). This is why the 4 test departments are a sanity check only (plan §5 step 9) |
| D-14 | Encoding and scaling are per model, fitted inside training folds | Counts become shares with a stated base inside the theme build; trees need no scaling; the regression, GP, GMM and MLP standardise inside folds |
| D-15 | Base rate recorded | 3.83% of development households had an emigrant leave in 2008–2018; the upper bound adds a median 0.96 points per municipality (max 6.10) |
| D-16 | **Disclosed:** one outcome association was computed during the audit, before the pre-registration commit | The department-level correlation between the 1992–2002 rate and the 2018 target over the 18 development departments is 0.52. It goes beyond the audit's scope. No choice depends on it: the plan already puts earlier emigration in every model and fixes the comparison rules. It is not reported as a result |

**Open, for the owner:** download fresh `HOGAR_BDP.csv` from INE and compare (D-02); check INE's terms of use (D-03).
