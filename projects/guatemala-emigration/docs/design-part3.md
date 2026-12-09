# Design note: Part 3, types of municipalities, households and emigrants (draft, 2026-12-09)

This note implements plan §6 (approved 2026-12-08). The plan asks for a short design note, approved by Hugo, before
Part 3 starts. The note fixes the inputs, codes, tools, seeds and order, and it carries over the Part 4 deviations
Hugo approved on 2026-12-09 wherever Part 3 uses the same 2018 household traits. The rules for choosing the number of
types are the plan's, unchanged (§6, "Number of types").

**Clustering does not predict.** Types are found from conditions alone. Each type's emigration share is computed
**afterwards**, with its base and interval. No emigration variable is an input to any clustering.

## 1. Order

| Step | What | Needs |
|---|---|---|
| 3.1 | Municipality types (Gaussian mixture on the 2002 inputs) | 2002 data only, so it can start at once |
| 3.2 | 2018 microdata audit, shared with Part 4 (`docs/design-part4.md` step 1) | the three 2018 files |
| 3.3 | Household rebuild, shared with Part 4 (step 2) | 3.2 |
| 3.4 | Household types (latent class analysis) | 3.3 |
| 3.5 | Emigrant cross-tabulations (sex × age at departure × year) | 3.2 |
| 3.6 | Look-alike counts per municipality, and the "pushed to leave" label | 3.4 |

Each step follows the usual method: tests and a hidden reference first, then the local model writes the code, then
an exact comparison.

## 2. Municipality types (3.1)

- **Inputs:** 11 standardised 2002 inputs, all from plan §4:
  - the 6 PC1 themes (Services, Housing, Education, Farm work, Labour market, Age and households);
  - urban share, Maya share and Mayan-language share;
  - border distance and capital distance.

  Earlier emigration (1992–2002) is **not** an input. Each type shows it beside its 2018 share, as the plan says.
- **PCA and scaling:** one fit on the 266 development municipalities, with the §4 sign anchors (the same as Part 4).
- **Model:** scikit-learn `GaussianMixture(covariance_type="diag")`. Each type has its own diagonal covariance, which
  is mclust's "VVI" (varying volumes and shapes, no correlations), the plan's "diagonal covariance with varying
  volumes".
- **Number of types:** the plan's rule. k from 2 to 8, 20 random starts per k. The smallest k where:
  - the BIC gain from k to k+1 is less than 10% of the gain from 1 to 2;
  - the median adjusted Rand index over 200 bootstrap refits is at least 0.8. Each refit resamples municipalities
    with replacement and assigns all 266 originals;
  - every type has at least 15 municipalities.

  If no k passes, k = 2 is reported as unstable.
- **Fitting and assignment:** fitted on the 266 development municipalities. The 65 test municipalities are assigned
  afterwards (step 9 has opened them) and shown apart.
- **Outputs per type:**
  - input means, described in plain words (e.g. "rural, farm-based, far from the border");
  - the number of municipalities;
  - the 1992–2002 earlier emigration rate;
  - the 2018 emigration share, household-weighted, with a 95% interval from 2,000 resamples of the type's
    municipalities;
  - a map.
- **Seeds:** base `SeedSequence(20261210)`, a new base used only in Part 3:
  - stream 0: GMM starts;
  - stream 1: bootstrap refits;
  - stream 2: share intervals.

## 3. Household types (3.4)

- **Unit:** private households in 2018, excluding collective dwellings and households with no head or two heads (the
  same filters as Part 4). Fitted on households of the 18 development departments; test departments assigned after.
- **Indicators**, all categorical and measured at **2008**, the start of the window, after the rebuild (members
  present in 2018 moved back to 2008, plus listed emigrants who left in 2008 or later):

  | Indicator | Categories |
  |---|---|
  | area | urban, rural |
  | identity and language | 4, by majority of members; the Part 4 deviation |
  | adult schooling | 4: highest among members aged 25+; the Part 4 deviation, labelled as possibly shaped by who left |
  | household size | 1–2, 3–4, 5–6, 7+ |
  | children under 10 | 0, 1–2, 3+ |
  | adults aged 60+ | 0, 1+ |

  Housing and appliances are **described per type, not clustered**, because remittances buy them (plan §6).
- **Model:** latent class analysis. No LCA package is installed (`poLCA` and `stepmix` are both absent), so it is
  written as a small EM on the counts of each answer pattern. 6 indicators give at most 2 × 4 × 4 × 4 × 3 × 2 =
  768 patterns, so the 3.3 million households reduce to under 768 weighted rows.
  - 20 random starts per k.
  - The code is tested on synthetic classes with known parameters, which it must recover.
- **Number of types:** the plan's rule. The bootstrap resamples the pattern counts as one multinomial draw of the
  same total. A type needs at least 1,000 households.
- **Check method:** HDBSCAN (`sklearn.cluster.HDBSCAN`, installed) on the one-hot indicators, run on a random sample
  of 100,000 development households (seed stream 3). Agreement with the LCA types is reported as an adjusted Rand
  index. `kmodes` (k-prototypes) is not installed.
- **Afterwards, per type:**
  - the share of households with an emigrant who left in 2008–2018 (lower bound), with a 95% interval from 2,000
    resamples of municipalities (seed stream 2);
  - the same share without the rebuild (the plan's sensitivity run).

## 4. Emigrant cross-tabulations (3.5)

Counts of listed emigrants who left in 2008–2018:
- by sex × age at departure (under 15, 15–17, 18–29, 30–44, 45+) × period (2008–2012, 2013–2018);
- by department and by area.

These are cross-tabulations, **not a clustering** (plan §6). Year-9999 emigrants are shown as their own column.

## 5. Look-alikes and "pushed to leave" (3.6)

- **High-emigration types:** household types whose emigrant-share interval lies entirely above the development
  national share. This is fixed now, before any type exists.
- **Look-alike count:** per municipality, the expected number of households **without** an emigrant that belong to a
  high-emigration type, as the sum of their posterior probabilities, with an interval from the 200 bootstrap refits.
  It is a count for a place, never a list of households.
- **"Pushed to leave" (decision 4), operational definition fixed now:** a high-emigration type whose profile is
  **both** rural and lower-schooled. Its share of rural households must be above the development national share, and
  its share with secondary-or-more adult schooling must be below it. High-emigration types that fail either test are
  labelled "high emigration, not hardship-profiled". The label describes a group's conditions; it does not claim why
  anyone left.

## 6. Publication rules (plan §6, unchanged)

- A household type is shown only with at least 1,000 households nationally.
- A municipality's look-alike count is shown only if the municipality has at least 50 households of that type.
- Emigrant cross-tab cells need at least 10 emigrants.
- Only aggregates are written to disk. Scripts print aggregates only.

## 7. Risks this note adds to plan §8

| Risk | Handling |
|---|---|
| 2018 traits describe households after departures | rebuild to 2008; adult schooling labelled as possibly shaped by who left; sensitivity run without the rebuild |
| Own LCA code instead of a published package | tests on synthetic classes with known parameters; log-likelihood checked to rise in every EM step |
| GMM on 266 rows with 11 inputs can over-split | the plan's stability rule (ARI ≥ 0.8) and a minimum of 15 municipalities per type |
| "Pushed to leave" sounds causal | defined only by profile; the wording says what a group looks like, not why people left |
