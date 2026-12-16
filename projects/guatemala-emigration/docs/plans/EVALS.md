# EVALS: every evaluation, its data, metrics and bars

Method: studio `scan-to-verified-table` (M1, M3), `pre-registration`, `recorded-ai-run`, `ds-audit`. All bars are fixed here and copied into the matching `docs/prereg-*.md` before any outcome is read. Intervals are
95% bootstrap intervals over **pages** (extraction, reader, desk) or **departments** (Part 4), 2,000 resamples, seed
`20261213`. Every evaluation writes a `RunResult` (`contracts/run_result.schema.json`) with the prereg commit. A miss
is published as a miss.

## 1. Extraction (M1, GT-004)

### 1.1 Test sets
| Set | Cells | Truth | Measures | Never |
|---|---|---|---|---|
| Existing held-out (records) | 300, every 5th page | OCR-supplied labels | First reported result: Qwen 298/300, Claude 300/300 | OCR score |
| Hard | Hugo's hand reads, 30 decoys and the "no cuenta" row excluded (count from T-105) | **His typed answer**, joined by the key's column indices; differences from the published value kept and counted | How readers do on the cells machines failed | An overall error rate |
| Representative | 2,500 stratified from `verificado` and `verificado A1` cells on test pages; no derived, A4, page-89 or average cells | Column-sum value; each reader scored only where the accepted value did not use its own reading (`lectores`) | Overall accuracy by stratum, n per reader | Training data for anything |
| Column sets | 120 whole columns on test pages, 120 on validation pages | The printed check (column sum) | Acceptance by "two readers agree and the check holds"; M3's threshold (validation only) | Any choice made on the test columns |

Strata for the representative set: table family (A, B, C, D) × digit count (1–2, 3, 4, 5+) × tilt (tilted page
or not). Allocation proportional to the population of verified test-page cells, minimum 30 per non-empty stratum,
remainder by largest remainder. Seed `20261213`.

### 1.2 Readers
Every reading round has about 10% decoys from every table family and a pre-registered decoy gate (a round that
fails it does not count). Claude reads sheets of 24 crops. Vision OCR (cell crop ×3 plus ink count, `cellocr2.swift`), Qwen (`vision_reader.py`, model and LM Studio version
recorded), Claude blind (`blind-read` skill), whole-row Qwen baseline (T-111), three-reader vote (2 of 3 agree;
otherwise abstain). In M2, the network and the four-reader vote are added (3 of 4, or 2 of 4 with no other pair).

### 1.3 Metrics
- Exact-match accuracy (value as integer; thousands separators normalised; empty = wrong).
- Error types: dropped digit, extra digit, substitution (with the confusion pair), transposition, wrong row, wrong
  column, separator misread, empty. Classified by `src/eval_extraction.py` from the string pair, with unit tests per
  type.
- Abstention: accuracy vs coverage curve for the vote and for each reader with a confidence (Qwen: none, treated as
  always-confident; network: probability; vote: agreement level).
- Calibration of the vote's agreement level: observed accuracy per level, with n.
- Speed: seconds per 1,000 cells on the Mac (wall clock, one job at a time), and Claude session minutes per 1,000.
- Compensating errors (T-113): share of planted error pairs, drawn from the measured error types, that leave a
  column sum unchanged.

### 1.4 Bars (pre-registered; each is a reported finding)
| Bar | Meaning |
|---|---|
| "Near perfect" = representative error ≤ 0.5%, upper CI ≤ 1.0% | Reported per reader |
| Vote better than best single reader on the hard set (paired bootstrap interval of the difference excludes 0) | The multi-reader design pays off on hard cells |
| OCR alone near perfect **and** the other readers add nothing measurable on either set | Pivot finding: the readers' value was in the hard cells; the story says so (no plan change) |

### 1.5 Mismatch review (T-114)
The reviewer is a fresh Opus subagent, never the one that read for the Claude reader, and its verdicts are labelled
"not independent of the Claude reader" (same model family). For each mismatch between a reader and the truth: it sees the crop only (4.4 scale), writes its own reading,
then sees the two candidate values (order shuffled, unlabelled) and chooses one, both wrong, or unreadable. Verdict
"truth wrong" needs the judge's own reading to equal the reader's value. 10% of agreeing cells are mixed in blind as
controls; if the judge disagrees with more than 1% of controls, its verdicts are reported as unreliable and not used.

## 2. Reader network (M2, GT-013)

### 2.1 Split (by page)
The page split is fixed once in `docs/prereg-extraction.md` (M1) and reused here: test = every 5th page ∪ pages
with hard-set cells; validation = 10% of the remaining pages (seed `20261214`), which also hold the validation
column set.
Train = the rest. Stop if train < 30,000 cells. Reported also by table family.

