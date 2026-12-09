# Design note: Part 3, types of municipalities, households and emigrants (v2, approved 2026-12-09)

This note implements plan §6 (approved 2026-12-08). The plan asks for a short design note, approved by Hugo, before
Part 3 starts. The note fixes the inputs, codes, tools, seeds and order. It carries over the Part 4 deviations Hugo
approved on 2026-12-09 wherever Part 3 uses the same 2018 household traits. The rule for choosing the number of
types is the plan's; this note only fixes the values the plan leaves open. Deviations from the plan are listed in
§8 for Hugo's word.

**v2:** revised after a cold review (4 blockers, 5 important issues; all addressed below).

**Clustering does not predict.** Types are found from conditions alone. Each type's emigration share is computed
**afterwards**, with its base and interval. No emigration variable and no trait that departures can change is a
clustering input (see §3 on what the rebuild does and does not add).

## 1. Order

| Step | What | Needs |
|---|---|---|
| 3.1 | Municipality types (Gaussian mixture on the 2002 inputs) | 2002 data only; starts at once |
| 3.2 | 2018 microdata audit, shared with Part 4 (`docs/design-part4.md` step 1) | the three 2018 files |
| 3.3 | Household rebuild, shared with Part 4 (step 2) | 3.2 |
| 3.4 | Household types (latent class analysis) | 3.3 |
| 3.5 | Emigrant cross-tabulations | 3.2 |
| 3.6 | Look-alike counts and the decision-4 label | 3.4 |

Each step follows the usual method: tests and a hidden reference first, then the local model writes the code, then
an exact comparison.

## 2. Municipality types (3.1)

- **Inputs:** 11 standardised 2002 inputs, all from plan §4:
  - the 6 PC1 themes (Services, Housing, Education, Farm work, Labour market, Age and households);
  - urban share, Maya share and Mayan-language share;
  - border distance and capital distance.

  Earlier emigration (1992–2002) is **not** an input. It is a department-level value and is shown per type, as the
  plan says.
- **PCA and scaling:** one fit on the 266 development municipalities, with the §4 sign anchors, as in Part 4. The PCA
  is not refitted on all 331 for Part 3. Standardisation uses the development mean and standard deviation.
- **Model:** scikit-learn `GaussianMixture(covariance_type="diag", reg_covar=1e-6, max_iter=1000, tol=1e-6)`. Each
  type has its own diagonal covariance, which is mclust's "VVI", the plan's "diagonal covariance with varying
  volumes". There are 20 starts per k (`n_init=20`, `init_params="kmeans"`) and the best log-likelihood is kept.
