# Results, Part 3: household types, emigrant tables and look-alikes (steps 3.4–3.6, 2026-12-13)

**Source tables:** `reports/tipos_hogares/`, `reports/emigrantes/`, `reports/parecidos/`. **Code:** `src/rebuild.py`
(B-021), `src/lca.py` (B-022), `src/household_types.py` (B-023), `src/household_types_run.py` (B-024),
`src/emigrant_tables.py` (B-025), `src/lookalikes.py` (B-026), `src/lookalikes_run.py` (B-027). Rules:
`docs/design-part3.md` (v2, approved 2026-12-09, before any Part 3 result). **Scope:** the 18 development departments
only. The household data of the 4 test departments were locked when this was written (D-30); Part 4 opened them once, on 2026-12-14.

**Checked on 2026-12-26** (`docs/checks/fit-audit/`): the published fits with 4 to 9 types stopped before their best answer, by 2 to 448 log-likelihood units. The three types used here were 0.7 units short, no household pattern
changes type, and the rule still picks three.

## Answer

- **Three stable household types.** The one with the largest households (99% have 5 or more people) listed an emigrant who left in 2008–2018 in 7.2% of
  them, against 3.83% in all 18 departments.
- **That gap depends on how emigrants are counted.** The 7.2% counts them back into their household. Without that, the type's share is
  3.95%. Neither count is shown to be a bound.
- **Part of the gap is size alone:** a bigger household has more people who could leave.

## 1. Household types (3.4)

**Number of types: 3, stable.** Latent class analysis on 2,835,795 rebuilt 2008 households (192 possible answer patterns, not all seen). The plan's rule picks the smallest k whose BIC gain to k + 1 is under 10% of the 1 → 2 gain
(1,551,420, so under 155,142; k = 1 has a closed form, so its BIC, 24,235,400, is not in the table): k = 3 (gain to 4: 126,481), with a median bootstrap ARI of 0.996 (200 refits;
1.000 with each refit at the best of 26 long runs, as 165 of the 200 had stopped 1 to 2.5 units short: corrected 2026-12-26, `docs/checks/fit-audit/`) and a
smallest type of 464,597 households (`seleccion_k.csv`).

| Type | Households | Profile (2008, after the rebuild) | Rural | Maya, Mayan-speaking |
|---|---|---|---|---|
| 1 | 1,340,650 | small (70% 1–2 people), no children under 10 | 35% | 24% |
| 2 | 1,030,548 | 3–4 people (68%), 1–2 children | 36% | 22% |
| 3 | 464,597 | 5+ people (99%), 3+ children (75%) | 59% | 50% |

**Share of households with an emigrant who left in 2008–2018** (dated departures only, so probably too low, though type 3's share may be too high; 95% intervals by 2,000 municipality
resamples; amendment-1 upper bound beside it):

| Type | Main run | Upper bound | Without unlisted households | Without the rebuild |
|---|---|---|---|---|
| 1 | 2.7% (2.3–3.2) | 3.4% | 2.7% | 3.8% |
| 2 | 3.8% (3.2–4.5) | 4.6% | 3.8% | 3.7% |
| 3 | **7.2% (6.1–8.5)** | 9.8% | 7.3% | 4.1% |

Development share: 3.83%.

**How sure (ds-audit; descriptive, computed after).** The intervals resample municipalities. Emigration clusters by
department, so they are too narrow. Resampling the 18 development departments instead (4,000 draws), type 3's share
spans 4.1% to 10.7%, and its ratio to the development share spans 1.51 to 2.22 (point 1.89). Within each of the 18
departments, type 3's share is above the department's own share when emigrants are put back
(`docs/checks/part3_households/department_bootstrap.txt`); when they are not, in 4 of the 18
(`docs/checks/part3-lean/`). Refitting k = 3 with each development department left out in turn gives the same types
(ARI 0.980–1.000) and a type-3 share between 5.9% and 8.3%, above the 3.83% development share every time. The types
separate mainly on size and children; area and identity differ less between them. k = 3 is the rule's choice, not a
BIC minimum: BIC keeps falling up to k = 9, and k = 4 also passes every test (`seleccion_k.csv`).

**How to read it.** Type 3 households had an emigrant a little over twice as often as the others. This is a per-household
share. A household of 7 has more people who could leave than a household of 2, so part of the gap is size alone. The
per-person risk by household size is Part 4's question, not this table's. The types describe groups and must not be
used to screen people.

**Robustness.**
- **Without unlisted households:** the same types (ARI 0.9997) and the same shares.
- **Without the rebuild** (2018 members as recorded): the rule picks k = 4 (k = 3 refit: ARI 0.973 against the main
  types), and type 3's share falls to 4.1%, while type 3 grows to 701,648 households. 2018 membership counts the
  children born after 2008 and drops the emigrants, so many households without an emigrant become large ones.
