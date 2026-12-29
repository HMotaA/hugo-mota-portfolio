# Rule: how well each reader reads the scanned 2002 report (Guatemala emigration, M1 T-106)

This rule was committed before results. Every field below is required; `scripts/rule_check.py` fails the file while
any field is missing or any angle-bracket placeholder is left. Amendments go at the end, never in this text. It
copies the bars of `docs/plans/EVALS.md` §1 and `config/eval_extraction.yaml` (block at the end); the page split
fixed here is reused by M2 and M3. Prereg commit: recorded in the second commit, "hash recorded".

**Plan:** projects/guatemala-emigration/docs/plans/EVALS.md (paths in this file are from the project folder unless they start with `projects/`; section 1, extraction; section 2.1, the page split), with docs/plans/PLAN.md section 4.2
and the studio method `scan-to-verified-table`.

**Data:** the cell index `data/cells/index.jsonl` (SHA-256 c57d6552d9f57727a7ca3a753bf2da2872e2a3d4b4e71e4db19b9f31575c17b4,
75,468 municipal count cells) and its crops (`data/cells/crops.sha256`); the hard set `data/eval/hard_set.jsonl`
(209 cells, T-105; SHA-256 92af864af621973e6ca2859228fe4cb4dd14ca5137167859aa7a8da187c2d7ad); crops listed in
`data/cells/crops.sha256` (SHA-256 22694ce9e0a1e7b74581414abd13c620b8700586db1bcfe58ebf28119cdbcacc). In: count cells with a box on a rendered page, plus the hard set's page-89 cells read from the
page-89 screenshots. Out: averages (never in the index), cells with no box, and for the representative set every
derived, A4 and page-89 cell (definitions below). The readers see only crops: never a value, a status, another
reader's answer or the page around the cell.

**Hypotheses:**
- H1 (near perfect, per reader, one-sided): each reader's exact-match error on its eligible representative cells
  (Scorecard) is at most 0.5%, with the upper end of its 95% interval at most 1.0%. A reader with fewer than 500
  eligible cells is "not testable" on H1.
- H2 (the vote pays off on hard cells, one-sided): the three-reader vote's accuracy on the hard set is higher than the
  best single reader's among vision_ocr, qwen, claude_blind and row_qwen; the paired 95% bootstrap interval of the
  difference (vote minus best reader) lies above 0.
- H3 (pivot, an equivalence-style reading): Vision OCR meets H1, and for each other reader and vote3 the paired 95%
  interval of (reader minus vision_ocr) has its upper end below +0.5 points on the representative set (on cells
  eligible for both) and below +3 points on the hard set. If so, the finding is that the readers' value was in the
  hard cells; the plan does not change. If vision_ocr is not testable on H1, H3 is "not testable" and the
  representative half is reported only as descriptive (see Scorecard: almost every verified cell used Vision OCR).

**Candidates:**
- vision_ocr: Apple Vision, `extraction/method/cellocr2.swift` (cell crop x3 plus ink count), macOS version recorded.
- qwen: LM Studio `qwen/qwen4-35b-a3b` through `extraction/vision_reader.py` (temperature 0, seed 1, max_tokens 400);
  model id, quantisation, file hash and LM Studio version recorded.
- claude_blind: Claude Opus 5.5 subagents under the `blind-read` skill, sheets of 24 crops (about 10% decoys).
- row_qwen (baseline): the same Qwen reads the printed row strip and returns all its numbers, mapped to columns by
  position (T-111).
- vote3: Vision OCR, Qwen and Claude; the value two of the three agree on, otherwise abstain.

