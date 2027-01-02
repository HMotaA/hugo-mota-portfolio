# Data card: Guatemala emigration study

What the study reads, what it keeps, and where it can mislead. Every number below links to its file or names its outside source. Dates are 2026-12 unless stated.

## Sources

| Source | Publisher | What is used | Where the facts are |
|---|---|---|---|
| 2018 Population and Housing Census, public microdata (household, emigrant and person files) | INE Guatemala | The outcome (households with an emigrant who left in 2008–2018) as municipal aggregates; Parts 3 and 4 as municipal or larger aggregates, built on the 18 development departments; remittances for all 22 | `docs/data-decisions.md` D-01, D-02, D-23 to D-28; `reports/data_quality.json`, `reports/data_quality_part4.json` |
| 2002 census report (scanned printed tables) | INE Guatemala | The inputs: municipal tables A to D, and tables 16 and 17 (households with an emigrant 1992–2002 by department and area) | `data/ine2002/README.md`; `docs/results-extraction.md` |
| Guatemala–Mexico border line | Natural Earth 1:10m | Distance to the Mexican border | `docs/data-decisions.md` D-18 |

To repeat the parts that read the microdata, a researcher must get these files from INE: `PERSONA - BDP.csv`, `HOGAR_BDP.csv`,
`MIGRACION_BDP.csv` and the dwelling file. They are not in the repository; [where INE offers them, and their hashes](REPRODUCE.md#the-2018-files-from-ine).

The 2018 microdata never leaves the Mac: only municipal or larger aggregates are in the repository (D-03), and every
published cell passes the suppression rules (below), except in the study inputs in `data/derived/` (see "Why the input tables keep small counts").

## Units and the split

- **Unit:** the municipality on 2002 boundaries; the 9 municipalities created after 2002 are folded into their parent
  (D-04, `docs/crosswalk-check.md`). 331 municipalities in 22 departments.
- **Split:** 4 whole departments (65 municipalities) were locked as a test set, and the 18 others (266 municipalities)
  are the development set (`data/derived/README.md`, D-12). The test departments were opened once, at step 9 of the
  plan (`docs/rule-test-lock.md`), so they are **not a clean holdout** for anything after it. Their municipal shares
  were opened at step 9; Part 4's outcomes for them were opened once more on 2026-12-14 (D-34, `docs/results-part4.md`
  section 6). The development and test departments differ sharply in their 2002 inputs (adversarial AUC 0.87, D-13).

## The outcome (2018)

- 2,835,795 development households, 108,601 of them with an emigrant who left in 2008–2018, recomputed by SQL from the
  raw files (`data/derived/README.md`): a base rate of 3.83% (D-15).
- Published municipal shares run from 0.14% to 32.41%; the median of all 266 is 3.26% (D-11).
- An upper bound of what households declared adds the emigrants whose year is not declared (12,368 nationally) and those the household reported
  but did not list (D-09, D-28: 30,076 households reported 58,866 more emigrants than they listed). They never enter
  as inputs.

## The inputs (2002)

- The report's municipal tables were read from the scan into 75,468 cells; each value is confirmed by the printed
  department total or left empty and flagged doubtful, except that nine count columns belong to no row sum, so two misreads
  that cancel would pass; three cells there still look wrong (`data/ine2002/README.md`; `docs/prereg-error-budget.md`, pre-run
  facts).
- **What "urban" means:** INE's own class (2002 report, pp. 17 and 259): seats of departments and municipalities, with no minimum size stated;
  other places that are a *colonia* or condominium or have more than 2,000 inhabitants, if at least 51% of homes have electric light and piped
  water inside; and the whole municipality of Guatemala. A small municipality can therefore show a high urban share, and services are partly
  built into it. The 1994 rule was different; the written 2018 rule is the same.
