# Guatemala emigration: what 2002 conditions went with leaving, 2008–2018

**Status: in progress.** Parts 1 to 3 have results (see the [CHANGELOG](CHANGELOG.md)); Part 4, the probability of
leaving by household traits, is designed but not yet run. Every rule a part is judged by is committed here before its
models are fitted, so anyone can check the rules came first.

## The question

Guatemala's 2018 census lists, for each household, the members who left the country and the year they left. The
2002 census describes every municipality before that wave: services, housing, schooling, farm work, language,
distance to the border. **Which 2002 conditions went with more emigration in 2008–2018, beyond what earlier
emigration already predicts?**

The answer is about **municipalities and groups, never about a family or a person.** No score for a household or
a person is ever computed for publication, stored or shown.

## What is here

| Path | What |
|---|---|
| [`docs/plan-emigration-drivers.md`](docs/plan-emigration-drivers.md) | The approved plan: four parts (predict, what matters, types, probability by traits), the models and the rules that pick between them, and what two cold reviews changed |
| [`docs/crosswalk-check.md`](docs/crosswalk-check.md) | Step 1 of the plan: mapping the 9 municipalities created after 2002 back to their 2002 parent |
| [`docs/results-prediction.md`](docs/results-prediction.md), [`docs/results-part2.md`](docs/results-part2.md), [`docs/results-part3-municipios.md`](docs/results-part3-municipios.md) | Results so far: Part 1 (predicting emigration), Part 2 (which conditions matter) and Part 3 (municipality types) |
| [`data/ine2002/`](data/ine2002/) | The 2002 census report's annex tables, extracted from a scan and checked against the report's own printed totals (5,008 of 5,016 columns sum exactly) |
| [`data/crosswalk/`](data/crosswalk/) | The 2018 → 2002 municipality crosswalk and the population check behind it |
| [`CHANGELOG.md`](CHANGELOG.md) | Every change, newest first |

## Sources

- INE Guatemala, *Censos Nacionales XI de Población y VI de Habitación 2002: Características de la población y de
  los locales de habitación censados*, July 2003 (with UNFPA).
- INE Guatemala, *XII Censo Nacional de Población y VII de Vivienda 2018*, public microdata. Only aggregates derived
  from it are kept here; no record-level data is in this repository.

Cite INE as the source of every figure.

## Limits, stated before any result

- Results are associations at the municipal level, never causes and never traits of the people who left.
- Households that emigrated entirely are missing from the 2018 count, most likely where emigration was highest.
- Earlier emigration (1992–2002) is known only by department.

Copyright HMotaA. All rights reserved (see the repository [LICENSE](../../LICENSE)).