**Scorecard:** exact-match accuracy (decides): the reading as an integer after removing thousands separators equals
the truth; an empty or unparsable reading is wrong, and a vote3 abstention is wrong (only parsable integers can agree;
two empty or two "?" readings do not agree). Intervals are 95% percentile bootstrap intervals over pages, 2,000
resamples, seed 20261213 (paired: both readers' results resampled on the same pages). On the hard set the bootstrap is
stratified: page 89 and the other pages are resampled separately, and results are also reported per stratum. The H1
upper bound is the larger of the page-bootstrap 97.5th percentile and the Wilson 95% upper bound on cells (with 0
errors, Wilson alone), because a page bootstrap collapses when errors are rare. Also reported: error types
(dropped digit, extra digit, substitution with its confusion pair, transposition, wrong row, wrong column, separator
misread, empty), classified from the string pair by `src/eval_extraction.py`; abstention as accuracy against coverage
(Qwen has no confidence and counts as always confident; the vote's confidence is its agreement level); calibration of
the vote's agreement levels (accuracy per level, with n); speed in seconds per 1,000 cells on the Mac (wall clock, one
job at a time) and Claude session minutes per 1,000; the compensating-error rate (T-113). Truth: representative set =
the published, column-checked value; hard set = Hugo's typed answer; column sets = the printed department total. A
reader is scored on the representative set only on its eligible cells: those whose accepted value did not use its
own reading, from `lectores` (V = Vision OCR, Q = Qwen, E = Claude's eye; an empty `lectores` means the page OCR,
also Apple Vision, supplied the reading, so it counts as V). row_qwen uses qwen's rule. vote3 uses all three readers,
so no representative cell is eligible for it: its representative score is descriptive only. Each reader's eligible
n is listed; a comparison of two readers uses only cells eligible for both. Known before any reading: about 70,567
of the verified cells have an empty `lectores`, so vision_ocr's eligible cells are few and are the cells the OCR
did not supply (a biased subset); its score on all representative cells is printed as an upper bound, with the
sentence "OCR supplied these labels, so this is an upper bound", and is never used for H1 or H3.

**Selection steps:**
1. Build the sets (T-107) exactly as in Definitions, then record their SHA-256s in an amendment "sets drawn, no rule
   change".
2. Run every reader once over every set from fresh crops (T-108 to T-111), with the decoy gate; rounds that fail it
   do not count.
3. Score with `src/eval_extraction.py` (T-112); a verdict per hypothesis, in the order H1, H2, H3; the best single
   reader for H2 is the one with the highest hard-set accuracy (tie: the higher representative accuracy, then the
   order of Candidates).
4. Review every mismatch (T-114) under the protocol in Definitions; reviews never change a score or a value.

**Pass thresholds:**
- H1: error at most 0.005 and upper 95% bound at most 0.010, per reader, with at least 500 eligible cells.
- H2: lower 95% bound of (vote accuracy minus best single reader accuracy) on the hard set above 0.
- Decoy gate: a round is one reader's pass over one set (for claude_blind, one sheet). A machine reader's round
  counts when at least 90% of its decoys are right; a Claude sheet counts only when every decoy on it is right. The
  decoy pass rate of every round is published.
- Mismatch reviewer: its verdicts are used only if it disagrees with at most 1% of the control cells (10% of the
  cells where reader and truth agree, from all sets, mixed in blind); with fewer than 100 controls this allows no
  disagreement.
- Column sets: acceptance = every cell of the column has two of {vision_ocr, qwen, claude_blind} agreeing and the agreed values sum exactly to the
  printed total; reported as a share of the 120 test columns with its interval (no bar; the M3 threshold is chosen on
  the validation columns only).

**Levels:** 95% intervals throughout, as EVALS fixes them. H1 is a bar per reader, reported reader by reader and
never as "some reader is near perfect", so it needs no family adjustment. H2 is one confirmatory comparison. Any
statement that names a best reader on the representative set compares 5 readers and uses Holm over the 4 pairwise
differences with the leader at a family level of 95%,
with p = 2 x min(share of bootstrap differences <= 0, share >= 0); the leader is the reader with the highest point
accuracy, picked on the same data, and the report says so; the error-type and stratum tables are descriptive.

**Sample size:** representative 2,500 cells. With all 2,500 eligible, the H1 bar passes with at most 12 errors; the
chance of passing (Wilson bound alone) is 0.998 at a true error of 0.2%, 0.958 at 0.3% and 0.519 at 0.5%, so a reader
right at the bar passes about half the time, and the page bootstrap can only lower these. Hard set: the 209
cells T-105 found; its paired interval is only as narrow as the readers' disagreements allow (not computed in
advance), so a miss on H2 with an interval crossing 0 reads as inconclusive, never as "no difference". Column sets: 120 + 120 whole columns (1,375 and 278
are eligible).

