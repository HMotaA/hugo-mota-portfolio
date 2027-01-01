# Do the published scores of "Ask the study" come back?

Checked on 2026-12-26 by Claude Code, computed after the results. The script and its output stay outside the repository.

**The published development scores are right for the runs as they were made. They do not come back from the files as they are now,**
because hidden counts were later taken out of those files. The scorer is not the cause.

## The five development runs

| Run | Numeric exactness, published | From the files of 2026-12-26 | Right sources, published | From the files of 2026-12-26 |
|---|---|---|---|---|
| dev-0 | 25 of 40 | 23 | 32 of 47 | 31 |
| dev-1 | 30 of 40 | 28 | 37 of 50 | 36 |
| dev-2 | 35 of 40 | 34 | 40 of 50 | 40 |
| dev-3 | 37 of 40 | 35 | 42 of 50 | 41 |
| dev-4 | 35 of 40 | 33 | 41 of 47 | 41 |

The other five metrics do not move in any run.

**Added 2026-12-29:** scoring the current files
(`python -m src.eval_agent`, in a clean clone) gives exactness 23, 29, 34, 36 and 33, and right sources 31, 37, 40, 42 and 41. Dev-1 and dev-3 gained one in each because one saved answer in each was edited on 2026-12-28. The published scores stay.

## Cause and proof

A privacy change of 2026-12-23 (D-40) rounded or withheld figures in the saved answers and changed one expected answer. An answer whose
figure was withheld can no longer match or be backed. Each part was swapped alone:

- **Scorer, questions and answers as published:** all five saved reports come back in full, every question's row included.
- **Today's scorer on the published files:** the same five reports. No change to the code moved a score.
- **Only the edited answers:** all of today's differences appear. The later masking (D-43) moves nothing more.
- **Only today's questions:** one point less in four runs, on a question that the edited answers lose anyway.

`docs/prereg-agent.md`, Amendment 2, said this on 2026-12-23: "scoring the edited files again would not reproduce them". The results page did not then; since 2026-12-26 it does.

## Every published figure that rests on the scorer

| Where | Figures | Holds? |
|---|---|---|
| `docs/results-agent.md`, section 3 | exactness 25, 30, 35, 37, 35; trap recall 29, 30, 30, 23, 29 | Yes, from the published files; exactness not from today's |
| `results/agent/metrics.csv` | 42 rows | Yes: all equal the saved reports, and their Wilson intervals come back |
| `docs/ds-audit-agent.md`, C5, D5, F1, F2 | ranges over the five runs, 35 against 29 | Yes, same condition |
| `docs/results-agent.md` section 1, `README.md`, `docs/model-card.md`, site data | the seven sealed metrics and the four missed bars | They follow from the public rows of `results/agent/sealed.json`; not scored again |
| `docs/checks/evals-attack`, `README.md`, site | 60 of 80 pass every check; 29 of 34; 19 of 30 and 10 of 10 | Yes, from the same rows |

**The sealed run:** its answers were not opened here. The same cause could apply to a new scoring if those answers or their questions were ever
masked. The published score does not depend on that: it was made on 2026-12-19, before any masking, and `docs/checks/agent/recompute.out`
(2026-12-25) counted the saved answers again and got the same seven results.

## Proposed edit (made on 2026-12-26; figures and wording updated on 2026-12-29)

No published number is wrong. `docs/results-agent.md`, section 3, replace "Numeric exactness went 25, 30, 35, 37 and 35 of 40;" with:

> Numeric exactness went 25, 30, 35, 37 and 35 of 40, scored on the answers as they were made; the saved answers have since had figures rounded or
> withheld for privacy, so scoring today's files gives 23, 29, 34, 36 and 33 (`docs/checks/agent-rescore/`);
