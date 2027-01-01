# Results, M1: how well each reader reads the scanned 2002 report (2026-12-18)

**Rules:** `docs/prereg-extraction.md`, rule commit 6e399ed, rule content SHA-256
62595a947d2eeb3347ba0f61c4e70310423454e4c6e7b6729ad43d3e79c0d20c, with Amendment 1 (240bcbb, the sets), Amendment 2
(66a11a0, error types and the compensating-error method) and Amendment 3 (200c3e2, the mismatch review), committed
and pushed before any reading was scored, and Amendment 4 (500e034, **after results**: the scorer fixed to follow the
rule's own text; section 6). Also after results: Amendment 5 (corrected 2002 values) and Amendments 6 and 7 (how H2 is
reported), both 2026-12-25. **Scorer:** `src/eval_extraction.py` and `scripts/m1_score.py` (00d77af). **Results:**
`results/extraction/run_result.json`, `compensating.json`, `review.json`; `reports/extraction/scores.csv`,
`strata.csv`, `error_types.csv`, `coverage.csv`, `vote_calibration.csv`, `decoy_rounds.csv`, `mismatch_review.csv`,
`intervals.csv`. The first scoring is kept, unedited, in the `first_scoring/` folders beside them.

**How to read every number here.** A reader is scored only on cells whose published value did not use its own
reading (its eligible cells), and only in rounds that pass the decoy gate. An empty or unreadable answer counts as
wrong. The truth is the published, column-checked value on the representative set, Hugo's typed answer on the hard
set, and the printed department total for the column sets. The counts of H1, H2 and the column sets were recomputed
by a second path (DuckDB SQL and a plain loop) and match. These results describe one scanned report; they do not
touch the census data, and the 4 test departments of Parts 2 to 4 (opened at step 9, so not a clean holdout) play
no part here.

## 1. The verdicts

**What "representative" means here** (said plainly since 2026-12-26): the set is drawn from cells whose columns already added up,
21,367 of the 22,619 count cells on test pages. Harder cells are in the hard set.

**The readers work, but none is good enough alone.** Qwen and Claude read 97% to 98% of cells right in the
representative set, and 72% and 80% of the hard cells, and many of the
cells both missed came as a crop that cut the number (section 5). None reaches the
error bar unaided, so published values are checked against the printed totals. Only about 350 of the 75,468 cells name a person's reading.

- **H1, near-perfect reading (error at most 0.5% and upper bound at most 1.0% on the representative set): no reader
  meets it; each is "not near perfect" on its own.** Qwen misread 64 of 2,315 eligible cells (2.8%, upper bound
  4.0%); Claude 51 of 2,351 (2.2%, upper bound 3.0%); the whole-row Qwen baseline 283 of 2,315 (12.2%, upper bound
  20.8%). Vision OCR has no score. Both main readers need human review of the cells they get wrong or mark unsure.
- **H2, is a 2-of-3 vote more accurate than the best single reader on the hard set: a miss under the
  rule as written, reported as "not run".** Vision OCR did not pass its quality check, so no three-reader vote was
  possible. The scorer, applying the rule mechanically, prints
  "miss" for a two-reader vote (Qwen and Claude agreeing), which cannot beat Claude alone;
  Hugo chose to report H2 as not run, after results (section 6; Amendments 6 and 7). The two-reader numbers are in section 6 as descriptive results.
- **H3, can Vision OCR stand in for the others: not testable.** It got 79.9% to 84.5% of its decoys right in every
  set, under the 90% gate, so no Vision round counts; and before any reading, only 44 representative cells were
  eligible for it (Amendment 1), under the 500 the rule needs. Its "upper bound on all cells" has no counting round to
  be computed from.

## 2. What each reader did

| Reader | Representative, eligible | Wrong | Error | Upper bound | Hard set right | Wall clock per 1,000 cells |
|---|---|---|---|---|---|---|
| Vision OCR | no score (decoy gate) | | | | no score | 4.4 s |
| Qwen (cell crops) | 2,315 | 64 | 2.8% | 4.0% | 151 of 209 | 1,483 s |
| Claude (blind sheets) | 2,351 | 51 | 2.2% | 3.0% | 150 of 187 | 81.9 session minutes |
| Qwen (whole rows), under its run-plan bar | 2,315 | 283 | 12.2% | 20.8% | no score (decoy gate) | 1,874 s |
| 2-of-3 vote | descriptive only | | | | 118 of 209 | |