- 74 cells of table A3 (page 89, blurry) are empty and not imputed; A3 feeds no model input (D-08).
- 1,655 cells of five average columns are dropped because the scan lost their decimal point (D-06).
- How well machines read the scan: Qwen misread 2.8% and Claude 2.2% of eligible cells on a sample of cells whose columns already added up, so
  no reader is used alone: published values are checked against the printed totals. Only about 350 of the 75,468 cells name a person's reading (`docs/results-extraction.md`, section 1).
- **The inputs read again (2026-12-30):** of the 15,428 municipal values used for the 18 development departments, 15,425 were read again blind by Claude agents. None was found wrong; 2 have a blotted digit and rest on the printed
  sums; 3 were not read. All readers are of one model family, so a misread they share with us would not show. The inputs of the 4 test departments were not part of it (`docs/checks/reread/README.md`).
  The other 45,146 published values of the 18 departments are used by no emigration model; 45,131 were read the same way by 2026-12-31: none found wrong, 53 unsettled, 15 not read. 45 of the 53 are on page 89, in the part that is blurred in the publisher's own file: two readers did not agree on a number.
- Of the recorded alternative readings that keep every column at its printed total, none touches a model input, so
  the 5 graded claims held in 200 of 200 draws by construction. Single misreads, table 16 and the printed totals are
  not covered, and 82 cells with a recorded alternative in model-input columns ([error budget](results-error-budget.md)) are ruled out only by trusting those
  totals (`docs/results-error-budget.md`).

## Parts 3 and 4 (2018 persons and households)

- 14,857,534 people in 3,275,931 households; the 43,752 people in collective dwellings or with no dwelling are
  outside the universe (D-24, D-25).
- Ages are kept as recorded; blanks from skip logic are not missing values (D-26, D-27).

## Known biases and limits

- **Whole households that left** are not in the 2018 census, so the outcome undercounts emigration from places
  where entire families left (`docs/plan-emigration-drivers.md`). Set against the American Community Survey, the dated records
  miss 37% to 57% of the matching arrivals in the United States in 2010–2018, or 17% to 44% if emigrants with
  no declared year or not listed are counted. These are ranges over assumptions, not confidence intervals
  (`docs/checks/undercount/README.md`). We found no source that says where the missing households left from.
- **Whether women are missed more than men, we cannot tell** (added 2026-12-26, reworded 2026-12-28 and 2027-01-01). Among people whom households listed as having left and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model (2008–2018), 0.29 in the published rates (2008–2017). One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there (groups chosen after the figures were read). But in 2018 people living there without a spouse, partner, parent or child give about 0.25, close to the census (exploratory, one survey year; living so may itself select men). Border arrests, returns from Mexico and a remittance survey, each taken whole, do not clearly: 0.28 to 0.31. Returns from the United States point the other way, to a wider gap: 0.10. If the US survey is right, the gap is narrower than ours; if not, it may be near ours, or wider. Which source is right, we cannot tell: the survey counts people living there, arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference. (`docs/checks/external-validation/`, `docs/checks/whole-households/`)
- **The two censuses ask about emigrants differently** (added 2026-12-30, after the results, from outside sources; no result changes). So their levels are not on one scale:

  | | Census of 2002 | Census of 2018 |
  |---|---|---|
  | Who counts | A member who went to live **permanently** in another country | A person of the household who went to live in another country; the word permanently is not there |
  | Returned people | Not mentioned, on the form or in that part of its manual | Left out: the person must **not have returned yet** |
  | Period | The last 10 years | Since 2002, about 16 and a half years |
  | Details asked | Number of men and of women | Sex, age and year of leaving |
  | Women among those listed | 42.6% of 276,215 | 21.5% of 150,278 (our tables: 18 departments, left in 2008–2018); 22.5% for all 22 departments, 2002–2018 (UNDP) |

  Four readings, which can combine, are open and we choose none: emigration became more male; the 2018 form missed more women than the 2002 form; the forms counted different people ("permanently" may exclude temporary workers); or the 2002 split by sex may be wrong. Forms, sources and limits: `docs/checks/external-validation/README.md`, "The census of 2002".
