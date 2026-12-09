# Design note: Part 4, probability of leaving by traits (draft, 2026-12-09)

Implements plan §6b (approved 2026-12-08). The plan asks for this short note before Part 4 starts. It turns §6b into
concrete variables, codes and steps, and records what the 2018 files allow. The rules that pick a winner were set in
§6b and are **not** changed here. The pre-registration for Part 4 (`docs/prereg-part4.md`) will be written and
committed from this note before any outcome is read.

**Order (Hugo, 2026-12-09: "the main plan stays in place"):** the plan's order holds: step 9 for Parts 1–2, then
Part 3 (types, clustering), then Part 4. The household rebuild (step 2 below) is built once in Part 3 and reused
here. Nothing in this note replaces the plan; where it corrects §6b, it says so.

**The question (Hugo, 2026-12-09):** how likely is a person to emigrate, given their traits?

## 1. What the 2018 files allow (checked 2026-12-09)

| File | Rows | What it gives Part 4 |
|---|---|---|
| `MIGRACION_BDP.csv` | 242,203 emigrants who left since 2002 | sex (`PEI3`), age when they left (`PEI4`), year they left (`PEI5`), household keys |
| `PERSONA - BDP.csv` (3.2 GB) | 14,901,286 people present in 2018 | sex, age, relation to head, ethnicity, language, schooling, work |
| `HOGAR_BDP.csv` | households | area, housing; `PEI1`/`PEI2`/`PEI2_E` (emigrant counts); `PCH15` remittances |

- **Emigrant counts:** 187,756 men and 54,447 women. 180,356 left in 2008–2018 and 12,368 have year 9999 (as in plan
  §3). By age when they left: 233,835 were 10–59, 6,697 were under 10, and 1,671 were 60 or over or not declared.
- **The central limit.** An emigrant was not there to answer, so for an emigrant the census has **only sex, age, year
  and household**. The person's own schooling, work or language is unknown for everyone who left. A model given
  stayers' own schooling would learn "has a schooling answer → stayed", which is a leak.
  - So the person-level "X, Y, Z" are **sex, age and year**.
  - Everything else describes the **household** (from 2018) or the **municipality** (from 2002).
  - This is plan §6b, made concrete.

## 2. Variables (fixed here, codes from the official dictionaries)

| Level | Variable | Source | Coding |
|---|---|---|---|
| Person | sex | `PEI3` / `PCP6` | 1 man, 2 woman |
| Person | age that year | `PEI4`, or `PCP7` moved back | 5-year bands 10–14 … 55–59 |
| Person | calendar year | `PEI5` / risk set | 2008 … 2018 |
| Household (2018 proxy) | area | `AREA` | urban, rural |
| Household (2018 proxy) | head's schooling | `PCP17_A` of the person with `PCP5 = 1` | none, primary, secondary or more, not declared (own category) |
| Household (2018 proxy) | head's self-identification | `PCP12` of the head | Maya, Ladino, other (Garífuna, Xinka, Afro, foreign); not declared (own category) |
| Household (rebuilt) | size that year | members, with emigrants added back (§3) | 1–2, 3–4, 5–6, 7+ |
| Household (rebuilt) | children under 10 that year | same | 0, 1–2, 3+ |
| Municipality (2002) | the four themes from Part 2 | `data/derived` | standardised, as in Part 2 |
| Municipality | department | code | random intercept (logistic) or category |

**Left out on purpose:**
- **Remittances (`PCH15`):** a result of emigration, so it would leak the outcome.
- **Housing and appliances:** remittances buy them (plan §6b).
- **`PEI1`/`PEI2`:** these are the outcome itself.
- **Language community (`PCP13`):** nearly the same as self-identification within Maya households, and it would split
  cells too thin. It is reported in descriptives only.

## 3. Steps

1. **Data audit** (`data-audit` skill, phase A) of the three files, by aggregate queries only. It checks:
   - household keys join (`DEPARTAMENTO`, `MUNICIPIO`, `NUM_VIVIENDA`, `NUM_HOGAR`);
   - `PEI2_E` equals the number of emigrant rows per household;
   - every household has exactly one head;
   - codes match the dictionary;
   - "not declared" counts;
   - the field dates of the 2018 census, which make 2018 a partial year.

   The results go to `reports/data_quality_part4.json` and `docs/data-decisions.md`.
2. **Household rebuild** (plan §6): for each year *t*, the household is its 2018 members who were alive at *t* (by
   moving their ages back), plus emigrants who had not yet left by the start of *t*. The census does not say whether
   an emigrant was the head, so the head is the 2018 head, stated as a proxy. This corrects plan §6b, which assumed
   the head could be identified after the rebuild.
3. **Person-year cells** with DuckDB, which reads the CSVs on disk (DuckDB 2.0.1 is installed).
   - One row per (sex × age band × year × area × head's schooling × head's identification × size band × children
     band × municipality), holding person-years and events.
   - Risk set as in §6b: ages 10–59, entry at the later of 2008 and age 10.
   - Year-9999 emigrants are handled by the two bounding runs.
   - Only these aggregates are written. No person rows leave DuckDB.
4. **Timing run** on development data. It decides whether the logistic model keeps municipality as a random effect,
   before any held-out score is read (§6b).
5. **Pre-registration** `docs/prereg-part4.md`: the §6b rules plus the values from steps 1–4, committed first.
6. **Bake-off**, leaving out one of the 18 development departments at a time, with the §6b winner rule, calibration
   limits and intervals. The 4 locked departments are opened once, after, as in step 9.
7. **Outputs:**
   - probability tables for the fixed trait profiles, with intervals;
   - the logistic coefficients, published as adjusted associations;
   - a reliability curve.

## 4. Tools (disclosed substitution, same as amendment 2 of Part 2)

LightGBM and PyTorch are not installed. Installing them would mean downloading packages. The plan's models are built
with installed scikit-learn 1.9.0 instead, which accepts case weights for both:
- **Gradient boosting:** `HistGradientBoostingClassifier`, the same histogram algorithm family as LightGBM, with
  person-year counts as weights.
- **Neural network:** `MLPClassifier`, a deep ensemble of 5 fixed seeds.
- **Logistic regression:** R `mgcv` (binomial on cells, department random intercept), as in Part 2.

## 5. Risks this note adds to plan §8

| Risk | Handling |
|---|---|
| Person-level traits are only sex, age and year | stated on the page and in every table title; the household and municipality traits are proxies |
| 2018 is a partial year (fieldwork mid-year) | exposure for 2018 scaled to the fieldwork date found in step 1, or 2018 dropped; decided in the prereg |
| People who emigrated and came back count as stayers | stated bias (probabilities are of leaving and still being away in 2018) |
| Whole households that left are missing | plan §3 bias, stated; probabilities for those profiles are underestimates |
| Cells too many or too thin | bands above; published crossings need ≥1,000 person-years and ≥10 events (§6b) |