- **Claude's eligible cells.** 2,452 representative cells were eligible for Claude (Amendment 1); 101 of them sat on
  sheets that do not count, which leaves 2,351. Of 288 sheets, 283 were blind, 278 had every decoy right and 274 were
  both, so 274 count.
- **The sample is not weighted (audit, 2026-12-25).** The representative set takes extra cells from small strata.
  Weighted back to the 21,367 cells it was drawn from, the errors are 2.1% for Qwen, 1.7% for Claude and 10.9% for the
  whole-row reader (descriptive, computed after). All stay above the 0.5% bar.
- **Errors by table family (audit, 2026-12-25).** Table family C has the highest error for Qwen (24 of 308) and Claude
  (17 of 302); family B has it for the whole-row reader (189 of 645) (descriptive, computed after).
- **The hard set splits by page.** Page 89, a screenshot rather than a scan, is where every reader loses most: Qwen
  62 of 102 there against 89 of 107 elsewhere, Claude 72 of 102 against 78 of 85.
- **The hard-set truth is one person's reading (audit, 2026-12-25).** Hugo typed seven cells twice and gave the
  same number in four; the other three, all on page 89, were left out. In three scored cells his answer differs from the
  published value (`data/eval/HARD-SET.md`).
- **Most errors of the counting readers are blanks.** Over the representative and hard sets, 406 of the 493 measured
  errors are empty answers, 273 of them from the whole-row reader; without it, 133 of 210 errors are empty (63%).
  The commonest wrong digits are 6 read as 9 (7) and 6 read as 8 (6) (`reports/extraction/error_types.csv`).
- **Coverage and confidence.** Claude answered "?" on 28 of 187 hard cells and was right on 150 of the 159 it
  answered; Qwen has no way to abstain, so it counts as always confident. The vote agreed on 121 of 209 hard cells and was right on 118 of those; it never had
  three counting voters (`coverage.csv`, `vote_calibration.csv`).
- **Decoy rounds.** Qwen passed every round (97.6% to 100% of decoys right); the whole-row reader passed three and
  did not pass on the hard set (11 of 21); Vision passed none of its four. Every Claude sheet's rate is in `decoy_rounds.csv`.
- **Re-read hard sheets.** The 5 hard sheets read twice (Claude run plan, Amendment 1) scored 78 of 99 cells right in
  the first round and 78 of 99 in the second, the one scored.
- **Repeat runs gave the same answers.** Vision 6,891 of 6,891 cells, Qwen 50 of 50, the row reader 20 of 20 rows,
  Claude 445 of 445 crops on 19 repeat sheets (descriptive).
- **What was not recorded (audit, 2026-12-25).** The rule asked for the Qwen file hash and the LM Studio version; neither
  is in the run record. The second Vision pass was not kept, so its match cannot be checked again. The scorer cites the
  rule but does not refuse to run when the rule file changes, as the rule promised.

## 3. Columns and compensating errors

- **The column check accepts about two thirds of columns.** A column is accepted when every cell has two counting
  readers agreeing and the agreed values sum to the printed total: 63.3% (54.4 to 71.4) of the 120 test columns and
  66.7% (57.8 to 74.5) of the 120 validation columns. **These two intervals are Wilson intervals over columns, but the rule
  asked for resampling pages** (found 2026-12-26). Resampling pages gives 54% to 72% for the test columns and 54% to 81% for
  the validation columns, which sit on only 9 pages. The shares and the verdict do not change
  (`docs/checks/second-look/column_pages.py`).
- **Two errors rarely cancel in a column sum.** Planting two errors drawn from the measured error types into two
  cells of a test column left the sum equal to the printed total in 0.53% (0.41 to 0.69) of 10,000 pairs
  (Amendment 2; descriptive, no bar). It says how often the check could accept two wrong cells, not how often
  accepted columns are wrong.

## 4. The mismatch review: over its control limit, verdicts unused