- **Earlier emigration is known here by department only,** because the printed 2002 report gives no finer table. The public sample of that census, about 10% of households, has the question for smaller areas:
  single municipalities, or groups of neighbours where one had under 20,000 people ([IPUMS International](https://international.ipums.org/international-action/variables/GEO2_GT2002)). We have not used it (added 2026-12-30).
- **People the census missed:** INE estimates that the 2018 census omitted 9% of the population, among other reasons because some private urban developments did not let it in (INE, *Estimaciones y
  proyecciones de población*, slide 13). We found no published rate by municipality. If omission was higher in cities and tied to emigration, it touches the urban association.
- **Destination was never asked:** chapter V of the 2018 form asks each emigrant's sex, age and year of leaving only, so departures to Mexico and to the United States cannot be separated.
- **Who left and came back** is not counted either: Part 4's rates count only people still abroad in 2018, so they are
  probably too low (`docs/results-part4.md` section 8).
- **Recall and listing:** emigrants without a year or not listed enter only the upper bound (D-09); early departures
  are more often forgotten or returned, so part of the rise over time may be recall (`docs/results-part4.md` section 8).
- **Place is where the household lived in 2018** (`docs/plan-emigration-drivers.md` §6b). If a household moved inside Guatemala after someone left, that emigrant is counted in the new place and set beside its 2002 conditions.
  How often this happened was not measured; moves to towns would touch the urban association.
- **Traits measured in 2018:** Part 4 applies 2018 household traits to 2008–2017; size, children and schooling are
  measured after people left (`docs/results-part4.md` section 8).
- **2018 geography for 2002 inputs:** centres are one point per populated place and distances are 2018 measurements
  (D-16).
- **The scan:** the printed department totals and table 16 are themselves readings of the same report, and the
  error budget does not cover them (`docs/results-error-budget.md`).
- **Coordinates:** 28,782 households (0.88%) have no coordinates and are left out of the municipal centres (D-19).
- **File hashes:** three 2018 files differ from INE's published hashes. The household and person files were checked
  against INE's published tables (D-02, D-23); the dwelling file, used only for the earth-floor indicator, was not
  (D-24, D-32).
- **Table sums:** every 2002 row without an empty cell meets its printed totals since 15 misread cells were corrected (D-41). The 26 rows of table A3 with empty cells can't be checked this way. Nine count
  columns belong to no row sum, so two misreads that cancel would pass: six such cells of C2 were corrected, and three more look wrong and are still published (D-44); no model uses them.
- **Terms of use:** INE's terms of use for the microdata are still unchecked (D-03, open).
- **Ecological level:** every result is about municipalities or groups, never about a person or a household.

## Suppression (published tables)

A municipal cell needs at least 1,000 households and 10 emigrant households; a Part 4 cell at least 1,000
person-years and 10 events; a Part 3 cross-tab cell at least 10 emigrants; a look-alike label a count of at least 50
in a household type of at least 1,000 households nationally. In the municipal report tables, the 17 municipalities
under the municipal limits show no emigrant count, share or gap (D-35), and figures over all municipalities are
rounded, withheld or taken over the shown ones so that no count can be worked out (D-40). **Exception:** the study
inputs in `data/derived/` still hold the counts of the 15 hidden development municipalities; only the 2 hidden test
ones are protected. Complementary suppression is checked across tables (`src/suppress.py`, `config/suppression.yaml`, D-33).

### Why the input tables keep small counts

The report tables and the site do not show a municipality's emigration figures under the limits above, so that nobody reads a rate built on a handful of households. The input tables in `data/derived/` keep them. They are sums of the
census files that INE offers for public download, so hiding our copy would protect nobody, and it would stop others from checking the study. They hold sums by municipality only: no names, and no row for a household or a person. Please don't publish rates for the smallest
municipalities from them.
