# Data decisions (data-audit, 2026-12-08; revised the same day after a cold review)

One line per decision: what, why, and the number behind it. Counts are in `reports/data_quality.json`; the contract is
`tests/test_data_contract.py`.

**What was read, and where.**
- **2018 outcome by municipality** (target, upper bound, rates): only for the 266 development municipalities.
- **2018 file-quality counts** (D-02, D-09): computed on the national files, so they include the 4 locked test
  departments. They are national totals only, never broken down by department or municipality.
- **2002 inputs of the test departments** (D-07, D-13, D-17): read for completeness, sum and drift checks. These are
  2002 inputs, not 2018 values.

| # | Decision | Why (the number) |
|---|---|---|
| D-01 | `MIGRACION_BDP.csv` is used as is | Its SHA-256 equals INE's published hash |
| D-02 | `HOGAR_BDP.csv` is used | Its SHA-256 differs from INE's published hash at the same size (417,491,714 bytes); the file starts with a byte-order mark, a likely but unconfirmed cause. **Content checked against INE's published table B2.2:** households per municipality are equal in all 340 municipalities (0 disagree, largest gap 0), total 3,275,931; every listed emigrant's household is in it (167,767 of 167,767). Owner decision (2026-12-08): no fresh download; the content check is enough. The cause of the hash difference stays unconfirmed |
| D-03 | Only municipal aggregates are committed; raw 2018 rows stay outside the repo | Privacy rule; INE's terms of use not yet checked (open) |
| D-04 | Unit = municipality on 2002 boundaries, keyed by its parent's 2018 code (`muni_2002`) | The 9 municipalities created after 2002 are folded into their parent (`docs/crosswalk-check.md`) |
| D-05 | 2002 tables joined through the row key `filas_2002_a_codigo.csv`, never by name or row alone | 172 of 331 rows are spelled differently across tables; A2 prints two Santa Rosa municipalities in the opposite order. 19 exact identities between tables hold at every development municipality (all tested) |
| D-06 | The 5 average columns (B2 rooms and persons per bedroom; C1 persons per household, total, urban, rural) are dropped: 1,655 cells | Their decimal point was lost in the scan (547 for 5.47); averages are recomputed from counts when needed |
| D-07 | Household size for the "Age and households" theme = `d1__poblacion_particulares / c2__total_hogares`, not A3 or C1 | Both are complete for all 331 municipalities; A3 has 74 doubtful cells and C1's averages are unusable (D-06). Plan amendment 2 |
| D-08 | The 74 empty cells (Cuadro A3, five columns, in 26 municipalities: all of Zacapa and Chiquimula, 5 of Izabal) are **not imputed** | A3 feeds no theme after D-07; the cells are empty because page 89 is blurry, not because of their values |
| D-09 | The 9999 years and the emigrants without details are never inputs; they enter only the upper bound | They come from the same 2018 roster as the target (plan §3, amendment 1). National counts: 12,368 years not declared; 58,866 emigrants without details; 27,212 households said yes but listed nobody |
| D-10 | No rows dropped | 0 duplicate keys, 0 exact duplicate rows, 0 negative values, 0 violations of the target chain (2009–2018 ≤ 2008–2018 ≤ upper bound ≤ households that said yes ≤ households) |
| D-11 | Extremes kept | Target from 0.01% to 32.41% of households (median 3.26%). The minimum is Senahú (1608): 2 of 16,573 households, confirmed by an independent SQL count; there the upper bound is 69 households, because 213 emigrants have no details. A low lower bound with a wide gap means missing detail, not low emigration. 6 municipalities have under 1,000 households (smallest 545). **They count fully in the primary score** (plan §5, one municipality = one unit); the binomial weights act only inside the model. Household growth 2002→2018 runs from 1.02 to 2.36 |
| D-12 | Split stays as locked: 4 whole departments, leave-one-department-out inside the 18 others | Entity = municipality, grouped by department (department-level inputs are shared). Folds are uneven: 5 to 31 municipalities per development department (Izabal 5, Huehuetenango 31) |
| D-13 | Drift reported, not gated | Whole-department split. Measured on 223 of the 228 inputs (the 5 A3 columns with empty cells left out), each divided by its municipality's population (a rough common base used only for this check; the themes use their own bases, D-14): adversarial AUC 0.87, 207 of 223 with PSI > 0.1. This is why the 4 test departments are a sanity check only (plan §5 step 9) |
| D-14 | Encoding and scaling are per model, fitted inside training folds; each share has its stated base, and one reference category is left out per block | Population tables (A) use their own table total; household tables (B, C2) use households; dwelling tables (D2–D5) use private dwellings. Shares in a block sum to 1, so leaving out one keeps the theme PCA and the regression stable |
| D-15 | Base rate recorded | 3.83% of development households had an emigrant leave in 2008–2018; the upper bound adds a median 0.96 points per municipality (max 6.10) |
| D-16 | The 2018 geography inputs are built and audited (`src/geo2018.py`, B-003) before any model: `data/derived/geo_2002.csv` (centres and distances) and `vecinos_2002.csv` (neighbours), for all 331 municipalities. They are inputs, never outcomes, and read no emigration column (a test enforces it) | The 2018 coordinates are **one point per populated place** (19,713 points), not per dwelling, so the "household-weighted centre" is the mean of place points weighted by their households. Shift from the unweighted mean of places: median 0.88 km, 90th percentile 2.94 km, largest 22.3 km (1704, Petén). Recomputed by a second path (streamed CSV reader; border by exact great-circle distance to the line densified every 50 m): centres equal within rounding (5×10⁻⁷°), counts equal, capital distance within 0.0006 km, border distance within 0.34 km (the flat projection over long straight segments). A 2018 measurement, disclosed (plan §3) |
| D-18 | Capital point = the household-weighted 2018 centre of municipality 101 (Guatemala City), not a typed coordinate. Border = Natural Earth 1:10m Guatemala–Mexico line (`data/geo/`, downloaded on the owner's word 2026-12-08) | Distances: capital 0 to 297 km (median 97), border 3.1 km (1217 Ayutla) to 237 km (median 98). Correlation of the two distances over development municipalities −0.55, so both stay as separate inputs |
| D-19 | Households without coordinates (28,782, 0.88%) are left out of the centres, not imputed; 9 municipalities exceed 5% | Largest: 808 (27.7% of 1,956 households), then 1704 (9.4%), 2215 (8.9%), 202 (7.5%). A centre from 72% of households can still shift; flagged, not corrected. 808 is a development municipality |
| D-20 | Neighbour list = Delaunay triangulation of the centres (976 edges, 4 to 10 neighbours each), proposed for the pre-registration as the graph for Moran's I and BYM2 | Connected for all 331 and for the 266 development municipalities alone (739 edges, each with at least 2). 11 edges exceed 100 km; they lie on the hull and across large Petén, Izabal and coastal municipalities (largest 212 km, 1305–1704), and one (509–1107, 120 km) runs along the coast past Suchitepéquez, a test department. To pre-register: the full Delaunay graph as primary, a k = 5 nearest-neighbour graph as the sensitivity check |
| D-17 | 11 category rows that do not sum to their table total are kept, flagged and pinned by a test; 6 are in development municipalities | 32 category blocks checked on all 331 municipalities. 28 hold everywhere. The 4 that fail do so in rows that cancel within one department, and each holds a cell the extraction derived from the department total or resolved by the column sum. Development: D1 vacant dwellings (1301 −6, 1302 +64, 1304 +2, 1307 −60) and D5 floor (2009 −3, 2010 +3). Test departments: A2 language (1503, 1508, ±3) and A8 industry (1221, 1226, 1227; up to 11). The largest is 64 of 2,463 vacant dwellings (2.6%); D1 vacancy feeds no theme. **D5 floor feeds the Housing theme** (its dirt-floor share is the sign anchor): there the gap is 3 of 6,025 and 3 of 2,396 dwellings (at most 0.13%), too small to move a share by more than 0.13 points. Fixing them needs the scan re-read |
| D-21 | Municipality 906 kept with its 8.5% activity rate (1,245 economically active of 14,629 aged 7 and over), the lowest of the development set | The value is the printed figure and agrees with its department total; an extreme is not an error (data-audit A6). It enters the Labour theme like any other municipality |
| D-22 | Theme definitions fixed in `config/themes.json` before any outcome model; Housing's `rancho_o_improvisada` share dropped | Its first-component loading was 0.00 on the development data, so it added nothing to the index. Explained variance of each theme's first component on development: Services 0.57, Housing 0.55, Education 0.75, Farm 0.50, Labour 0.62, Age 0.49 |


## 2018 microdata for Parts 3 and 4 (audit 3.2, 2026-12-13)

National aggregate queries only (`reports/data_quality_part4.json`; contract `tests/test_data_contract_2018.py`).

| # | Decision | Why (the number) |
|---|---|---|
| D-23 | `PERSONA - BDP.csv` is used | Its SHA-256 and size differ from INE's listing (3,181,672,941 bytes against 3,510,737,511; cause unknown, likely a re-save). **Content checked against INE's published table A1:** 14,901,286 rows, the census total; persons and men equal A1 in all 340 municipalities, and every department by sex and by each of 21 five-year age bands (0 of 462 cells disagree) |
| D-24 | `VIVIENDA_BDP.csv` is not needed downstream | `PCP5` = 15 marks exactly the 43,752 people in collective dwellings (42,536) or with no dwelling (1,216), and they are the only people outside a household. All 3,275,931 households are in private dwellings (`PCV1` 1–6). Its hash also differs from INE's listing; it was used only for this check |
| D-25 | Universe: the 14,857,534 people with `PCP5` ≠ 15, in 3,275,931 households; no household excluded | Exactly one head (`PCP5` = 1) in every household; each household's person rows equal its `TOTAL_PERS`; 0 duplicate keys. The design's exclusion rule for headless households drops nothing |
| D-26 | Ages kept as recorded | `PCP7` runs 0–124 (1,173 people aged 100+); the risk set uses only ages 10–59. `PEI4` runs 0–106, with 38 emigrants aged 90+ at departure; the dictionary has no "not declared" code for it. They never enter the risk set and count only as adults 60+ in the rebuild |
| D-27 | Blank `PCP15` and `PCP17_A` are skip logic, not missing | Blank for exactly the 1,334,389 people aged 0–3 (asked from age 4). Identity and language use members aged 10+, and schooling members aged 25+, so no blank enters. `PCP15` = 98 ("does not speak", 13,996) falls in "other", as the design says |
| D-28 | Emigrant counts tie out | `PEI2_E` equals the number of emigrant rows in every household (0 of 3,275,931 differ). 30,076 households report more emigrants than they listed (58,866 unlisted, D-09) |

## Disclosure (not a decision)

During the first version of this audit one outcome association was computed. The department-level correlation between
the 1992–2002 rate and the 2018 target, over the 18 development departments, is 0.52.
- It goes beyond an audit's scope and is not a result.
- The comparison rules and thresholds in plan §5 were committed in `93920e0` (2026-12-08, before the audit), with
  amendment 1 in `65128c2`. None has changed since.
- No further outcome association is computed until the pre-registration commit.

**Open, for the owner:** INE's terms of use (D-03). Closed: no fresh `HOGAR_BDP.csv` download (D-02, owner decision 2026-12-08).