Fresh Claude subagents, none of which read for the Claude reader, looked at the 60 distinct (cell, reader value)
mismatches and 262 planted controls, wrote their own reading first (hashed and committed, 9062109) and then chose
between two unlabelled candidates. They chose the truth on 258 controls and marked 4 "unreadable", which counts as
disagreement: 1.5%, above the rule's 1% bar. Under the rule, their verdicts on the 60 mismatches are not used. The 4
corrections they suggested stay for Hugo's review and change no value. The verdicts stay in `reports/extraction/mismatch_review.csv` for reference,
labelled "not independent of the Claude reader".

## 5. What this does not show

- **The vote had two voters, not three.** Because no Vision round counts, every vote would be "Qwen and Claude
  agree", which cannot be more accurate than Claude alone, so H2 was not run. Not testing it is a reading chosen after
  results; under Amendment 4's own text the result is a miss (Amendment 7,
  2026-12-25).
- **M1 tested the POC's single-crop OCR, not its page OCR.** The Vision OCR reader pinned in the rule is
  `cellocr2.swift`, which reads one cell crop once with no column-sum check; the POC used it only in its repair steps.
  The POC's main reader was page and tiled OCR with rebuilt rows, several variants per cell and a value kept only when
  its column summed exactly to the printed total; columns that did not add up went to Qwen, Claude and Hugo's manual
  rounds. That pipeline was not tested as a reader here. On the 6,140 read cells the POC published from OCR and sums
  alone, the single-crop reader agrees with the published value on 5,417 (88.2%, descriptive, computed after).
- **The scan is not of the best quality.** The source PDF is a scan of a printed report with skewed rows and dense
  pages (the POC needed a tilt per row, tiled OCR, and screenshots for page 89). This may have lowered every reader's accuracy, OCR most of all; it
  is a possible factor, not a measured cause.
- **Many misses come with a crop that cuts the number (audit, 2026-12-25).** Qwen and Claude both missed 41
  representative cells; in one look that was not blind, 39 of those crops cut off a digit. The whole-row reader, which saw
  a wider strip, read 29 of the 41 right. The other two are the San Marcos cell whose
  published value was wrong and a Jutiapa cell that was wrong too (D-44). So the error rates here describe the crops and the
  readers together.
- **The whole-row reader did not meet its run-plan bar.** Only 90.7% of its cells were valid against a 95% bar. 203 of the 205
  rows with a short reply used the full 400-token cap the plan set; the cause was recorded before scoring
  (`data/eval/reads/row_qwen/hand_check.md`). Its numbers are shown only beside that statement.
- **Promised but not done (audit, 2026-12-25).** The comparison with the old page split could not be made (Amendment 1).
  The hand-check flags were listed for Hugo, and no decision on them is recorded.
- **An older result, cited as it stands:** before this evaluation, on 300 held-out cells, Qwen had read 298 right and Claude 300. The OCR supplied those labels, so that set can't score the OCR.
- **Speed** is wall clock: Vision and the row reader ran alone. Qwen ran with 2 parallel workers, a deviation from
  the rule's "one job at a time", so its figure is lower than one worker would give. Claude's
  figure is the sum of its sheet readers' minutes, which ran many at a time.
- **Scope:** these numbers describe reading this one report's printed tables at these scales, not other scans.

## 6. Amendment 4 and the first scoring (disclosed)

