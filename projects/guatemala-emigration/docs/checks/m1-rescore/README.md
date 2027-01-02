# Why a rerun of the M1 scorer gives one wrong reading fewer (2026-12-26)

Descriptive, computed after the results. No score is changed: Amendment 5 of `docs/prereg-extraction.md` keeps the
published ones.

**Cause.** Commit 0d8c0f7 (2026-12-25) corrected 15 misread cells of the 2002 report in the answer key,
`data/cells/index.jsonl` (`docs/data-decisions.md` D-41). One of the 15 is in the representative set: A8, San Marcos,
row 26, `r13_no_especificada`, from 6 to 9. Qwen, Claude and the whole-row reader had all read 9, so each was counted
wrong once where it was right. The other changed cells are in neither the representative nor the hard set. The reads
and the representative set have not changed since 2026-12-18, before the results.

**Proof.** Today's `scripts/m1_score.py`, run on the key as it was (`git show 3be3f28:./data/cells/index.jsonl`, SHA-256
c57d6552), gives `run_result.json` and all six CSV files back byte for byte. On today's key (0892693e) only the values below
change. So neither the scorer nor the reads explain the difference.

| Figure | Published (old key) | Rerun (corrected key) | As printed |
|---|---|---|---|
| Qwen, wrong of 2,315 | 64 | 63 | 2.76% to 2.72%: **2.8% becomes 2.7%** |
| Qwen, upper bound | 4.05% | 4.00% | 4.0%, same |
| Claude, wrong of 2,351 | 51 | 50 | 2.17% to 2.13%: **2.2% becomes 2.1%** |
| Claude, upper bound | 3.01% | 2.96% | 3.0%, same |
| Whole-row Qwen, wrong of 2,315 | 283 | 282 | 12.22% to 12.18%: 12.2%, same |
| Whole-row Qwen, upper bound | 20.82% | 20.77% | 20.8%, same |
| Weighted error, Qwen, Claude, whole-row | 2.14, 1.69, 10.94% | 2.06, 1.64, 10.87% | Claude's **1.7% becomes 1.6%** |
| Two planted errors that cancel, of 10,000 | 53 | 54 | **0.53% (0.41 to 0.69) becomes 0.54% (0.41 to 0.70)** |

**Verdicts, bars and gates: none changes.** H1 stays "miss" for the three readers (bar 0.5%), H2 "miss" in the scorer's file
(reported as not run) and H3 "not testable". The decoy gates, the hard set, the vote's calibration and the accepted
columns (76 and 80 of 120) are the same. One accepted test column held two misread published values (A5, Retalhuleu, rows 2
and 4); on the corrected key none does.

**Added 2026-12-29:** six more cells were corrected (D-44), and one of them is in the representative set (C2, Jutiapa, row 15). On that key (SHA-256
65881e65) the three readers have 62, 49 and 281 wrong. Every verdict is the same, and the published scores stay.

## Proposed edits (the first is on the page now)

1. `docs/results-extraction.md`, "Correction to the answer key": after "no verdict would change", add: "On the corrected
   key each of the three readers has one wrong cell fewer (63, 50 and 282), so Qwen's 2.8% would print as 2.7% and Claude's
   2.2% as 2.1%; the bounds print the same (`docs/checks/m1-rescore/README.md`)."
2. Leave 2.8% and 2.2% in the README, the model card and the data card: they are the scores under the rule.

## Rerun

In a scratch copy of the project, with the old key in place of `data/cells/index.jsonl`:
`.venv/bin/python -m scripts.m1_score OUT`, then compare OUT with `results/extraction` and `reports/extraction`;
`.venv/bin/python -m scripts.m1_compensating` for the last row. The weighted errors come from
`docs/checks/extraction/recompute.py OLD_KEY data/cells/index.jsonl`.