**Smallest effect:** 0.5 percentage points of accuracy on the representative set (the near-perfect bar), and 3
percentage points on the hard set (one cell in about 33). A hard-set difference whose interval lies above 0 but whose
point estimate is under 3 points is reported as "detectable but small".

**Stopping rule:** each reader reads each set once, from fresh crops, in the night window (`docs/runbooks/mac.md`); a
crash resumes from the append-only record and is not a new round. No set is re-read, enlarged or re-drawn after any
reading is scored. A round that fails the decoy gate may be re-run once only for a technical cause found and fixed
before the re-run (wrong crops, a crashed or wrong model), recorded with the cause; otherwise that reader has no score
on that set and the report says so. The technical cause is committed before the re-run starts, and the failed
round's scores are kept and reported beside the re-run. row_qwen gets at most 2 night windows (T-111).

**Exclusions:** fixed before any reading. The representative population is the cells on test pages (Definitions). Representative set: only `estado` heads "verificado: suma de municipios =
departamento" and "verificado A1: dos lectores + suma"; out if the `estado` contains "derivado", "tomado de",
"resuelto: lectura que cuadra", "A4" or "página 89", if it has no box, or if it is in the hard set. Hard set: as
T-105 (`data/eval/HARD-SET.md`); a page-89 cell with no recorded screenshot box is left out and listed. Column sets:
a column is out if any cell is not `verificado*`, has no box, lies on a page outside the set's pages, or is in the
hard set. A missing, empty or unparsable reading is a wrong reading, never a dropped cell; a Claude "?" is wrong for
accuracy and counts as an abstention in the coverage curve.

**Analysis script:** projects/guatemala-emigration/src/eval_sets.py builds the sets (its T-107 functions committed with tests before the draw);
`src/eval_extraction.py` computes every confirmatory result (written in T-112 with a hand-computed unit test per
metric and per error type, committed before any reading is scored). Both read this rule's commit and refuse to run
when the working copy of this file differs from it.

**Results:**
- docs/results-extraction.md: confirmatory
- results/extraction/run_result.json: confirmatory
- reports/extraction/scores.csv: confirmatory
- reports/extraction/error_types.csv: descriptive
- reports/extraction/strata.csv: descriptive
- reports/extraction/mismatch_review.csv: descriptive

**Not governed:** none listed. `reports/` is shared with Parts 1 to 4, whose files are governed by the rules their
results docs cite; the two T-102 box-test files in the extraction reports folder are a build check made before this
rule and before any reading, under no rule.

**Locked data:** none. The sets are drawn from public published values; the Claude sheet keys live in
`~/gtm-private/sheet-keys/` and are joined only after the sheet answers are hashed and committed (T-110).

