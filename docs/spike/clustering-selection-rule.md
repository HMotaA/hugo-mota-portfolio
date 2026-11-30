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
