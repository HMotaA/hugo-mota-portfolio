# Clustering method selection rule (fixed before any comparison result was seen)

Committed 2026-11-29 while the method comparison was still running. The commit timestamp is the proof.
Changing this rule after results exist needs a new dated section that says why; the original text stays.

## Candidates
Run on the 2008–09 development block only (2010 is never used). Every method gets the same features
(who the customer is: job, marital, education, default, housing, loan, poutcome, age, previous,
never_contacted) and the same scorecard.

| Method | Why it is a candidate |
|---|---|
| K-means on one-hot features | Baseline from B-002 |
| Gaussian mixture (diagonal) | Soft, blended membership |
| Latent class analysis (StepMix) | The standard statistical model for categorical customer data |
| K-prototypes | Built for mixed numeric and categorical data |
| Gower distance + hierarchical clustering | Mixed-data distance; no one-hot distortion |
| UMAP + HDBSCAN | Modern pipeline: learned embedding, density clusters, finds the count itself |

## Scorecard (each method and number of types)
- **Stability:** mean adjusted Rand index between the full-data fit and 5 fits on 80% resamples.
- **Usefulness:** 5-fold cross-validated gain in log-loss from predicting "yes" with the type's
  yes-rate, relative to the base rate. 0 = the types say nothing about acceptance.
- Also reported: types holding at least 1% of customers, silhouette, yes-rate range, run time.

## Rule
1. **Gate:** mean stability ≥ 0.75 **and** worst resample ≥ 0.60. Anything below is not a persona type
   we can defend.
2. Among those that pass, take the **highest usefulness**.
3. If another passing solution has usefulness within 10% of the best **and more types**, take the one
   with more types (finer personas, at almost no cost).
4. Remaining ties: the simpler method, in table order.
5. We claim "many persona types from real data" only if the chosen solution has **6 or more** types.
   Otherwise the case study says so, and the finer types come from the soft-behavior layer
   (labeled synthetic).

## Amendment 1 — 2026-11-29, after the first scorecard, rule unchanged

**What happened.** On the first scorecard (5 resamples), latent class analysis with 10 types won under
the rule. A confirmation run with 20 resamples gave a mean stability of 0.895 but a worst resample of
0.559, below the 0.60 gate. That run used only 2 random starts per fit. Latent class models are known to
stop in poor local solutions when started few times. With 10 starts, k = 9, 10 and 11 scored 0.975 / 0.957
/ 0.876 mean and 0.961 / 0.920 / 0.806 worst. The original numbers stay in `reports/explore/`.

**Change (method setting only, the selection rule is unchanged).** Latent class analysis is re-scored
with **10 random starts and 20 resamples** at every size on the original grid (4, 6, 8, 10, 12), plus 9
and 11, which were already run. Steps 1–5 of the rule are then applied to that full set. This amendment
was committed before the re-scored results for 4, 6, 8 and 12 existed.

## Result — 2026-11-29

Passing the gate (mean ≥ 0.75, worst ≥ 0.60): k-means k=4; Gower k=4 and k=6 (3–4 real types);
latent class analysis with 10 starts at k = 8, 9, 10, 11, 12. Failing: every Gaussian mixture,
k-prototypes and UMAP + HDBSCAN solution, and LCA at k = 4 and 6.

| Passing solution | Types | Stability mean / worst | Usefulness |
|---|---|---|---|
| K-means k=4 | 4 | 0.996 / 0.993 | 0.016 |
| Gower k=6 | 4 | 0.994 / 0.993 | 0.042 |
| LCA k=8 | 8 | 0.966 / 0.935 | 0.054 |
| LCA k=9 | 9 | 0.975 / 0.961 | 0.055 |
| LCA k=10 | 10 | 0.957 / 0.920 | **0.0565** |
| LCA k=11 | 11 | 0.876 / 0.806 | 0.0562 |
| LCA k=12 | 12 | 0.803 / 0.676 | 0.0564 |

- Step 2: best usefulness is LCA k=10.
- Step 3: LCA k=11 and k=12 are within 10% and have more types, so the rule selects
  **latent class analysis with 12 types**.
- Step 5: 12 ≥ 6, so the case study may say "many persona types from real data".
- Stated openly: k=12 is less stable than k=10 (worst resample 0.676 vs. 0.920) and sits at the edge
  of the pre-registered grid. The rule was followed as written.

## Amendment 2 — 2026-11-30, after results, decided by the user

**What happened.** The data audit removed 12 exact duplicate rows (0.04% of the training block). Refit
on the cleaned data, the 12-type solution agreed with itself at only **ARI 0.77**: the student type
disappeared (68% students in one type before, 27% at most after). The 10-type solution agreed at
**ARI 0.96**. Full analysis: `docs/spike/decision-persona-types.md`.

**Change.** A second robustness requirement is added to step 1, the gate: the chosen solution must
agree with itself at **ARI ≥ 0.9** when refit on the cleaned data. The 12-type choice fails it. The
rule's next candidate, **latent class analysis with 10 types**, passes it. It was already the most
useful solution in step 2 (0.0565), with 10 starts it has stability 0.957 mean and 0.920 worst, and
10 ≥ 6 satisfies step 5. **The final persona types are LCA with 10 types.**

**Disclosed.** This change was made **after** seeing results, by the user's decision on 2026-11-30.
It adds a check; it does not move a threshold that a favored option had failed. Both the 12-type and
the 10-type outputs are kept in the repository history.