**Success:** a reader that meets the H1 bar is "near perfect on the representative set" (error and interval stated);
H2 passes when the vote's gain on the hard set has its interval above 0, and its size is read against 3 points. The
report states each verdict first, then the number, then the limit (the 4 test departments were opened at step 9 and
are not a clean holdout; OCR's upper bound).

**Failure:** a reader above the H1 bar is reported as "not near perfect", with its error and interval, beside the
others; an H2 interval that crosses 0 is "no measurable gain from the vote on the hard cells" (inconclusive at this n);
a miss is published as a miss, in the same table and type size as a pass. H3 holding is reported as the pivot finding.

**Definitions:**
- Content hash = SHA-256 of the file's bytes as committed (UTF-8 JSON lines, one object per line, ending in "\n").
- Pages are 1-based PDF page numbers (`page` in the index, the page a cell's box lies on). Rows (`fila`) are 0-based
  within a department block of the published long CSV; column keys of the method's records are 0-based indices into
  the table's department CSV header after `departamento`.
- Page split (all of M1 to M3): P = pages holding a `verificado*` cell with a box, sorted ascending. Test pages =
  P[::5] together with every page holding a hard-set cell. Validation pages = round(0.10 x n) of the remaining n pages,
  drawn by `numpy.random.default_rng(20261214).choice(sorted remaining, size, replace=False)`. Train pages = the rest.
  M2 stops if train holds fewer than 30,000 cells.
- Representative draw: strata = table family (first letter of `cuadro`) x digit count of the published value (1-2,
  3, 4, 5+) x `tilted_page` (true when the page is listed in `extraction/records/tilt`, as the index records it); each non-empty stratum first gets min(30, its size); the rest of 2,500 is shared in proportion to
  each stratum's remaining size by largest remainder (ties by stratum order: family, digits, tilt false before true).
  Within a stratum, cells are drawn without replacement from the sorted cell ids.
- Seeds: `numpy.random.SeedSequence(20261213).spawn(4)`: stream 0 the representative draw (strata in sorted order),
  stream 1 the test columns, stream 2 the validation columns, stream 3 the decoys.
- Whole column = all municipal cells of one (cuadro, departamento, variable); its printed check is the department
  value in the table's `data/ine2002/cuadro_*_departamentos.csv` (e.g. `cuadro_A1_departamentos.csv`). 120 test and 120 validation columns are drawn uniformly
  without replacement from the eligible sorted column keys.
- Decoys: 10% of every reading round per table family, drawn from test-page cells in no set; for a set holding
  page-89 screenshot crops, decoys come in the same share from page-89 cells in no set, so decoys look like the cells
  around them. A decoy is scored only for the gate, never in a result.
- The other EVALS 1.1 sets and limits: the existing held-out set (300 cells, OCR-supplied labels; first reported
  result Qwen 298/300, Claude 300/300) is cited as it stands and is never used for an OCR score; its page split is
  `export_cells.py`'s, and T-107 reports how many pages its split and this one place differently. The hard set never
  yields an overall error rate (it is chosen as hard). The representative set is never training data for anything.
- Mismatch review (T-114): a fresh Opus subagent, never one that read for claude_blind, labelled "not independent of
  the Claude reader". It sees the 4.4-scale crop only, writes its own reading, then sees the two candidate values
  (shuffled, unlabelled) and chooses one, both wrong, or unreadable. "Truth wrong" needs its own reading to equal the
  reader's value; it never changes data and goes to Hugo as a proposed correction.

```yaml
# copy of config/eval_extraction.yaml (whole file, values as committed)
seed: 20261213
test_pages: every_5th_page_with_verified_cells
representative:
  n: 2500
  from_status: ["verificado", "verificado A1"]
  exclude: [derived, A4, page_89, averages]
  own_reading_rule: skip_cells_whose_accepted_value_used_this_reader
  strata:
    table_family: [A, B, C, D]
    digits: ["1-2", "3", "4", "5+"]
    tilt: [tilted, flat]
  min_per_stratum: 30
  allocation: proportional_largest_remainder
hard_set:
  rule: estado mentions Hugo's reading, reconciled with extraction/records/manual_read*/
  truth: hugo_typed_answer
  exclude: [decoys, no_cuenta]
column_sets:
  test: 120
  validation: 120
  truth: printed_check
decoys:
  share_per_family: 0.10
  gate: pre-registered in docs/prereg-extraction.md
claude_sheets:
  crops_per_sheet: 24
  keys_dir: ~/gtm-private/sheet-keys
readers: [vision_ocr, qwen, claude_blind, row_qwen, vote3]
bootstrap: {unit: page, resamples: 2000, seed: 20261213}
bars:
  near_perfect_error_max: 0.005
  near_perfect_error_upper_ci_max: 0.010
judge:
  control_share: 0.10
  max_control_disagreement: 0.01
```

The bars alone, for `make check-prereg`:

```yaml
# bars: config/eval_extraction.yaml bars
near_perfect_error_max: 0.005
near_perfect_error_upper_ci_max: 0.010
```

Prereg commit: 6e399ed (pushed to origin/feat/gtm-m1-extraction on 2026-12-16, before any reading).

## Amendment 1 — 2026-12-16, before results

**What happened.** The sets were drawn (T-107) by `python scripts/m1_draw_sets.py` at commit 8f49b58, under this rule
as committed in 6a72664; no reading exists yet. Two fixes came first, neither touching a rule. The first draw attempt
(code at 19ef311) stopped before writing anything, because the printed-check reader also opened the national table
`cuadro_16_...`; f1ae00d limits it to tables A1 to D5. Then the gate found that the prereg git check sat in `src/`,
where no module may call subprocess; 8f49b58 moves it to the script. The draw run at f1ae00d and the run at 8f49b58
gave byte-identical files.
**Change.** No rule changes. Recorded here: the sets and their SHA-256s (bytes as committed):
- `data/eval/page_split.json` a777d06ab427fb742098d3cf03db345c65457ca1c9e472776ea54cce609de960: 38 test, 9
  validation and 85 train pages; train holds 48,372 verified boxed cells (stop rule 30,000: passed).
- `data/eval/representative.jsonl` 918f0740e25f13092aff301b257507aba34d07cb828ee2f09f02f5c6466bdd33: 2,500 cells in
  28 strata (smallest 8, the whole stratum; largest 289) from 21,367 eligible cells.
- `data/eval/columns_test.jsonl` dd3acbdc7b59164fe5e92a1e73fa4748eb16b3c950e8464c61861914eaecb9c9: 120 columns,
  1,941 cells; `data/eval/columns_validation.jsonl`
  5765d663b1d43fcd0c3ef785151a83cef2b4dd4c965840f8b5a5163d25bf63ed: 120 columns, 1,809 cells. Every column's cells
  sum to its printed check (checked by a second script).
- `data/eval/decoys.jsonl` 3ed83d8eddf5b33976ffe09fbc0d1c42f4847ccaae2d438e1226f140388af43d: 647 decoys
  (representative 251, hard 21 of which 10 from page 89, test columns 194, validation columns 181), none in any set.
- `data/eval/hard_set.jsonl` unchanged (92af864a...).
- Eligible representative cells per reader (from `lectores`, not from any reading): qwen 2,315, claude_blind 2,452
  (both 2,311), vision_ocr 44. So vision_ocr is "not testable" on H1 and H3 is "not testable", as the rule says.
- The comparison with `export_cells.py`'s old page split, promised in Definitions, cannot be made exactly: it needs
  the method's intermediate `muni_verified.json`, which is not in the imported records. The old 300-cell held-out
  set is only cited, never re-scored, so no M1 result depends on it.

## Amendment 2 — 2026-12-18, before results

**What happened.** The rule names the compensating-error rate (T-113) but not its method, and the scorer's error
types needed a fixed order. Both are fixed here before any reader is scored. Disclosed: the scorer was dry-run once
on a scratch copy with only the Claude reads present (to check that it runs). Its one printed line showed H2 "miss"
and H3 "not testable", placeholders that follow from one reader alone (vote3 abstains everywhere); no number
was read, and no file from that run is kept or committed.

**Change.** Added, nothing removed:
- Error types (`src/eval_extraction.py` `error_type`, c1ad2ab) are checked in this order: empty (no parsable value),
  separator (no parsable value but the same digits as the truth), substitution with its confusion pair (one digit
  changed), transposition (two adjacent digits swapped), dropped digit, extra digit, wrong row (equals the cell above
  or below in its column), wrong column (equals another cell of its printed row), other.
- Compensating errors (T-113, `src/eval_compensating.py`, descriptive, no bar): the share of planted error pairs that
  leave a column's sum equal to its printed check. Error model: the error types measured on the representative and
  hard sets, pooled over the four single readers, without "empty", "separator" and "other" (they give no planted
  value). Each planted pair takes one of the 120 test columns uniformly, two distinct cells of it uniformly, and for
  each cell one error type drawn in proportion to the measured counts; the type is applied to the published value
  (substitution: a uniformly chosen position holding the confusion pair's first digit, changed to its second, or
  redrawn if the value has no such digit; transposition: a uniformly chosen adjacent pair of different digits;
  dropped or extra digit: a uniformly chosen position, the extra digit uniform 0-9; wrong row or column: a uniformly
  chosen neighbour value, redrawn if there is none or it equals the value). When the drawn type cannot apply to the
  value or gives back the published value, a new type is drawn, up to 20 times per cell; after that the whole pair is
  redrawn. 10,000 pairs from
  `numpy.random.default_rng(20261220)`; the rate is reported with its Wilson 95% interval. It says how often the
  column check could accept two wrong cells; it is not a rate of accepted wrong columns.

## Amendment 3 — 2026-12-18, before results

**What happened.** The mismatch review (T-114) needed details the rule leaves open: which cells are items, what a
control's second candidate is, and how items reach the reviewer. Fixed here before any reader is scored and before
any review exists.

**Change.** Added, nothing removed (`scripts/m1_review_items.py`):
- Items: the scored cells of the representative and hard sets (after eligibility and the decoy gates, as in
  `scripts/m1_score.py`) where a single reader's parsable value differs from the truth; one item per distinct
  (cell, reader value), naming every reader that gave it. A null reading has nothing to compare and is counted, not
  reviewed.
- Controls: 10% (rounded up) of the scored cells where some reader agrees with the truth, drawn with
  `numpy.random.default_rng(20261221)`. A control's second candidate is the truth with one digit changed (position
  and new digit uniform from the same generator; never a leading 0). A control counts as a disagreement unless the
  reviewer chooses the truth.
- Items and controls are shuffled together, each item's two candidates in random order, and cut into packets of 25.
  A fresh subagent per packet first writes its own reading of every crop; that file is hashed and committed before
  it sees the candidates (A or B, both wrong, unreadable). The key stays in `~/gtm-private/review-keys/`.
- Verdicts: choosing the truth is "reader wrong"; choosing the reader's value is "truth wrong" only when its own
  reading equals that value, otherwise "unresolved"; "both wrong" and "unreadable" as written.

## Amendment 4 — 2026-12-18, after results

**What happened.** The scorer was run once (93d46bd). A cold review of the results doc then found that the scorer
did not do what this rule already says, in five places: (1) Selection step 2 says rounds that fail the decoy gate "do
not count", but the vote and the column check still used every reading, including Vision OCR's (it failed the gate in
every set: 79.9% to 84.5% of decoys right) and Claude's readings from sheets that did not count; (2) speed was the sum
of per-cell seconds, not "wall clock, one job at a time", and Claude session minutes were not given; (3) the coverage
curve, the calibration of the vote's agreement levels and the decoy pass rate of every round (Claude: every sheet)
were not written; (4) the first-round answers of the 5 re-read hard sheets (Claude run plan, Amendment 1) were not
scored beside the second ones; (5) the result files were not written under the names in **Results**. Separately, the
mismatch review's reviewers disagreed with 4 of 262 controls (1.5%, all "unreadable"), above the 1% bar, so under
the rule as written its verdicts are not used.

