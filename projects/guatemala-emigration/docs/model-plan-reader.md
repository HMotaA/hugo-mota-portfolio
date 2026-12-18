# Model plan: M2 reader network for the 2002 report cells (2026-12-18)

Written with the `ds-review` skill before any model is fitted. A cold review and the owner read it, and then
`pre-registration` freezes it in `docs/prereg-reader.md`. Check it with `plan_check.py` (`--draft` until the cold
review and approval exist). Source plans: `docs/plans/EVALS.md` section 2, `docs/plans/BUILD-ORDER.md` M2,
`config/reader.yaml`, `.claude/skills/reader-train/SKILL.md`; the page split and the test sets are M1's
(`docs/prereg-extraction.md`, `data/eval/page_split.json`).

Status: draft. What was already approved: Hugo approved the full-scope plan on 2026-12-15 (`docs/plans/PLAN.md`,
`docs/plans/EVALS.md` section 2, `docs/plans/BUILD-ORDER.md` M2). That plan fixes the model family (a small CRNN with
CTC trained from scratch, under 2 M parameters), the page split and the five bars below; this file adds the data
facts, the why-not ledger and the stress test. Owner sign-off on this file is recorded in section 8.

**The bars (copied from EVALS section 2.2):**

| Bar | Rule | If missed |
|---|---|---|
| R1 | representative-set cell error at most 1.0%, and its upper 95% bound at most 1.5% | the network is not used as a reader in M3 |
| R2 | hard-set exact share at least 50% | reported; the network stays usable if R1 passes |
| R3 | expected calibration error at most 0.02 (15 bins) on test pages after temperature scaling | its confidence is not used to route cells in M3 |
| R4 | adding the network to the vote covers more cells at equal error (within 0.1 point) | reported as "adds nothing measurable" |
| R5 | hard-set error at or below Vision OCR's | reported |

Terms: the **representative set** is 2,500 verified cells drawn by stratum from the 38 test pages; the **hard set** is
209 cells the proof of concept could not verify by sums or found hard (99 from page 89, which exists only as
screenshots), with truth from Hugo's reads (`data/eval/HARD-SET.md`); **`verificado A1`** cells are values confirmed
by two independent readers plus a sum, not by the page's own sum alone; **routing** in M3 means sending a cell to a
person when the readers' confidence or agreement is low.

## 1. Question and estimand
- **Goal type:** predict
- **Estimand:** the share of cells on the 38 M1 test pages of the scanned INE 2002 report whose network reading
  (greedy CTC decode of the 4.4-scale crop, digits and commas, commas then removed) differs from the verified
  published value, over M1's representative set of 2,500 cells; the same share over the 209-cell hard set; and the
  expected calibration error of the network's sequence probability (15 bins) on test pages.
- **Level of the claim:** cell of this one report. Why the data supports that level: every example is one cell crop
  with its own verified label; nothing is claimed about other reports, other scans or other fonts.
- **Known biases of the target, and how they are bounded:**
  - Labels are values verified by the report's own sums (46,158 training cells) or by two readers plus a sum (2,214
    `verificado A1` cells). A sum can hide two errors that cancel; M1 measured that at 0.53% (0.41 to 0.69) of
    representative cells. The no-A1 ablation bounds the A1 part.
  - The representative set holds only verified cells, so it leans toward cells the page OCR already read; the use in
    M3 is mostly cells it could not. The hard set (209 cells, 99 from page 89 screenshots) is the other bound, and
    both numbers are always shown together.
  - Page 89 exists only as screenshots and lies on a test page: no screenshot crop is in training, so hard-set
    page-89 results measure transfer to a different image source.
- **Decision or reader it serves; what answer would change that decision:** M3's reading desk decides whether the
  network is one of its readers. R1 missed (error above 1.0% or upper bound above 1.5%) means it is not used as a
  reader; R3 missed means its confidence is not used for routing.
- **Causal:** no.

## 2. The data's real shape
| Fact | Value | Source |
|---|---|---|
| Independent units | 132 pages (85 train, 9 validation, 38 test); 74,393 boxed verified cells in all, each its own image and label | `data/eval/page_split.json`, `data/cells/index.jsonl` |
| Rows per unit; events per parameter | 48,372 training cells (about 569 per train page), 4,152 validation, 21,869 test; under 2 M parameters for about 200,000 training characters | index count 2026-12-18 |
| Outcome type | a character string over 11 symbols (0-9 and the thousands comma), 1 to 6 digits | index values: 1 digit 6,092, 2: 10,088, 3: 12,136, 4: 14,874, 5: 5,040, 6: 142 (train) |
| Structure (groups, time, space) | cells grouped in pages (same print, tilt and scan quality); table families A to D (train 27,510 / 7,051 / 3,192 / 10,619); no time order | index |
| Inputs measured once per group | page tilt (`tilted_page`), scan quality: seen through the pixels, not as inputs | index |
| Inputs measured after, or changed by, the outcome | none: the only input is the crop's pixels; `estado`, `lectores`, row, column and page are metadata, never inputs | `reader-train` skill |
| Missingness and sentinels | 74 cells have no value (published empty, page 89) and are not trained or scored as values; cells without a box have no crop | index |
| Base rate | M1 readers on the representative set: Qwen 2.8% wrong, Claude 2.2%, Vision OCR under its decoy gate | `docs/results-extraction.md` |

