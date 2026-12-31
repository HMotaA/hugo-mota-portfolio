# Part 4's side runs, fitted again (2026-12-26)

**Answer.** The rows about people hold in all four runs. Three things change:
1. **Without the add-back, the municipal verdicts change.** With the model's own intervals, the urban share survives Holm (0.005, was 0.15), housing does not (0.84, was 0.01), and services lands on the line (0.051, was 0.03).
   Every "survives Holm" on this page uses those intervals, which assume the same association in every department; that is doubtful (`docs/checks/part4-coverage/`, added 2026-12-27).
2. **The published reading of the bounding run was wrong.** With the unknown years filled in, the rates rise in every published group, 1% to 17%. No rate falls: not for "other" identity, not in departments 6, 20, 21 and 22.
3. **The extended model** moves by a few tenths of a point. The run without unlisted households does not change.

Descriptive, computed after Part 4's results. Rule: `RULE.md`, committed before any side run. 18 development departments only.

## Is the program right?

- **Main run first:** department SD 0.591, municipality SD 0.818, urban coefficient −0.339. This is the corrected main fit.
- **Cells:** the rebuilt main cells equal the original ones row by row. The run without the add-back has the published 78,047,224 person-years and 126,202 departures.
- **The fault reproduced:** with the department SD held at 0.02, the same program and cells give the published rates of the main run and of the two single-fit runs within 0.1%, and all 41 published coefficients of the
  run without the add-back within 0.0004. So for these runs the difference below is the fault, not the data.
- **Every run prefers a department SD of 0.55 to 0.60.** The score is 24 to 27 points better than at 0.02 (for the bounding run, checked on the first imputation). Two starts agreed in each run that had two.

**Why the bounding run misled.** It is the exception: its published rates do not fit a lost variance (0.85 to 1.30 times by department), and they do fit a department SD of 0.55 (within 0.3%). So the published bounding run
was fitted well, and the main run it was divided by was not. The falls by department and for "other" identity came from comparing a good fit with a faulty one. This is inferred from the rates: the published fits' own SDs were not kept in the project's tables.

## 1. Without the emigrants added back

| Municipal input, per SD | Published | Holm | Corrected | Holm | Corrected main run, Holm |
|---|---|---|---|---|---|
| Services | 1.50 (1.14–1.98) | 0.03 | 1.44 (1.11–1.88) | **0.051** | 0.13 |
| Housing | 1.40 (1.14–1.72) | 0.01 | 1.18 (0.95–1.48) | **0.84** | 1.00 |
| Education | 1.48 (1.20–1.82) | 0.002 | 1.34 (1.10–1.62) | 0.030 | 0.025 |
| Farm work | 1.38 (1.17–1.64) | 0.002 | 1.31 (1.11–1.55) | 0.014 | 0.006 |
| Urban share | 0.78 (0.63–0.96) | 0.15 | 0.71 (0.59–0.86) | **0.005** | 0.007 |
| Earlier emigration | 1.76 (1.51–2.04) | <0.0001 | 1.70 (1.22–2.38) | 0.018 | 0.023 |

- **The other six do not survive, before or after.** The interval of the age index now excludes 1 (1.24, 1.01 to 1.53; it was 0.98 to 1.55), but Holm is 0.31.
- **The 29 terms about people and years hold** to every printed digit: size 0.64, 0.43 and 0.151; children 1.44 and 1.65; ages 25–29 5.77. Under the rule of `docs/rule-part4-addback.md`, size still does not hold.
- **Two verdicts are fragile** (`fragilidad.csv`, added after reading this fit). As the department SD goes from 0.40 to 0.95, Holm for services goes from 0.042 to 0.065, and for earlier emigration from 0.0003 to 0.38.
  Education, farm work and the urban share pass at every value tried.
- These are the model's own intervals. With departments left out, no input survives, as in the main run (added 2026-12-26, `docs/checks/part4-jackknife/`).

## 2. Bounding run (unknown years filled in, 20 imputations)

Rates against the main run:

| Groups | Published | Corrected |
|---|---|---|
| Crossings 1, 2, 5, 6 and 7 | 1% to 12% higher | 2% to 17% higher |
| Crossing 3, "other" identity | 6% to 13% **lower** | 5% to 13% **higher** |
| Crossing 4, "other" identity | 3% to 17% **lower** | 4% to 14% **higher** |
| Crossings 3 and 4, the other identities | up to 13% higher | 2% to 15% higher |
| By department | 0.80 to 1.29 times | 1.01 to 1.14 times |
| Departments 6, 20, 21 and 22 | 9% to 20% **lower** | 5% to 10% **higher** |
| Largest difference between imputations (crossing 1) | 2.2% | 2.3% |