**Change.** The rule text is unchanged; the scorer is fixed to follow it. A reading from a round that does not count
(a machine reader's round under 90% of decoys right, or a Claude sheet that is not blind or has a wrong decoy) is
missing for the vote and for the column check, exactly as a missing reading: the vote needs two of the counting
readings to agree. Speed: wall clock from each run record's start and end, per 1,000 asked cells; Claude: the sum of
its sheet readers' wall times in minutes per 1,000 cells. The coverage curve (accuracy against coverage, a Claude "?"
and a vote without agreement abstain; Qwen counts as always confident), the vote's calibration (accuracy per
agreement level, with n), every round's decoy pass rate and the 5 first-round hard sheets are written. Files go under
the names in **Results** (`run_result.json`, `scores.csv`, `error_types.csv`, `mismatch_review.csv`, `strata.csv`).
The mismatch review is reported as failing its control bar, its verdicts unused.

**Disclosed.** Results were seen: the first scoring gave H2 "inconclusive" (vote minus Claude −2.7 points, −7.4 to
+1.7) and 85 of 120 test columns accepted. The change follows the rule's own words, not those numbers, and its effect
on them was not known when it was written. The first scoring is kept, unedited, in `results/extraction/first_scoring/`
and `reports/extraction/first_scoring/`, and the results doc shows both.