- **Number of types** (the plan's rule, with its open values fixed here):
  - Fits are made for k = 1 to 9, so the gain from 8 to 9 exists.
  - BIC uses scikit-learn's `bic()` (lower is better, n = 266). The gain from k to k+1 is `BIC(k) − BIC(k+1)`.
  - The chosen k is the smallest k from 2 to 8 that meets all three tests:
    - (a) the gain from k to k+1 is less than 10% of the gain from 1 to 2;
    - (b) over 200 bootstrap refits, the median adjusted Rand index is at least 0.8. Each refit resamples
      municipalities with replacement, refits at that k with 5 starts, and assigns all 266 originals by modal type;
      the index is computed against the original modal types;
    - (c) every type has at least 15 municipalities by modal type.

    If no k passes, k = 2 is reported as unstable. Edge case, fixed before any fit: if the gain from 1 to 2 is not
    positive, test (a) passes for every k. Types are numbered by descending mean urban share, which uses no outcome.
- **Assignment:** fitted on the 266 development municipalities. The 65 test municipalities are assigned afterwards
  (step 9 has opened them) and shown apart.
- **Outputs per type:**
  - input means, described in plain words (e.g. "rural, farm-based, far from the border");
  - the number of municipalities;
  - the department-level 1992–2002 rate, averaged over the type's municipalities;
  - the 2018 emigration share (lower bound, household-weighted). It is computed separately for development and test
    municipalities, with a 95% interval from 2,000 resamples of the type's municipalities;
  - a map.
- **Stated limit:** the interval resamples municipalities, not departments. Types cut across departments, so a
  department resample is not well defined here.

## 3. Household types (3.4)

- **Unit:** private households in 2018, with the same filters as Part 4 (no collective dwellings; exactly one head).
  The model is fitted on households of the 18 development departments; test-department households are assigned after.
- **Clustering indicators** (5, categorical, measured at **2008**, the start of the window, after the rebuild):

  | Indicator | Categories |
  |---|---|
  | area | urban, rural |
  | identity and language | 4, by majority of members (Part 4 deviation 2) |
  | household size | 1–2, 3–4, 5–6, 7+ |
  | children under 10 | 0, 1–2, 3+ |
  | adults aged 60+ | 0, 1+ |

  That gives at most 2 × 4 × 4 × 3 × 2 = 192 answer patterns.
- **Described per type, not clustered:**
  - **Adult schooling** (highest `PCP17_A` among members aged 25+ in 2018). If the most-schooled adult left, the
    household looks less schooled in 2018, so schooling carries emigration and cannot be an input. This is a
    deviation (§8).
  - **Housing and appliances,** because remittances buy them (plan §6).
- **What the rebuild adds:** the rebuild puts listed emigrants back in. Size, children and older adults then describe
  the household **before** departures, which is the plan's purpose. The run without the rebuild (below) shows how
  much that matters.
- **Emigrants with year 9999 and unlisted emigrants.** The primary run follows Part 4's bounding run (a):
  - year-9999 emigrants are not added back;
  - unlisted emigrants cannot be added back (no age).

  A sensitivity run drops households with `PEI2` > `PEI2_E`.
- **Model:** latent class analysis, written as a small EM on the counts of each answer pattern (no LCA package is
  installed). Fixed values:
  - starting values are drawn from Dirichlet(1) for class sizes and for each class's answer probabilities on each
    indicator;
  - there are 20 starts per k, and the best final log-likelihood is kept;
  - the stop rule is a relative change in log-likelihood below 1e-8, or 2,000 iterations;
  - probabilities are floored at 1e-10;
  - the log-likelihood must not fall at any step (checked in the tests);
  - the code must recover synthetic classes with known parameters.
- **Number of types:** the plan's rule, with the same open values fixed as in §2.
  - Fits run for k = 1 to 9. BIC = −2 log-likelihood + p ln n, where p is the number of free parameters and **n is the
    number of households**, not patterns.
  - The 200 bootstrap refits resample the pattern counts as one multinomial draw of the same total, with 5 starts per
    refit. Each household gets the modal class of its pattern.
  - The adjusted Rand index is computed over households, weighting each pattern by its count.
  - A type needs at least 1,000 households by modal class.
- **Run without the rebuild:** a refit at the main run's k, plus the rule's own k reported beside it.
- **Check method (deviation, §8):** HDBSCAN does not work on these data. One-hot rows take at most 192 distinct
  values, so a sample is mostly exact duplicates and density estimates break down. The check is instead
  agglomerative clustering (`sklearn.cluster.AgglomerativeClustering`, installed) on the distinct patterns:
  Hamming distance, average linkage, the same k. Agreement is reported as the household-weighted adjusted Rand index.
- **Afterwards, per type**, by modal class:
  - the share of households with an emigrant who left in 2008–2018 (lower bound, the primary target), with a 95%
    interval from 2,000 resamples of municipalities;
  - the amendment-1 upper bound beside it;
  - the same shares from the run without the rebuild.

## 4. Emigrant cross-tabulations (3.5)

Counts of listed emigrants who left in 2008–2018:
- by sex × age at departure (under 15, 15–17, 18–29, 30–44, 45+) × period (2008–2012, 2013–2018);
- by department and by area.

These are cross-tabulations, **not a clustering** (plan §6). Year-9999 emigrants are shown in a separate column
labelled "year not declared (window unknown)".

## 5. Look-alikes and the decision-4 label (3.6)

- **Development national share:** the lower-bound share of development households with an emigrant who left in
  2008–2018.
- **High-emigration types:** household types whose lower-bound interval lies entirely above the development national
  share. The set is fixed from the main fit. Fixed now, before any type exists.
- **"Without an emigrant":** a household that fails the **upper-bound** test too (`PEI1` is not "yes"). Households
  with unlisted or year-9999 emigrants are therefore never counted as look-alikes.
- **Look-alike count:** per municipality, and per municipality × type (plan: "per municipality and group"). It is the
  expected number of households without an emigrant that belong to a high-emigration type, as the sum of their
  pattern's posterior probabilities.
  - **Interval:** from the 200 bootstrap refits. Each refit's classes are matched to the original classes by the
    Hungarian method on household-weighted agreement, so "high-emigration type" keeps its meaning inside a refit.
- **Decision 4 ("pushed to leave"), the internal name.** A high-emigration type qualifies if, on point estimates,
  **both** of these hold:
  - its rural share is above the development national rural share;
  - its households live in municipalities whose 2002 Education index is, on average (household-weighted), below the
    development national average.

  The schooling test uses the **2002 municipal** index, measured before 2008–2018, not the 2018 household's
  schooling. Otherwise the label would be circular.
- **Public wording:** "high emigration, rural profile in lower-schooling municipalities". The page never says
  "pushed" or "hardship", because the label describes a group's conditions, not why anyone left. If no type
  qualifies, the page says so.

## 6. Publication rules (plan §6 and §6b)

- A household type is shown only with at least 1,000 households nationally.
- A municipality's look-alike count for a type is shown only if its expected count of that type is at least 50.
- Complementary suppression stops a hidden cell being recovered by subtracting published tables (plan §6b, which
  covers the Part 3 look-alike tables).
- Emigrant cross-tab cells need at least 10 emigrants. **This threshold is set in this note,** matching Part 4's
  minimum of 10 events.
- Posterior probabilities exist per answer pattern (at most 192 rows). Household-level assignments stay in memory and
  are never written. Only aggregates are written to disk; scripts print aggregates only.
- The page says the types describe groups and must not be used to screen people.

## 7. Seeds

The base is `SeedSequence(20261210)`, used only in Part 3:

| Stream | Use |
|---|---|
| 0 | GMM starts |
| 1 | GMM bootstrap refits, spawned once per refit |
| 2 | GMM share intervals |
| 3 | LCA starts, spawned once per k |
| 4 | LCA bootstrap refits, spawned once per refit |
| 5 | LCA share intervals, spawned once per type |

## 8. Deviations from plan §6 (approved by Hugo 2026-12-09, "Approve Part 3", before any Part 3 result)

1. **Schooling is described, not clustered.** The plan lists the head's schooling among the clustering traits.
   Departures can lower a household's 2018 schooling, so as an input it would carry emigration into the types and
   make the decision-4 label circular. Schooling is shown per type instead.
2. **The check method is agglomerative clustering, not HDBSCAN.** On 192 distinct patterns, HDBSCAN's density
   estimates break down, and `kmodes` (k-prototypes) is not installed.
3. **The decision-4 schooling test uses the 2002 municipal Education index,** for the same reason as 1.

None of these changes the question, the fit on development units, the number-of-types rule or the guardrails.

## 9. Risks this note adds to plan §8

| Risk | Handling |
|---|---|
| 2018 traits describe households after departures | rebuild to 2008; schooling described only; run without the rebuild; run without households with unlisted emigrants |
| Own LCA code instead of a published package | tests on synthetic classes with known parameters; log-likelihood checked never to fall |
| GMM on 266 rows with 11 inputs can over-split | the plan's stability rule (ARI ≥ 0.8) and at least 15 municipalities per type |
| Class labels switch between bootstrap refits | Hungarian matching to the original fit |
| The decision-4 label sounds causal | defined only by profile; public wording avoids "pushed" and "hardship" |
