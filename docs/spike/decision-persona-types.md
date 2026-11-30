# Decision needed: 12 or 10 persona types?

| | |
|---|---|
| Status | **Decided by the user on 2026-11-30: option B, 10 types.** Recorded as amendment 2 to the selection rule |
| Date | 2026-11-30 |
| Rule | `docs/spike/clustering-selection-rule.md` (with amendment 1) |

## What happened

The pre-registered rule chose **latent class analysis with 12 types**. Among the passing options it
had the most types within 10% of the best usefulness. It passed the stability gate (mean 0.803, worst
resample 0.676), though it was the least stable option that passed. The rule was followed as written,
and that was noted at the time.

The data audit then removed **12 exact duplicate rows (0.04% of the training data)**. Refitting on the
cleaned data changed the 12 types noticeably, and the student type disappeared. To measure it, both
fits were compared on the same 25,954 customers:

| | 10 types | 12 types |
|---|---|---|
| Agreement between the fits with and without the duplicates (adjusted Rand index; 1 = identical) | **0.963** | **0.766** |
| Largest share of students in any type, before → after | 30% → 27% | **68% → 27%** |

The 10-type solution barely moves; the 12-type solution reorganizes. The bootstrap gate in the rule
measures stability on one fixed dataset; this is a second, independent check, robustness to a tiny
change in the data, and 12 types fail it.

## Options

| Option | What changes | Honest cost |
|---|---|---|
| **A. Keep 12** (the rule as written) | Nothing | The persona types visibly depend on 12 rows out of 31,294. A sharp reviewer could find that, and the case study must say it |
| **B. Amend to 10** (recommended) | Amendment 2 to the selection rule: "a solution must also agree with itself (ARI ≥ 0.9) when refit on the cleaned data; the 12-type choice failed this (0.77), so the rule's next option, 10 types (0.96, and the best usefulness overall), is used". Disclosed as decided **after** seeing results, with both fits kept in the repo | It's a change after results. It is defensible because it adds a check rather than moving a threshold, and because 10 types were already the most useful solution (step 2 of the rule) |

**Recommendation: B.** A typology that changes when 0.04% of rows move isn't a finding. Ten types are
stable, were the most useful option under the original rule, and remain "many types from real data"
(≥ 6, step 5).

## Also corrected, either way

The false stereotype **F2** ("students are poor prospects for savings products") should rest on the
job itself, not on a persona type. In the cleaned 2008–09 training block, **students say yes 24.5%**
of the time (531 students), against a base rate of 9.1%. That is a real fact that needs no clustering
at all.