**Re-scored.** All candidates (every reader and the vote, every set) under the fixed scorer, into the names above;
the compensating-error rate and the review items are recomputed from the re-scored files.

## Amendment 5 — 2026-12-25, after results

**What happened.** The final review added up every row of the 2002 tables and found 15 that miss their printed total
(D-17 had listed 11 of them on 2026-12-08 and left them for a re-read). Two blind readers re-read them (`docs/rule-row-totals.md`), and one cell in each row was corrected
(`docs/data-decisions.md` D-41). So the answer key this rule pins, `data/cells/index.jsonl`, has changed.
**Change.** The rule text, the sets and the bars stay as they are. The scores were computed on the file with SHA-256
c57d6552d9f57727a7ca3a753bf2da2872e2a3d4b4e71e4db19b9f31575c17b4, which git history keeps.
The corrected file is 0892693e79d81bfdeae57ca4b3c7548da3902c13ad6078fe6db4b702c3414935.
**Disclosed.** All results had been seen. Three corrected cells were scored in M1: one representative cell (A8, San
Marcos, row 26) and two in a test column (A5, Retalhuleu, rows 2 and 4). Qwen, Claude and the whole-row reader had all read
the corrected value, so each was marked wrong once on the representative set where it was right. One cell moves an error
rate by about 0.04 points, so no verdict would change.
**Re-scored.** No. All candidates keep their published scores, by the plan Hugo approved on 2026-12-24
(`docs/plans/REVIEW-FIXES.md`, decision 3): scoring again after seeing the answers would be weaker evidence.

