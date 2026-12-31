# Two independences of the causal diagram that the pre-registration left out

**Computed after, 2026-12-30.** No rule was written before these results: they were seen during a review of the code. No 2018 outcome was read, and no published estimate or verdict changes.

**What was missing.** `docs/prereg-part2.md` says that the diagram implies 14 independences among the measured 2002 conditions, and 7 after Amendment 1. It implies 16 and 9. The same two are missing from both lists:
services and labour, and housing and labour, each given labour's measured causes (earlier emigration, education, farm work and urban share).

**Method.** `run.py` reads the arrows from the pre-registration and derives the list by d-separation. It then runs the tests of `src/dagchecks.py` on the published list with the two added: partial correlation, department-cluster bootstrap with 2,000 resamples and the same seed, effective n, power at a partial correlation of 0.3, and Holm over all tests of the round.
It stops unless every published row comes back equal. The added rows are in `added.csv`.

| Added test (both rounds) | Partial r (95% interval) | p | Effective n | Power | Verdict |
|---|---|---|---|---|---|
| Services and labour | 0.15 (0.04 to 0.26) | 0.008 | 72 | 0.70 | uninformative; fails only before Holm |
| Housing and labour | −0.15 (−0.34 to 0.10) | 0.194 | 44 | 0.47 | uninformative |

| Tests | Published | With the two added |
|---|---|---|
| Round 1: all / fail after Holm / not judged / pass | 21 / 4 / 16 / 1 | 23 / 4 / 18 / 1 |
| Round 1: fail before Holm | 8 | 9 |
| Round 2: all / fail after Holm / not judged / pass | 13 / 0 / 13 / 0 | 15 / 0 / 15 / 0 |
| Round 2: fail before Holm | 3 | 4 |

**What it means.** The data still neither supports nor contradicts the final diagram, and the conditions that each model adjusts for do not come from this list. One more test fails before Holm, so the support is a little weaker than the published counts say.

`config/dag_implications.json` and `reports/dag_checks.csv` stay as they were run. `tests/test_diagram_independences.py` derives the list from the arrows and fails if any other independence is missing.