## 3. Candidates
| Algorithm | Role | Five questions (outcome, structure, units, goal, validation) | Try because / skip because |
|---|---|---|---|
| Segment-and-classify SVM digit reader (`extraction/records/ref_digit_reader.py`), retrained on the same train pages | baseline | yes / yes / yes / yes / yes | try because it is the POC's own simple reader: the network must beat a per-digit classifier on the same split |
| Vision OCR, Qwen, Claude from M1 (already scored, not retrained) | check | yes / yes / yes / yes / yes | try because they are the readers the network joins; same sets, same scorer |
| CRNN + CTC, 3 conv blocks (32, 64, 128), 2-layer BiLSTM of 128, under 2 M parameters, greedy decode, trained from scratch (random initial weights from the run's seed; no pretrained weights exist or are used; weights written to `models/reader/` by T-204) | primary | yes / yes / yes / yes / yes | try because CTC reads variable-length digit strings without segmenting, and 48,372 labelled crops of one print are enough for a model this small |

### Why not (algorithms a reader might expect)
| Algorithm | Reason it is not tried |
|---|---|
| Pretrained OCR transformers (TrOCR, Donut) or fine-tuning any pretrained model | the plan forbids model downloads; a large model also cannot be checked for memorised test pages |
| Tesseract | not installed, and installs are Hugo's yes (stop S3); Vision OCR already stands for a page OCR engine |
| Fixed-length classifier (one softmax per digit position) | needs right-alignment and padding rules; CTC handles 1 to 6 digits without them, and the SVM already stands for the per-digit approach |
| Attention decoder (seq2seq) | more parameters and slower for strings of at most 9 symbols; no gain expected over CTC here |
| Ensemble of the three seeds | the skill reports the median seed run; an ensemble would be a fourth model chosen after results |
| Synthetic training data rendered from fonts | the report's typeface is unknown; a rendering gap could teach the wrong shapes |
| Training on validation or test pages, or on hard-set pages | leakage by design (`reader-train` guards) |

## 4. Validation
- **Split (and why it copies the use):** leave-page-out, grouped by page (each page is a group): whole pages are held out, fixed in M1 (rule commit 6e399ed): test = every 5th page with
  verified cells plus every hard-set page; validation = 10% of the rest (seed 20261214); train = the rest. In M3 the
  network reads cells on pages it has seen in training (the unverified cells of train pages too), so a page split is
  the stricter test: no test page's print, tilt or neighbouring cells are seen.
- **Locked test block:** the 38 test pages. Their labels were used by M1 to score other readers, never by the network.
  The training code reads only train and validation pages; a test asserts it. Scoring opens test once per seed, after
  `docs/prereg-reader.md` is pushed.
- **Tuning (nested how):** no search. Settings are fixed in `config/reader.yaml`; early stopping (patience 6, at most
  60 epochs) and the temperature use validation pages only.
- **Metrics:** primary: cell error on the representative set (exact match after removing commas), with a 95%
  page-bootstrap interval (2,000 resamples, seed 20261213) and the Wilson upper bound, the larger one counts (as M1).
  Secondary: hard-set exact share (stratified by page 89), character error rate, error types (a digit dropped at
  the left or right edge counted apart, to catch crops that cut a digit), speed per 1,000 cells; descriptive: error
  on the representative cells where M1's Qwen and Claude disagreed (the harder verified cells), and the share of
  crops whose ink touches the left or right edge. Because a sum can hide two cancelling errors (0.53% in M1), every
  representative miss where the network agrees with both Qwen and Claude against the label is listed apart
  (descriptive); labels are never changed after the network is scored.
  Calibration: ECE with 15 equal-width bins of the sequence probability after temperature scaling, limit 0.02;
  calibration-in-the-large (mean probability against accuracy) reported. Interval coverage: not applicable (no
  interval prediction); confidence is the sequence probability only.
- **Comparison rule (minimum gain, interval method):** bars, not a horse race. R1: error at most 1.0% and upper bound
  at most 1.5%. R4: the vote with the network, compared with M1's vote as scored under prereg Amendment 4 (readers
  under their decoy gate do not vote), at error within 0.1 point, must cover more cells; paired page bootstrap.
  R5: error at or below Vision OCR's on the hard set. The network against the SVM: paired page-bootstrap difference
  in error, reported with its interval; minimum meaningful gain 0.5 percentage point of cell error, and a
  difference whose interval crosses 0.5 point is read as "not detectable".