## Amendment 6 — 2026-12-25, after results

**What happened.** The final review (F22) found that H2 is reported as "not run" while the scorer's output says "miss",
and that no amendment records it. The rule asks for a three-reader vote. Vision OCR failed its decoy gate, so no Vision
round counts and only two readers were left.
**Change.** H2's verdict is "not run". The scorer's "miss" describes a two-reader vote, which the rule did not name; it
stays in `results/extraction/run_result.json` as printed. The bar and the text of H2 stay as they are.
**Disclosed.** Hugo chose this reading after seeing the results. It favours the vote: a strict reader may take the
printed "miss" instead. The first scoring, which counted Vision rounds against the rule, gave "inconclusive"
(Amendment 4). All three are in `docs/results-extraction.md` sections 1 and 6.
**Re-scored.** No. All candidates keep their scores, because this changes a word and no number.

## Amendment 7 — 2026-12-25, after results

**What happened.** A cold audit found that Amendment 6 is wrong on one point. It says the rule did not name a vote of two
readers. Amendment 4 does: when a round does not count, the vote needs two of the counting readings to agree.
**Change.** Under the rule as applied by Amendment 4, H2 is a **miss** (vote minus Claude −17.1 points, −22.6 to −10.6).
Hugo's choice to report it as "not run" stands, because a vote of two readers can never beat the better one and so tests
nothing. Both words are now shown together where the verdict is given. The bar and the text of H2 stay as they are.
**Disclosed.** Hugo chose this reading after seeing the results, and it is kinder to the vote than the rule is.
**Re-scored.** No. All candidates keep their scores, because this changes a word and no number.

## Amendment 8 — 2026-12-26, after results

**What happened.** Six more cells of the 2002 report were corrected (`docs/rule-row-totals.md`, Amendment 1; D-44), so the answer
key this rule pins, `data/cells/index.jsonl`, has changed again.
**Change.** The rule text, the sets and the bars stay as they are. The file goes from SHA-256
0892693e79d81bfdeae57ca4b3c7548da3902c13ad6078fe6db4b702c3414935 (Amendment 5) to
65881e659cb823226699c2d162c76e3cc88ad754cbf8128b72d1126d485d7007.
**Disclosed.** All results had been seen. One corrected cell was scored in M1, in the representative set: C2, Jutiapa, row 15. Qwen, Claude
and the whole-row reader had all read the corrected value. On the new key, with the 15 cells of Amendment 5, Qwen would have
62 of 2,315 wrong, Claude 49 of 2,351 and the whole-row reader 281 of 2,315. H1, H2 and H3 keep their verdicts.
**Re-scored.** No. All candidates keep their published scores, as in Amendment 5.