The scorer was run once (93d46bd) before a cold review found that it did not follow the rule in five places
(Amendment 4): the vote and column check used readings from rounds that do not count (Vision's in every set, and
Claude's from sheets that do not count); speed summed per-cell seconds; the coverage curve, the vote's calibration,
every round's decoy rate and the 5 first-round hard sheets were missing; and the file names differed. The rule text
did not change; the scorer was fixed and every reader re-scored (00d77af). What changed:

| Result | First scoring (kept in `first_scoring/`) | Re-scored under Amendment 4 |
|---|---|---|
| H2: vote minus Claude, hard set | −2.7 (−7.4 to +1.7), inconclusive | not run (two-reader vote: −17.1 (−22.6 to −10.6)) |
| Vote, hard cells right | 167 of 209 | 118 of 209 |
| Test columns accepted | 70.8% (62.2 to 78.2) | 63.3% (54.4 to 71.4) |
| Validation columns accepted | 80.0% (72.0 to 86.2) | 66.7% (57.8 to 74.5) |
| Vote, hard cells by page | page 89: 74 of 102; other: 93 of 107 | page 89: 53 of 102; other: 65 of 107 |

Two-reader vote, descriptive (Qwen and Claude agreeing; the scorer's mechanical H2 output): vote minus Claude
−17.1 (−22.6 to −10.6) points on the 187 hard cells both could be scored on (paired, page-stratified bootstrap). By
page: page 89, vote 53 and Claude 72 of 102 (−18.6 points); elsewhere, vote 65 and Claude 78 of the same 85 cells
(−15.3 points). The other 22 of the 107 cells in the table have no Claude reading that counts, so they have no vote. On
all 2,500 representative cells the vote was right on 2,327; 185 of those labels came partly from a Qwen reading and 48
partly from Claude, so it is not a clean score.

**The interval is a little too narrow (added 2026-12-30, computed after).** The rule resamples pages, and page 89 is one page, so its 102 cells add no variation. Resampling those cells as
well gives −24.0 to −8.8 points instead of −22.6 to −10.6; the published interval stays, and both are below zero.

**For a new scoring (added 2026-12-30).** The 21 cells corrected on 25 and 26 December have no reader named in `data/cells/index.jsonl`, though blind Claude readings supported their
new values. Two of them are among Claude's 2,351 representative cells, so a scoring on the corrected key should leave them out. The published scores use the old key and are not affected.

H1, the single readers' scores, the error types and the compensating-error rate did not change. The first-scoring
H2 and column numbers used Vision readings that the rule says do not count; they are shown only here. Other
disclosures: Amendment 4 names the first scoring's 85 of 120 test columns but not its 96 of 120 validation
columns (both are in the table above); the scorer was dry-run once on Claude's reads alone before any scoring, with no number read
(Amendment 2); 5 of 288 Claude sheets were not blind and are never scored; Claude's run record cannot hold the seed,
temperature or token fields a subagent does not expose, and lists them as deviations; the first message to 12 of the
13 reviewers named the wrong file numbers, so they read nothing until sent the right names.

The scorer's warning logs from 2026-12-18 are empty and prove nothing. No log was kept for the draw, the review or
Claude's readers, and none of the readers' logs was tested with a planted warning. In the audit of 2026-12-25 a rerun gave the same
files byte for byte, with no warning in a log that caught a planted one.

## Correction to the answer key (2026-12-25, after results)

Three cells scored here were wrong in the published data (`docs/data-decisions.md` D-41): A8, San Marcos, row 26 in the
representative set, and A5, Retalhuleu, rows 2 and 4 in a test column. Qwen, Claude and the whole-row reader had read all
three correctly. The first was among the four corrections suggested in section 4. Another of those four, C2, Jutiapa, row
15, was right too and is corrected since 2026-12-26 (D-44). The scores above stay as they were (Amendment 5); no verdict would change. On the corrected
key each of the three readers has one wrong cell fewer (63, 50 and 282), so Qwen's 2.8% would print as 2.7% and Claude's
2.2% as 2.1%; the bounds print the same (`docs/checks/m1-rescore/README.md`).

**Second correction (2026-12-26).** With the Jutiapa cell corrected as well, each of the three readers has one wrong cell fewer
again (62, 49 and 281): Qwen's 2.8% would still print as 2.7% and Claude's 2.2% as 2.1%, the whole-row reader's 12.2% as 12.1%, and the upper bounds as 3.9% (Qwen), 2.9% (Claude) and 20.7% (whole-row), not 4.0%, 3.0% and 20.8%. The published scores stay and no verdict would
change (`docs/prereg-extraction.md`, Amendment 8).

## The study's inputs read again (added 2026-12-30)

This page measures how well a reader works alone. A later check asks another question: are the published values right? Claude agents read again, blind, 15,425 of the 15,428 municipal values that the study
uses, in the 18 development departments. **None was found wrong.** Two have a blotted digit that nobody could read, and rest on the printed sums; three were not opened. All 448 planted errors were caught, and the 733
cells read twice gave the same number both times. All readers are of one model family, so a misread they share with us would not show. The inputs of the 4 test departments were not part of this check. The scores above do not change (`docs/checks/reread/README.md`).

**Added on 2026-12-31:** of the 45,146 other published values of those departments, which no emigration model uses, 45,131 were read the same way. None was found wrong, 53 are unsettled, 45 of them on the blurred page 89, and 15 were not read.
