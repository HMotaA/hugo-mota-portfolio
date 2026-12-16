# Design note: Part 4, probability of leaving by traits (v2, deviations approved 2026-12-09)

This note implements plan §6b (approved 2026-12-08). The plan asks for a short note like this before Part 4 starts.
It turns §6b into concrete variables, codes and steps, and records what the 2018 files allow. The rules that pick a
winner were set in §6b and are **not** changed here. Where the files make a §6b detail impossible, the change is
listed as a dated deviation in §6 of this note, with its reason, before any outcome is read. The pre-registration
(`docs/prereg-part4.md`) is written from this note and committed before any Part 4 outcome is read.

**Order (Hugo, 2026-12-09: "the main plan stays in place"):** the plan's order holds:
1. step 9 for Parts 1–2;
2. Part 3 (types, clustering);
3. Part 4.

The household rebuild (step 2 below) is built once in Part 3 and reused here.

**The question (Hugo, 2026-12-09):** how likely is a person to emigrate, given their traits?

**v2:** revised after a cold review (3 blockers, 6 major issues; all addressed below).

## 1. What the 2018 files allow (checked 2026-12-09)

| File | Rows | What it gives Part 4 |
|---|---|---|
| `MIGRACION_BDP.csv` | 242,203 emigrants listed with details (left since 2002) | sex (`PEI3`), age at departure (`PEI4`), year (`PEI5`), household keys |
| `PERSONA - BDP.csv` (3.2 GB) | 14,901,286 people present in 2018 | sex, age, relation to head, self-identification, first language, schooling |
| `HOGAR_BDP.csv` | households | area; `PEI1`, `PEI2`, `PEI2_E` (emigrant counts); `PCH15` remittances |

**Emigrants listed:**
- By sex: 187,756 men and 54,447 women.
- By year: 180,356 left in 2008–2018 and 12,368 have year 9999.
- By age at departure: 233,835 were 10–59, 6,697 were under 10, and 1,671 were 60 or older or not declared.
- **Not listed (plan amendment 1):** households report 58,866 more emigrants with no details, and 27,212 households
  answered "yes" but listed nobody.

**The central limit.** For an emigrant, the census has **only sex, age, year and household**. Their own schooling,
work and language are unknown, because they were not there to answer. So the person-level traits are **sex, age and
year**. Everything else describes the **household** (measured in 2018) or the **municipality** (2002).

**No input may come from the person's own 2018 answers.** A stayer has them and an emigrant never does, so the model
would learn "answered = stayed".

## 2. Variables and codes (from the official dictionaries)

| Level | Variable | Source and codes | Categories |
|---|---|---|---|
| Person | sex | `PEI3` / `PCP6`: 1 man, 2 woman | 2 |
| Person | age that year | §3 arithmetic | 5-year bands 10–14 … 55–59 (10) |
| Person | calendar year | 2008 … 2018 | 11 |
| Household | area | `AREA`: 1 urban, 2 rural | 2 |
| Household | identity and language | majority of 2018 members aged 10+: `PCP12` = 1 (Maya) with a Mayan first language (`PCP15` 1–22) → *Maya, Mayan-speaking*; `PCP12` = 1 with `PCP15` = 25 → *Maya, Spanish-speaking*; `PCP12` = 5 → *Ladino*; anything else (2, 3, 4, 6, other languages) → *other*; ties → the head's answer | 4 |
| Household | adult schooling (**extended model only**, §6) | highest `PCP17_A` among 2018 members aged 25+: 1–2 *none or pre-primary*; 3 *primary*; 4–7 *secondary or more*; no adult or not declared → *not declared* | 4 |
| Household (rebuilt) | size that year | §3 rebuild | 1–2, 3–4, 5–6, 7+ |
| Household (rebuilt) | children under 10 that year | §3 rebuild | 0, 1–2, 3+ |
| Municipality (2002) | all plan §4 inputs | the 6 PC1 themes (Services, Housing, Education, Farm work, Labour market, Age and households); urban share; Maya share; Mayan-language share; border distance; capital distance; 1992–2002 department emigration rate | 12 numeric |
| Department | random intercept | **logistic model only**; set to 0 for a held-out department | — |

