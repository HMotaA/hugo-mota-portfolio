# Results, M1: how well each reader reads the scanned 2002 report (2026-12-18)

**Rules:** `docs/prereg-extraction.md`, rule commit 6e399ed, rule content SHA-256
62595a947d2eeb3347ba0f61c4e70310423454e4c6e7b6729ad43d3e79c0d20c, with Amendment 1 (240bcbb, the sets), Amendment 2
(66a11a0, error types and the compensating-error method) and Amendment 3 (200c3e2, the mismatch review), all
committed and pushed before any reading was scored. **Scorer:** `src/eval_extraction.py` and `scripts/m1_score.py`,
run once (93d46bd). **Results:** `results/extraction/summary.json`, `reports/extraction/readers.csv`,
`strata.csv`, `errors.csv`, `intervals.csv`, `results/extraction/compensating.json` and `review.json`. **Runs:** one
run record per reader under `data/eval/reads/<reader>/run.json`.

**How to read every number here.** A reader is scored only on cells whose published value did not use its own
reading (its eligible cells), and an empty or unreadable answer counts as wrong. The truth is the published,
column-checked value on the representative set, Hugo's typed answer on the hard set, and the printed department total
for the column sets. Counts were recomputed by a second path (DuckDB SQL and a plain loop) and match.

## 1. The verdicts

- **H1, near-perfect reading (error at most 0.5% and upper bound at most 1.0% on the representative set): no reader
  meets it.** Qwen misread 64 of 2,315 eligible cells (2.8%, upper bound 4.0%); Claude 51 of 2,351 (2.2%, upper
  bound 3.0%); the whole-row Qwen baseline 283 of 2,315 (12.2%, upper bound 20.8%). Vision OCR has no score (below).
- **H2, is a 2-of-3 vote more accurate than the best single reader on the hard set: inconclusive.** The best single reader is
  Claude. The vote minus Claude is −2.7 (−7.4 to +1.7) points, a paired, page-stratified bootstrap interval that
  crosses 0, on the 187 hard cells both could be scored on.
- **H3, can Vision OCR stand in for the others: not testable.** Vision OCR got 80% to 85% of its decoys right in
  every set, under the 90% gate, so it has no score on any set.

## 2. What each reader did

| Reader | Representative, eligible | Wrong | Error | Upper bound | Hard set right | Seconds per 1,000 cells |
|---|---|---|---|---|---|---|
| Vision OCR | no score (decoy gate) | | | | no score | 41 |
| Qwen (cell crops) | 2,315 | 64 | 2.8% | 4.0% | 151 of 209 | 2,959 |
| Claude (blind sheets) | 2,351 | 51 | 2.2% | 3.0% | 150 of 187 | 4,479 |
| Qwen (whole rows), failed | 2,315 | 283 | 12.2% | 20.8% | no score (decoy gate) | 5,309 |
| 2-of-3 vote | descriptive only | | | | 167 of 209 | |

- **The hard set splits by page.** Page 89, a screenshot rather than a scan, is where every reader loses most:
  Qwen 62 of 102 there against 89 of 107 elsewhere, Claude 72 of 102 against 78 of 85, the vote 74 of 102 against 93
  of 107.
- **Most errors are blanks, not wrong digits.** On the representative and hard sets together, 406 of the 493 measured
  errors (82%) are empty answers and 18 are separator problems; the commonest wrong digits are 6 read as 9 (7) and 6 as 8
  (6) (`reports/extraction/errors.csv`).
- **Repeat runs gave the same answers.** Vision 6,891 of 6,891 cells, Qwen 50 of 50, the row reader 20 of 20 rows,
  Claude 445 of 445 crops on 19 repeat sheets (descriptive; never scored).

## 3. Columns and compensating errors

- **The column check accepts most test columns.** A column is accepted when every cell has 2 of 3 readers agreeing
  and the agreed values sum to the printed total: 70.8% (62.2 to 78.2) of the 120 test columns, and
  80.0% (72.0 to 86.2) of the 120 validation columns.
- **Two errors rarely cancel in a column sum.** Planting two errors drawn from the measured error types into two
  cells of a test column left the sum equal to the printed total in 0.53% (0.41 to 0.69) of 10,000 pairs
  (Amendment 2; descriptive, no bar). It says how often the check could accept two wrong cells, not how often
  accepted columns are wrong.

## 4. The mismatch review (not independent of the Claude reader)

Fresh Claude subagents, none of which read for the Claude reader, looked at the 60 distinct (cell, reader value)
mismatches and 262 planted controls, wrote their own reading first (hashed and committed, 9062109) and then chose
between two unlabelled candidates. On the controls they chose the truth 258 times of 262 and never the planted value.
On the 60 items: the reader was wrong 14 times, the crop could not be read 38 times, 4 stayed unresolved, and 4
times the reviewer's own reading and choice agreed with the reader against the published value. Those 4 are
proposed corrections for Hugo; no data was changed (`reports/extraction/review_items.csv`). Many unreadable crops
cut off the number's leading digits, so part of what the readers got wrong is the crop, not the reading.

## 5. What this does not show, and what was disclosed

- **Vision OCR still votes.** The rule makes Vision OCR one of the three voters in the 2-of-3 vote and the column
  check, gate or not; the vote and column numbers above include it as written.
- **The whole-row reader failed its run plan.** Only 90.7% of its cells were valid against a 95% bar. 203 of the 205
  rows with a short reply used the full 400-token cap set in the plan; the cause was recorded before scoring
  (`data/eval/reads/row_qwen/hand_check.md`). Its numbers are shown only beside that statement.
- **Claude's reads:** 5 of 288 sheets were not blind and are never scored; 274 sheets passed the decoy rule. The
  run record cannot hold the seed, temperature or token fields a subagent does not expose; they are listed as
  deviations.
- **Dry run:** the scorer was run once on a scratch copy with only Claude's reads present, before any scoring, to
  check that it runs; no number was read (Amendment 2).
- **Review instructions:** the first message to 12 of the 13 reviewers named the wrong file numbers, so they read
  nothing and wrote nothing; they were sent the right names before any reading.
- **Scope:** these numbers describe reading this one report's printed tables at these scales; they say nothing about
  other scans.