- **Without adding emigrants back** (descriptive, computed after; found by the cold audit): keep the rebuild's
  2008 members (people born by 2008 and still present in 2018) but do not put the emigrants back. Type 3's share is
  then 3.95%, barely above the 3.83% development share, and type 2 has the highest share (4.71%). It is
  also highest inside each of the 18 departments, though the size of its lead over the next type is uncertain (1.19
  times; 0.86 to 1.65 with departments as the unit; `docs/checks/part3-lean/`). With the rebuild,
  33,668 households with an emigrant are in type 3; without the add-back, 17,719 are
  (`docs/checks/part3_households/without_add_back.txt`).
  - **Why it matters:** the rebuild can put back emigrants, but not members who moved within Guatemala or died, and
    it assumes each listed emigrant lived in the household in 2008. If those assumptions fail, emigrant households
    look larger than they were, which pushes them into type 3. Leaving the emigrants out errs the other way.
  - **Reading:** the pre-registered rebuild gives 7.2%; the version without the add-back gives 3.95%. Neither is
    shown to be a bound. **That type 3 is the high-emigration type depends on the rebuild.**
- **Check method (agglomerative clustering, Hamming, average linkage, k = 3): weak agreement, ARI 0.27.** On 192
  patterns, average linkage groups by different answers than the size gradient the latent classes find. The types
  are a reading of these data, not the only partition.

**Adult schooling (described, not clustered; deviation 1):** the most-schooled adult in 2018 has secondary or more
in 27% of type-3 households, against 50% (type 1) and 44% (type 2); none or pre-primary in 22% against 13%
(`escolaridad.csv`; the base includes households with no member aged 25+, 6.0% of type 1 and 0.3% of type 3).
Schooling is measured in 2018 and may be shaped by who left.

**Housing and appliances (described, not clustered; D-32):** each household takes the type of its 2008 pattern, as
in the schooling table; the items are measured in 2018. Every development household has a declared answer on all 18
items, so each base is the type's households (`bienes.csv`). Type 3 has less of 11 of the 13 goods asked about
(not the stove or the temazcal). Its regular remittances are the highest only when emigrants are put back, and with
departments as the unit that lead cannot be told from none (2.1 points, −1.2 to 5.3; without the add-back −0.9).
Its gap in internet is there in each of the 18 departments, but its size is uncertain (−11.3 points). All computed
after (`docs/checks/part3-lean/`):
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
- Departures in 2013–2018 outnumber 2008–2012 by 2.75 to 1 overall: from 2.0 (men 30–44) and 2.1 (women 30–44)
  to 6.3 (boys under 15) and 8.3 (girls under 15). The rise is steepest among minors. The periods are 6 and 5 years,
  so per year the overall ratio is 2.29 (2018 counted as a full year). Earlier departures may be forgotten more often, and
  people who left early have had more time to return, so part of the rise may be recall.
- Rural 91,797 and urban 58,481 in 2008–2018 (`emigrantes_area.csv`).

## 3. Look-alikes and the decision-4 label (3.6)

- **High-emigration types** (interval entirely above 3.83%): **type 3 only**, under the rebuild (§1: without the
  add-back, type 3 is at 3.95%).
- **Decision-4 label:** type 3 qualifies. Its rural share is 59.3% (development 39.5%), and its households live in
  municipalities with a lower 2002 Education index (household-weighted mean −0.18 against 0.87).
  - **Public wording** (fixed in the design): "high emigration, rural profile in lower-schooling municipalities".
    Type 3 is defined mainly by size and children (5+ people, 3+ children under 10); its rural and schooling
    differences are the two decision-4 tests, not what sets it apart. Any page shows the size and children first.
- **Look-alikes:** 449,116 (447,111–453,602) households without an emigrant in 2008–2018 (upper-bound test) are expected to belong to
  type 3: in practice, large families with young children in 2008 that had no emigrant. Of the 464,597 households
  assigned to type 3, 90% (419,025, below) had none by that same upper-bound test, and 93% by the main definition. (Corrected 2026-12-24: this said 97%, which divided the expected
  count by the assigned one, two different bases.) That 95% interval, by 200 matched refits, covers refit noise
  only, not department clustering, the rebuild, or the choice of the high type.
  With departments as the unit it would be far wider: about 241,000 to 658,000 (computed after,
  `docs/checks/part3-lean/`).
  With departments as the unit, the 90% without an emigrant could be 85% to 95%; without the add-back it is 93%
  (computed after, `docs/checks/part3-lean/`).
  - Per municipality: `parecidos_municipio.csv`. All 266 counts are at least 50 (the smallest is 93.5), so no cell
    is hidden.
  - **Two counts by each pattern's modal type; the second needs household counts per pattern, which are not published:** households in type-3 patterns, 419,025; the same weighted by that probability, 386,013. The main
    figure is larger because it also adds type 3's probability in patterns whose modal type is another one.
- **A gap between the design and the code** (found 2026-12-26): the design's note would leave out every household that answered
  "yes" to the emigrant question. The code uses the upper-bound test only, so up to 24,871 of the households counted as without an
  emigrant answered yes, for departures before 2008. The 449,116 would fall by at most 5.5%.
- **Decisions in force:** D-30 (development only) and D-31 (the 50 applies to the look-alike count).

**What a look-alike is not.** It is a household with the profile of a high-emigration group. It is not a forecast
that anyone in it will leave.

## 4. Open items

**Not done** (found by the rules audit of 2026-12-26): the design promised to assign the test departments' households to the three
types after Part 4 opened them.

Nothing else is open. The spatial stability refits are in `docs/results-part2.md`, the full-covariance check is in
`docs/results-part3-municipios.md`, and the test departments were opened once for Part 4 (2026-12-14).