**How the municipality inputs are built (plan §4):**
- **One PCA fit** on the 18 development departments, with the §4 sign anchors. It is not refitted per fold.
- The 2018 municipality (340) is mapped to its 2002 municipality (331) with the existing crosswalk
  (`data/crosswalk/`, plan §5 step 1).
- Gradient boosting and the MLP get **no department input** (plan §5(d)).

**Who is included:**
- Private households only. Dwellings with `PCV1` 10 (collective) or 11 (no dwelling), and people with `PCP5` = 15,
  are excluded.
- A household with no head (`PCP5` = 1) or more than one is counted in the step 1 audit and excluded.

**Left out on purpose:**
- **Remittances (`PCH15`):** a result of emigration, so it would leak the outcome.
- **Housing and appliances:** remittances buy them (plan §6b).
- **`PEI1` and `PEI2`:** they are the outcome.
- **Each person's own 2018 schooling, work and language:** the leak described in §1.

## 3. Steps

**Step 1. Data audit** (`data-audit` skill, phase A), by aggregate queries only:
- the household keys join (`DEPARTAMENTO`, `MUNICIPIO`, `NUM_VIVIENDA`, `NUM_HOGAR`);
- `PEI2_E` equals the number of emigrant rows per household;
- heads per household (exactly one expected);
- codes outside the dictionary;
- "not declared" counts;
- how many households have unlisted emigrants (`PEI2` > `PEI2_E`).

Results go to `reports/data_quality_part4.json` and `docs/data-decisions.md`. The fieldwork dates (July–August 2018)
are already in plan §3.

**Step 2. Household rebuild** (plan §6). For each year *t* from 2008 to 2018, the household is:
- every 2018 member with `PCP7 − (2018 − t) ≥ 0` (born by *t*), with age `PCP7 − (2018 − t)`; plus
- every listed emigrant with `PEI5 ≥ t`, with age `PEI4 − (PEI5 − t)`, if that age is ≥ 0.

Emigrants with year 9999 follow the bounding run in use (step 3). Unlisted emigrants (no age) cannot be added back.

**Proxy biases, stated:**
- 2018 members who joined after *t* are counted as present at *t*.
- People who died before 2018 are missing.
- Households with unlisted emigrants are rebuilt too small. A sensitivity run drops households with `PEI2` > `PEI2_E`.

**Step 3. Person-year risk set and cells** (DuckDB 2.0.1 reads the CSVs on disk; only aggregates are written).
- **Stayer** (2018 member): one row for each year *t* in 2008–2018 where their age at *t* is 10–59. Event = 0.
- **Emigrant** (listed, `PEI5` in 2008–2018): one row for each year from max(2008, the year they turned 10) to `PEI5`,
  with ages from `PEI4 − (PEI5 − t)` kept within 10–59. Event = 1 in the `PEI5` row only.
- **Emigrants who left under 10:** they enter only as household children.
- **Ages:** a mid-year census can put an age off by one year, which is stated.
- **Year-9999 emigrants**, under the two bounding runs (plan §3):
  - **(a) excluded:** no rows, and not added back in the rebuild;
  - **(b) imputed:** a year is drawn from their municipality's declared-year distribution over 2002–2018, using 20
    imputations with seeds from `SeedSequence(20261209)`. If the draw falls in 2008–2018 the person enters as above;
    otherwise they have no rows.
- **Unlisted emigrants:** no rows in either run. This is a stated undercount, like whole-household emigration.
- **The 2018 partial year:** 2018 is kept (decision 2), with year as a covariate. The **published** yearly
  probabilities use 2008–2017 only, so the partial 2018 year (about 0.58 of a year up to the 31 July midpoint) never
  shows as a low annual rate. Fixed here, before outcomes.
- **Cell key:** sex × age band × year × area × identity-language × size band × children band × 2002 municipality,
  plus adult schooling in the extended model. Each cell holds person-years and events. Upper bound on cells:
  2 × 10 × 11 × 2 × 4 × 4 × 3 × 331 ≈ 7.0 million (× 4 with schooling). The timing run reports how many are non-empty.

**Step 4. Timing run** on development data. If one logistic fit with a municipality random intercept takes more
than **30 minutes**, municipality enters only through its 2002 inputs plus the department random intercept (§6b).
This is decided before any held-out score is read.

