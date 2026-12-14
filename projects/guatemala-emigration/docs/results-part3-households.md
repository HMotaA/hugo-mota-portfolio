# Results, Part 3: household types, emigrant tables and look-alikes (steps 3.4–3.6, 2026-12-13)

**Source tables:** `reports/tipos_hogares/`, `reports/emigrantes/`, `reports/parecidos/`. **Code:** `src/rebuild.py`
(B-021), `src/lca.py` (B-022), `src/household_types.py` (B-023), `src/household_types_run.py` (B-024),
`src/emigrant_tables.py` (B-025), `src/lookalikes.py` (B-026), `src/lookalikes_run.py` (B-027). Rules:
`docs/design-part3.md` (v2, approved 2026-12-09, before any Part 3 result). **Scope:** the 18 development departments
only. The 4 test departments stay locked for Part 4 (D-30); their rows are kept in `sealed/`.

## 1. Household types (3.4)

**Number of types: 3, stable.** Latent class analysis on 2,835,795 rebuilt 2008 households (175 of 192 answer
patterns seen). The plan's rule picks the smallest k whose BIC gain to k + 1 is under 10% of the 1 → 2 gain
(1,551,420, so under 155,142): k = 3 (gain to 4: 126,481), with a median bootstrap ARI of 0.996 (200 refits) and a
smallest type of 464,597 households (`seleccion_k.csv`).

| Type | Households | Profile (2008, after the rebuild) | Rural | Maya, Mayan-speaking |
|---|---|---|---|---|
| 1 | 1,340,650 | small (70% 1–2 people), no children under 10 | 35% | 24% |
| 2 | 1,030,548 | 3–4 people (68%), 1–2 children | 36% | 22% |
| 3 | 464,597 | 5+ people (99%), 3+ children (75%) | 59% | 50% |

**Share of households with an emigrant who left in 2008–2018** (lower bound; 95% interval from 2,000 municipality
resamples; amendment-1 upper bound beside it):

| Type | Main run | Upper bound | Without unlisted households | Without the rebuild |
|---|---|---|---|---|
| 1 | 2.7% (2.3–3.2) | 3.5% | 2.7% | 3.8% |
| 2 | 3.8% (3.2–4.5) | 4.6% | 3.8% | 3.7% |
| 3 | **7.2% (6.1–8.5)** | 9.8% | 7.3% | 4.1% |

Development share: 3.83%.

**How to read it.** Type 3 households sent an emigrant about twice as often as the others. This is a per-household
share. A household of 7 has more people who could leave than a household of 2, so part of the gap is size alone. The
per-person risk by household size is Part 4's question, not this table's. The types describe groups and must not be
used to screen people.

**Robustness.**
- **Without unlisted households:** the same types (ARI 0.9997) and the same shares.
- **Without the rebuild** (2018 members as recorded): the rule picks k = 4 (k = 3 refit: ARI 0.973 against the main
  types), and type 3's share falls to 4.1%. The rebuild matters. Without it, households that lost members look
  smaller and move into types 1–2, which carries emigration out of type 3. This is the bias the rebuild was designed
  to remove.
- **Check method (agglomerative clustering, Hamming, average linkage, k = 3): weak agreement, ARI 0.27.** On 192
  patterns, average linkage groups by different answers than the size gradient the latent classes find. The types
  are a reading of these data, not the only partition.

**Adult schooling (described, not clustered; deviation 1):** the most-schooled adult in 2018 has secondary or more
in 27% of type-3 households, against 50% (type 1) and 44% (type 2); none or pre-primary in 22% against 13%
(`escolaridad.csv`). Schooling is measured in 2018 and may be shaped by who left.

**Housing and appliances (described, not clustered; D-32):** each household takes the type of its 2008 pattern, as
in the schooling table; the items are measured in 2018. Every development household has a declared answer on all 18
items, so each base is the type's households (`bienes.csv`). Type 3 has the fewest goods and the most remittances:
- earth floor in 42% of type-3 households, against 23% (type 1) and 23% (type 2);
- cooking with firewood 79%, against 45% and 49%;
- a fridge 30%, against 53% and 53%; internet 9%, against 20% and 21%;
- regular remittances 10.8%, against 7.2% and 8.7%.

Goods bought with remittances would raise these shares where emigration is high, so they describe the types; no
model uses them as inputs. The floor comes from the dwelling file, whose hash differs from INE's listing (D-24).

## 2. Emigrant cross-tabulations (3.5)

160,887 listed emigrants of the development departments: 150,278 who left in 2008–2018 and 10,609 with the year not
declared. Every table sums to Part 1's development totals; no cell was under 10.
- Men 18–29 are the largest group: 15,637 in 2008–2012 and 42,091 in 2013–2018 (`emigrantes_sexo_edad.csv`).
- Departures in 2013–2018 outnumber 2008–2012 by 2.75 to 1 overall: from 2.0 (men and women 30–44) to 6.3 (boys
  under 15) and 8.3 (girls under 15). The rise is steepest among minors.
- Rural 91,797 and urban 58,481 in 2008–2018 (`emigrantes_area.csv`).

## 3. Look-alikes and the decision-4 label (3.6)

- **High-emigration types** (interval entirely above 3.83%): **type 3 only.**
- **Decision-4 label:** type 3 qualifies. Its rural share is 59.3% (development 39.5%), and its households live in
  municipalities with a lower 2002 Education index (household-weighted mean −0.18 against 0.87).
  - **Public wording:** "high emigration, rural profile in lower-schooling municipalities".
- **Look-alikes:** 449,116 households without an emigrant in 2008–2018 (upper-bound test) are expected to belong to
  type 3. The 95% interval over 200 matched refits is 447,111 to 453,602.
  - Per municipality: `parecidos_municipio.csv`. All 266 counts are at least 50 (the smallest is 93.5), so no cell
    is hidden.
  - **Independent check:** recomputed from the published pattern table, the total lies between 386,013 and 449,117.
- **Decisions in force:** D-30 (development only) and D-31 (the 50 applies to the look-alike count).

**What a look-alike is not.** It is a household with the profile of a high-emigration group. It is not a forecast
that anyone in it will leave.

## 4. Open items

- Part 3.1 spatial stability refits and the full-covariance check (carried from the Part 3.1 results).
- The test departments' rows are released after Part 4's single opening.