- **The 20 draws are new.** The published draws used an order that included the closed departments, which were not read here. Averaged over the 20, the observed rates of the two sets differ by up to 2% in the smallest groups, and by 0.3% or less by department.
- **Coefficients** (pooled with Rubin's rules; none was published): the same four inputs survive Holm as in the corrected main run: education 0.037, farm work 0.004, the urban share 0.009, earlier emigration 0.018.

## 3. Without unlisted households

**Nothing changes:** from 2.4% lower to 0.5% higher, as published. The same four inputs survive Holm (education 0.025, farm work 0.006, urban share 0.007, earlier emigration 0.023); no coefficient of this run was published.

## 4. Extended model (adult schooling)

- **Crossings 1 and 2:** from 4.2% lower to 2.9% higher (published: 3.9% lower to 3.0% higher).
- **Men 20–29, crossing 9:** model 0.65% a year where adults had no schooling or only pre-primary (published 0.63%), and 0.25% where an adult had secondary school or more (the same). Observed rates do not depend on the fit.
- The same four inputs survive Holm (education 0.001, farm work 0.004, urban share 0.004, earlier emigration 0.020); no coefficient of this run was published.

## Sentences to replace in `docs/results-part4.md`

**Section 4, without the add-back.** From "Municipal inputs: services (p = 0.03)…" to "…in neither.":
> Municipal inputs (corrected 2026-12-26, `docs/checks/part4-robustness/`): earlier emigration (Holm p = 0.02), education (p = 0.03), farm work (p = 0.01) and the urban share (p = 0.005) survive with and without the add-back. Housing
> survives in neither (p = 0.84 without it). Services does not survive with it (p = 0.13) and sits on the line without it (p = 0.051), so it is not read. The published fit had lost its department effect and gave services 0.03, housing 0.01 and the urban share 0.15.

**Section 4, "Two readings move with the way size is counted".** This is an omission, not the fault. The years move too: 2016 against 2008 is 2.05 without the add-back and 1.19 with it.
> Three readings move with the way size is counted (descriptive, computed after). Years: the odds ratio of 2016 against 2008 is 2.05 without the add-back, against 1.19 with it.

**Section 5, table, run (b):**
> 2% to 17% higher in crossings 1, 2, 5, 6 and 7; 2% to 15% higher in crossings 3 and 4, "other" identity households included; 1.01 to 1.14 times by department; the 20 imputations differ by up to 2.3% (crossing 1)

**Section 5, table, extended model:**
> from 4.2% lower to 2.9% higher (crossings 1 and 2)

**Section 5, "What changes and what does not".** The first sentence stays. From "Run (b) adds departures…":
> Run (b) adds departures the main run leaves out, and every published rate rises, by 1% to 17%. An earlier version said that rates for "other" identity households and four departments fell. That came from dividing by a main
> run that had lost its department effect (corrected 2026-12-26, `docs/checks/part4-robustness/`). Run (b) is still not a proven upper bound.

**Section 5, adult schooling:** "(model 0.63% and 0.25%)" becomes "(model 0.65% and 0.25%)".

**These stay as they are:** the size, children, age and crude-rate sentences; "Under the rule fixed before the run, size does not hold"; the row on unlisted households; "The pattern by sex, age, area and year is the same in all
three"; the observed rates by schooling; the note on the group with no adult aged 25 or over.

## Method

- **Model:** binomial logit with normal random intercepts by department and municipality, fitted by Newton steps on every cell. The two SDs maximise the Laplace restricted likelihood, by Nelder-Mead (`docs/checks/part4-replication/fitter.py`, unchanged).
- **Tests and pooling:** Holm over the 12 inputs, normal p-values; Rubin's rules over the 20 imputations.
- **Rates:** random effects at 0, then the corrected recalibration map (−0.797, 0.840), against the main run fitted by the same program.
- **Files:** `cells.py`, `fits.py`, `report.py`, `fragility.py`; `coeficientes.csv`, `razones.csv` (side run over main run), `tasas.csv`, `fragilidad.csv`, `resumen.json`. The tables in `reports/robustez/` were not replaced.

**Not done:** intervals by refits for the side runs (those that leave out departments were added on 2026-12-26, in `docs/checks/part4-jackknife/`); new versions of `reports/robustez/`; anything on the 4 set-aside departments.