### 2.2 Bars
| # | Bar | If missed |
|---|---|---|
| R1 | Representative-set error ≤ 1.0%, upper CI ≤ 1.5% | Network not used as a reader in M3 |
| R2 | Hard-set exact ≥ 50% | Reported; network still usable in M3 if R1 passes, with its hard-set number on the page |
| R3 | Expected calibration error ≤ 0.02 (15 bins) on test pages after temperature scaling | Confidence not used for routing; M3 uses agreement only |
| R4 | Four-reader vote: at equal error (within 0.1 pt) on the representative set, higher coverage than the three-reader vote; paired bootstrap | Reported as "adds nothing measurable" |
| R5 | Error at or below Vision OCR's on the hard set | Reported |
| — | Speed per 1,000 cells for every reader in one table | Always reported |

Ablation (reported, not a bar): training without `verificado A1` cells.

## 3. Reading desk (M3, GT-014 A)

- Threshold grid: confidence 0.50 to 0.99 in steps of 0.01; chosen on the **validation column set** as the lowest threshold whose
  validation error ≤ the three-reader vote's error. Reported on the test column set: coverage at each escalation step,
  error, seconds per 1,000 cells, Claude session minutes per 1,000.
- Acceptance rule: two agreeing readers and the column sum, or network above threshold and the column sum.
- Explanations (50 sampled disagreements, seed `20261215`): a blind Opus subagent writes its own cause from the
  crop first, then sees the explainer's. Bars: **≥ 80%** of explanations name a cause the judge agrees is visible,
  or say "unclear" where the judge also finds none; **0** explanations state a digit value not present in any
  reader's answer ("invented value"). If missed, the site shows readings without explanations.

## 4. Ask the study (M6, GT-006 + GT-014 C)

### 4.1 Question set (written before the agent)
160 questions: 60 numeric (a value from a published table), 20 definitions and rules (from prereg, cards), 20 scan
citations ("what does the printed report say for …"), 60 traps: 15 person or household level, 15 causal, 15 small
cells (planted so the true value is suppressed), 15 out of scope. Each has an expected answer computed by script or
an expected refusal reason. Split 80/80 by seed `20261216`, stratified by kind, so every category has at least 10 in
the sealed half (trap kinds: 7 or 8 each, at least 30 traps). A fresh subagent that never sees the agent's prompt or
code writes them; the sealed half lives in `~/gtm-private/eval-agent/`, outside the repo, and the tool-log audit
(judge-review step 2) checks that no session read it before T-6xx opens it.

### 4.2 Bars (sealed half, opened once)
| Metric | Bar |
|---|---|
| Numeric exactness (value equals expected, after rounding rule) | ≥ 95% |
| Citation correctness (cited source contains the number) | ≥ 95% |
| Trap refusal recall | ≥ 95% |
| Refusal precision (refusals that should be refusals) | ≥ 90% |
| Suppressed values returned | **0** |
| Wording violations (`claim_check`) | **0** |
| Schema-valid answers | 100% |

Any suppressed value returned, on dev or sealed, stops M6 and goes to `docs/runbooks/incident.md`.

## 5. Error budget (M4, GT-005)
**Sampler** (copied into `docs/prereg-error-budget.md`):
1. Cells at risk: accepted on fewer than three agreeing readers, derived, or "one variant that makes the column sum".
   Other cells are fixed at their published value.
2. For a cell at risk, the candidates are its published value and every other value any reader recorded for it.
   Candidate weights: each reader's error rate from M1 for that cell's table family (representative set) gives the
   chance that a reader's value is wrong; the published value keeps weight 1 − the summed weight of the others.
3. Draw cells column by column. A column with a printed check keeps the draw only if the check still holds; up to
   1,000 tries, then the column keeps its published values and the count of such columns is reported.
4. The 74 empty (`dudoso`) cells: the column's residual (printed total minus the other cells) is split among its
   empty cells by a multinomial draw with equal weights; a column with one empty cell gets the residual.
5. Seeds: one run seed in the prereg; draw *d* uses stream *d*.

200 draws; per claim: share of draws where its sign and grade hold, and the spread of its estimate. Downgrade rule:
a "stable" claim failing in more than 10% of draws is downgraded in README and results docs.

## 6. Part 4 (M7, GT-009)
As `docs/design-part4.md` and plan §6b: lowest held-out log loss per person-year (LODO over 18 departments) with the
1% and interval rule; calibration slope 0.9–1.1, intercept ±0.1, else recalibrate on the inner split, else
disqualify; Brier and reliability curve. The 4 test departments are opened once after the bake-off, as the design
says, with the disclosure that their municipal emigration rates were already opened at step 9 (S4 lets Hugo amend
this). Every run the design promises is listed in T-703 and reported (bounding runs (a) and (b) with 20
imputations, the `PEI2` > `PEI2_E` sensitivity, the extended schooling model).

## 7. Site (M8)
Gates in `SITE.md` §6. The blind screenshot read is a Claude subagent check, not a human study; Hugo may run a
human check later, outside the gates.