- **Power (smallest gain detectable with these units):** with 2,500 cells, an observed error of 1.0% has a Wilson
  upper bound of about 1.47%, so R1 can pass only with an observed error near 1.0% or below; an error of 0.5% gives
  about 0.86%. The hard set (209 cells) can tell 50% from 40% only roughly (Wilson half-width about 6.7 points at 50%): R2 is
  read as a point bar with its interval shown.
- **Decision threshold and net benefit (when a prediction feeds a decision):** no decision in M2; M3 sets routing
  thresholds on its own pre-registered rule.
- **If outputs are scored by an LLM judge or hand labels:** no judge; labels are the verified published values in
  `data/cells/index.jsonl` (crops: `data/cells/crops.sha256` 22694ce9e0a1e7b74581414abd13c620b8700586db1bcfe58ebf28119cdbcacc).

## 5. Robustness runs
| Run | What would count as "the finding changed" |
|---|---|
| Three seeds (1, 2, 3); bars read on the median seed | the R1 verdict differs between seeds, or the spread in representative error exceeds 0.1 point (BUILD-ORDER T-204) |
| Training without `verificado A1` cells | the representative error moves by more than 0.3 point |
| Errors by table family (A to D) and by tilted against straight pages | one family or the tilted pages above 3% error while the whole set passes R1 |
| Decoy cells (M1's decoys on test pages), read as ordinary cells | decoy error above twice the representative error |
| Edge-cut check: representative cells whose crop has ink in the outer 2 columns | their error above 3% while the whole set passes R1 |

## 6. Interpretation
- **Words allowed:** "the network read X of Y cells of this report right"; never "reads Guatemalan census tables" in
  general; a passed bar is "met its pre-registered bar", a missed one "did not meet it"; no causal words.
- **Shown beside every headline:** the hard-set number next to the representative number, the SVM baseline and the
  M1 readers on the same cells, intervals, and a 20-crop gallery of misses (T-207).

## 7. Stress test
- **Pre-mortem:** the network passed R1 but in M3 it misread doubtful cells, because the representative set holds
  only cells the page OCR could already read. Guard: the hard set and its page-89 stratum are shown with every number;
  M3 routes on agreement, not on the network alone.
- **Assumptions (verified / not, with source):** train pages share the test pages' print (verified: one report, one
  scan, `extraction/SOURCE.md`); labels are right (verified by sums, with the 0.53% compensating-error rate measured
  in M1); the 4.4-scale crop holds the whole number (verified for the cells M1 readers read, not for every cell:
  edge cuts are part of the augmentation); MPS training is repeatable within 0.1 point across reruns (not verified;
  T-204's acceptance requires two runs of one seed within 0.1 point, and a miss is reported as a run-record deviation
  before any test page is scored).
- **Strongest counter-argument:** a network trained on 85 pages of one report learns that report's print and nothing
  more, so "passed R1" says little. Answer: that is the use; the claim is limited to this report.
- **Edge users and misuse:** cells on page 89 (screenshots) and tilted pages; a reader who takes the representative
  error as the error on unverified cells. The results doc states that the representative error is a lower bound for
  doubtful cells.
- **Kill criterion (dated):** if the median-seed representative error is above 2.0% on 2026-12-21, the network is
  reported as not a reader and M3 goes ahead with Qwen and Claude only.

## 8. Cold review
| Round | Date | Report | Findings fixed | Result |
|---|---|---|---|---|
| 1 | 2026-12-18 | reviews/model-plan-reader-goldfish.md (round 1, gemma-4-26b-a4b) | approval summary and bar table added; trained-from-scratch stated; edge-cut error type and robustness row added | 5 majors, all closed in reviews/model-plan-reader-goldfish-triage.md |
| 2 | 2026-12-18 | reviews/model-plan-reader-goldfish.md | compensating-error misses listed apart | no leak, no unfixed value, no missing why-not; 7 majors closed in the triage file (4 ask for implementation steps, which live in BUILD-ORDER M2 and the briefs) |
| 3 | 2026-12-18 | reviews/model-plan-reader-goldfish.md | none needed | Result PASS: 0 blockers, 7 majors closed as not real with evidence (definitions already present, unverified cells have no truth, build steps live in BUILD-ORDER); no leak, no unfixed value, no missing why-not |

Findings the author rejects, each with the reason: a stratified sample of unverified cells in the test set (rounds 1
and 2): unverified cells have no truth to score against; the hard set, with Hugo's reads, is that sample. Phases,
file lists, steps and a test plan in this file (round 2, readiness lens; quotes not in the document): they live in
`docs/plans/BUILD-ORDER.md` M2 and in each brief's tests.

## Questions for the cold reviewer
1. Does the method estimate the stated estimand, at the stated level, or a nearby one?
2. Does any input carry the outcome (measured after it, changed by it, existing only for one outcome class)?
3. Does the number of independent units support each candidate's capacity and the comparison's power?
4. Does the split copy the use, and could any step see the test block early?
5. Is there an algorithm a reader would expect that is neither tried nor in the "why not" table?
6. Which value is still unfixed and could be chosen after seeing results?
