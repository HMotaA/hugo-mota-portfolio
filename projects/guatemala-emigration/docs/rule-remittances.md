# Rule: the municipal share of households receiving remittances (T-P305, site chapter 7), before computing (2026-12-15)

The plan's Part 3 tables include, for the site's chapter 7, each municipality's share of households that receive
remittances. This file fixes the definition, the base and the publication rule before any share is computed.

## Definition

- **Question:** `HOGAR_BDP.csv` `PCH15`, "¿Recibe remesas con regularidad por parte de personas que viven en el
  extranjero?" (official dictionary, `Diccionario_Base_HOGAR.xlsx`): 1 = Sí, 2 = No. Any other value, or a blank, is
  outside the base and counted as **not declared**.
- **Unit and place:** households of the 2018 file, placed in their 2002 municipality with the crosswalk
  (`data/crosswalk/crosswalk_2018_to_2002.csv`, parent codes, as `src/target2018.py` does).
- **Share** = households answering 1 / households answering 1 or 2, with a Wilson 95% interval. The base and the
  number not declared are published beside it.
- **All 331 municipalities** (development and test departments), with a `conjunto` column. `PCH15` is not the
  prediction target, and the test departments' 2018 outcomes were already opened once at step 9.

## Publication

- A municipality's share and interval are shown only if **both** counts behind it (households answering 1 and
  households answering 2) are at least 10, the cell minimum of design-part3 §6. The base is published, so either
  count can be recovered from the share; both must therefore meet the minimum. Otherwise the share and interval are
  blank and `mostrado` is false; the base and the not-declared count stay.
- Only aggregates are written; the script prints totals only.

## What it is and is not

- Remittances follow emigration: this is a description of places in 2018, never an input to any model (design-part4
  excludes `PCH15` for that reason).
- It is self-reported "regularly", so households that receive occasional transfers answer "no"; the share is a
  lower bound on households that ever receive remittances.
- Places, not people: it says what share of a municipality's households reported regular remittances.

## Outputs

- `reports/remesas/remesas_municipio.csv`: `muni_2002, departamento, conjunto, hogares_base, si, no_declarado,
  cuota, ic_inf, ic_sup, mostrado` (`si` blank when not shown).
- `reports/remesas/resumen.json`: national totals (households answering 1, 2 and not declared) and the number of
  municipalities shown.