**Step 5. Pre-registration** `docs/prereg-part4.md`. It holds the §6b rules and the values fixed here:
- the inner validation split for recalibration: 3 training departments, drawn with seed stream 1 of
  `SeedSequence(20261209)`;
- 2,000 department-cluster bootstrap resamples;
- the 5 MLP seeds: stream 2, spawn 5;
- the fixed list of published crossings;
- the hand check.

**Step 6. Bake-off**, leaving out one of the 18 development departments at a time. It uses the §6b winner rule,
calibration limits and intervals. The 4 locked departments are opened once, after, as in step 9.

**Step 7. Outputs:**
- probability tables for the fixed profiles, with intervals;
- logistic coefficients, published as adjusted associations;
- a reliability curve.

Every table title says: "left in that year and still abroad in 2018" (return migrants count as stayers).

## 4. Tools

LightGBM and PyTorch are not installed, and installing them means downloading packages. The plan's three models are
therefore built with installed tools:
- **Gradient boosting:** scikit-learn 1.9.0 `HistGradientBoostingClassifier`, the histogram algorithm LightGBM uses,
  with person-year counts as `sample_weight`.
- **Neural network:** `MLPClassifier`, which accepts `sample_weight` in 1.9.0 (checked 2026-12-09); a deep ensemble
  of 5 seeds.
- **Logistic regression:** R `mgcv` (binomial on cells, department random intercept), as in Part 2.

The precedent is Part 2's pre-registration, amendment 2 (`docs/prereg-part2.md`: "how each model is implemented"),
not the plan's §4 amendment 2.

## 5. Risks this note adds to plan §8

| Risk | Handling |
|---|---|
| Person-level traits are only sex, age and year | stated on the page and in every table title; household and municipality traits are proxies |
| 2018 household traits are measured after departures (§6) | traits shared across the household (identity and language) in the core model; adult schooling only in an extended model, with the gap reported |
| Partial 2018 | year covariate; published years 2008–2017 (§3 step 3) |
| Return migrants count as stayers | "still abroad in 2018" in every title |
| Whole households and unlisted emigrants missing | stated undercounts; sensitivity run without households where `PEI2` > `PEI2_E` |
| Cells too many or too thin | the bands above; a published crossing needs ≥1,000 person-years and ≥10 events (§6b) |

## 6. Deviations from plan §6b (dated 2026-12-09, before any Part 4 outcome)

1. **The head's traits become household traits.** §6b says the head's traits are taken after the rebuild. The census
   does not say whether an emigrant was the head, so this cannot be done. Using the 2018 head instead would leak the
   outcome: where the head left, the 2018 head is a replacement (often the spouse), with different schooling and
   identity. The replacement:
   - **Core model:** household identity and language, by majority of members. It changes little when one member
     leaves.
   - **Extended model:** adds adult schooling. It is reported beside the core model, with how much it changes the
     probabilities, and is labelled as possibly shaped by who left.

   The §6b winner rule applies to the core model.
2. **Language is kept, combined with identity** (§6b lists both, and its example says "Mayan-speaking household").
   It becomes one 4-level variable, not two, so the cells stay populated.
3. **Tools:** scikit-learn in place of LightGBM and PyTorch (§4 above).

**Approved by Hugo, 2026-12-09 ("Approve all three"),** before any Part 4 outcome was read. None of them changes the question, the window, the models' roles
or the winner rule.

## 7. Disclosure: the locked departments were not clean for Part 4's municipal level (dated 2026-12-15, after Part 4's results)

At step 9 of the plan (Part 2 prediction, `docs/results-prediction.md`, test table), the 4 test departments' 2018
outcomes were opened: the municipal share of households with an emigrant who left in 2008–2018. Part 4's outcome is
built from the same 2018 emigration records, so its municipal level was already seen for those departments when the
Part 4 locked test was designed. The locked test is therefore not a clean holdout for the outcome's municipal level;
the person-level traits (age, sex, household traits) of those departments had not been opened.

This disclosure was due before any Part 4 outcome (hand-off task T-008) and is added after them: Part 4 was finished
on 2026-12-14, before M0 ran. The design is not changed. Whether to amend the Part 4 locked-test claim is Hugo's
decision (hand-off stop S4).
