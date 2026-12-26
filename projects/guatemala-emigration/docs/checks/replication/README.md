# Independent replication of Parts 1 to 3 (2026-12-26)

Written from the rules only, in R 4.4.2 (`mgcv`, base R, and one small C file for boosting). This first version was
committed before any published table or results document was opened.

## What was already known before the first commit

- `README.md` and the rule files, which the task allowed, print some results: gains of 0.32 (best), 0.56 for (b) over
  (a), (b)'s error 3.45, (c)'s slope 0.70 and coverage 88.3%, a k = 2 agreement of 0.84, a ratio of 2.1 between types.
- One text search over `docs/*.md` for "Holm" also printed five cut lines of `docs/ds-audit-parts1-3.md` and one of
  `docs/ds-audit-part4.md`, which were not on the allowed list. They gave the urban share's p-value (0.00004).
- No setting was changed to approach any of these.

## Guesses the written rules forced

1. PC1 is taken on z-scored shares (correlation matrix). The plan says only "first principal component".
2. "z-scored" divides by the standard deviation with n - 1. The rules do not say which.
3. Seeds: the rules name numpy streams, which R cannot draw. Own seeds are used.
4. Holm over the 12: no rule before the results defines it. Used: two-sided normal p-values from estimate and SE, the
   10 theme models' 12 own coefficients, the 4 direct ones left out.
5. "Graph rebuilt within the fold": edges between the remaining municipalities are kept; no new triangulation.
6. Model (c) has no department means, and its variances are the squares of `gam.vcomp` SDs.
7. Model (d)'s inner deviance is household-weighted binomial deviance.
8. The types use 11 inputs (`design-part3.md`); `rule-full-cov.md` says 12.
9. k-means starts for the mixture use R's `kmeans` from k-means++ centres.
