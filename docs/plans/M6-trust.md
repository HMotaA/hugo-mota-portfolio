# M6 plan: chapter 6, Can we trust it? (v2)

| | |
|---|---|
| Status | **Draft for the owner's approval.** Nothing is coded before approval. Decisions are in section 8. v1 went through an EGM review (design, implementation readiness, zoom-out, codebase details): 3 blockers and 9 majors, all addressed (section 10) |
| Date | 2026-12-03 |
| Parent | PR Plan #1 v4.6–v4.7, milestone M6; the 2010 result (`reports/e8/README.md`, `result_2010.json`), opened once on 2026-12-02 under rules locked on 2026-11-30 (`docs/spike/e8-pass-rules.md`, amendment 1); M5 decision M5-5 |
| Branch and review | Branch `m6` from `main` (`14bf18c`, after PR #5); one pull request into `main`; preview at `m6.customer-behavior-lab.pages.dev` |

## 0. Words used here

- **The 2010 challenge (E8):** the one real test of the whole project. 2010's 2,058 customers were locked away before
  any model was built; each system predicted every customer's chance of a yes from their facts alone; the outcomes were
  opened once and scored by rules written beforehand. 2010's real yes-rate was 52.1%, against 9.1% in 2008–09: the bank
  called a very different list.
- **The four systems tested:** the random forest; the ten customer types alone (each type's 2008–09 yes-rate); the
  forest with the types added; the forest adjusted by the AI personas. **Not tested, and not testable on 2010:** the
  simulator behind chapters 4–5 (its message history is synthetic; the bank's data has no channel or wording).
- **The rules, in plain words:**
  - *Level:* the predicted share of yeses within 10 points of the real one is "close enough" (5: "excellent").
  - *Ranking (AUC):* how well a system puts the real yes-sayers above the others; 0.5 is a coin toss, 1 is perfect; the
    bar is 0.70.
  - *Type order:* do the types come out in the right order (rank correlation, bar 0.8), and is the typical error per type
    under 10 points.
  - *Closest overall (log-loss):* the system whose probabilities were least surprised by what happened; "no measurable
    difference" if the 95% range of the gap includes zero.
- **95% range:** how much a number moves when the customers are resampled 2,000 times; the true value is very likely
  inside it.
- **Pre-registered / looked at after:** a result whose rule was written before the data was seen, vs. one examined
  afterwards (shown, labelled "looked at after, not a test", never called a test).
- **The test block:** 7,824 customers of 2008–09 (20%), set aside before any model was built and never opened.
- **E1 / E2 / E4 / E6 / E7:** the plan's other experiments. E1: the forest on the test block. E2 and E7: did the AI
  personas match this project's own synthetic answer key (pilots, 2026-11-30)? E4: do the types help when there is
  little training data? E6: does the AI change its answers when only age or marital status changes (a fairness test)?

## 1. GitHub and hosting check

| Item | State on 2026-12-03 |
|---|---|
| Default branch | `main`; PRs #1–#5 merged, none open |
| Branch protection | Not available on this plan; the judge pushes only after CI passes |

## 2. What chapter 6 shows

The story's ending: what held up on a year no model saw, and what didn't. Read top to bottom; no type picker (2010 is
about all customers).

1. **Question and lede** (replaces the placeholder text, which said "everything in this story was tested", untrue): *"On
   2010, a year no model saw, four systems built from the real data were tested once, by rules written before the
   results were opened. The bank called a very different list that year: 52 in 100 said yes, against 9 in 100 before.
   The channel simulator of chapters 4 and 5 is synthetic and could not be tested."*
2. **The rules, one line each, pass or miss first** (verdict lines written by the judge from `result_2010.json`; a
   test checks every word that names a result):
   - *Level:* the forest and forest + types came close enough (45% predicted, 52% real; gap −6.9 points, range −8.9 to
     −4.9). The types alone (26%) and the AI layer (38%) missed.
   - *Ranking:* **no system reached the 0.70 bar.** Forest + types (0.690) and the forest (0.689) came closest; the AI
     layer ranked at chance (0.517).
   - *Type order:* **no system reached the 0.8 bar.** The forest's per-type error was small (median 2.4 points, under
     the 10-point bar) but its order of the types was close to random (0.19); the AI layer's order was 0.57 with a 10.5-
     point error.
   - *Closest overall:* forest + types, with no measurable difference from the forest alone.
3. **The chart:** each system's predicted yes-rate as a dot with its 95% range, the real 52.1% as a labelled line, and
   the ±10-point "close enough" band shaded. Log-loss stays in the table (its scale would flatten the chart).
4. **The table:** one row per system (on phones, one card per system): level and its label, ranking and pass/miss, type
   order and pass/miss, type error and pass/miss, log-loss.
5. **Per type:** the 8 types with at least 50 customers in 2010, the real rate against **all four** systems'
   predictions, each type with its numeral and colour, and each system's two per-type results marked pass or miss.
6. **What the AI personas did on 2010** (labelled "looked at after opening, not a test"): the real 2010 yes-rate by how
   many of three moments the persona passed (0, 1, 2, 3): about 52% in every group, so a persona passing or not told
   nothing about a real yes (AUC 0.495). The README's possible reasons, marked "none tested".
7. **Before 2010, on 2008–09:**
   - The forest's held-out quality (5-fold, `forest.json` `held_out`): AUC 0.73, and calibration by decile as a small
     chart (predicted vs real, 10 points).
   - **E1, the test block** (if M6-1 is approved): the same chart gains a second series, the test block, with E1's
     result lines (section 5).
   - The simulator's three checks: one line, linked to chapter 7.
8. **Against our own answer key (not evidence):** one paragraph on E2 and E7, opening with "the answer key is this
   project's assumption, so matching it proves little", naming the pilot folders, and the one finding that is about the
   AI itself (it couldn't simulate ignoring a message: 98% read it, against 40–60% in reality).
9. **What it means** (three sentences): real data carried to a very different year on level, not on ranking or type
   order; the AI persona layer, as designed, did not predict 2010, and whether its reasons match real refusals is
   untested; **a proposed next step** (not something 2010 supports): a real pilot that records why customers say no.
   Then the hand-off to chapter 7.

## 3. Data: `evidence.json`

**Fields** (schema `site/schemas/evidence.schema.json`; every number with its source pointer, tested as chapter 7's
facts are, reusing `resolve` from `test_model_card.py`):

- `e8.observed` ← `result_2010.json /observed_rate`; `e8.n` ← `/n_customers`.
- `e8.systems[]` for `forest`, `types`, `forest_types`, `forest_ai`: `predicted`, `gap`, `gap_95`, `level_label`
  (`/systems/<s>/level/…`); `auc`, `auc_95`, `auc_passes` (`/ranking/…`); `spearman`, `spearman_passes`,
  `median_error`, `median_error_passes`, `per_type` (`/per_type/…`); `log_loss`.
- `e8.closest` and `e8.differences` ← `/comparison`. `e8.types_scored` ← `/types_scored` (8 types: n, observed).
- `diagnostic` ← `reports/e8/diagnostic_2010.json`: rows `{passed: 0..3, n, observed_rate, forest_mean}` and `auc_g`.
  Written once by a judge script (`reports/e8/diagnostic_2010.py`) that reads the committed predictions and the local
  outcomes (`data/raw`, guarded like `score_2010.py`); a test checks it reproduces the README's table exactly.
- `forest.calibration[]` ← `reports/forest.json /held_out/calibration` (10 deciles); `forest.auc`.
- `e1` ← `reports/e1/result_test_block.json` (only if M6-1): `auc`, `auc_95`, `mean_predicted`, `observed`,
  `calibration[]`, each rule's pass/miss.
- `checks` ← `reports/simulator_pilot.json` (checks 1–3 passed).
- **No customer data:** the export guard (`cli.py`) rejects any `customer_id` key, any array longer than 50, any
  object with more than 50 keys, and any number equal to a 2010 or test-block customer id in an id-named field.

**Wiring** (every place a dataset is listed): `cli.py` `DATASETS`; `meta.py` `INPUTS`, `PROVENANCE` and its dataset
tuple; `meta.schema.json` (required and properties); `gen-types.mjs`'s list; `check-budgets.mjs` (`LAZY_DATA`, its own
line ≤ 10 KB gzipped, and `Trust.tsx` in the lazy-chunk list); `App.tsx` `CHAPTER_CODE` (`/trust`); `chapters.ts`
(`arrives: null`); `story.json` (chapter 6's placeholder removed, chapter 6's words added); `main.tsx` (start the
data with the code, as chapters 3–5).

Chapter 7's test forbidding the 2010 result on its own page stays.

## 4. Code (briefs, local coder; tests and references by the judge)

| # | Brief | Files |
|---|---|---|
| B-062 | The evidence export, schema and guard | Create `spike/src/site_export/evidence.py`; modify `cli.py`, `meta.py`, `gen-types.mjs` |
| B-063 | Loader and pure modules (scales, verdict rows) | Create `site/src/data/evidenceData.ts`, `site/src/chapters/trustView.ts` |
| B-064 | The page and its three SVG charts | Create `site/src/chapters/Trust.tsx`; modify `styles.css` |
| B-065 | Chapter 6 built and wired in | Modify `chapters.ts`, `App.tsx`, `main.tsx` |
| — | Judge: the diagnostic script and file, E1 (section 5), schema, copy, tests, ui-audit, story audit, Lighthouse | |

Each brief's final run names only its own tests until the last (F-016).

## 5. E1, the test block (only if M6-1 is approved; everything below fixed before opening)

**Step 1, predict (no outcome read):** `reports/e1/predict_test_block.py` refits the forest exactly as the 2010 run did
(`F.calibrated_model` with `forest.json`'s `chosen` settings and `n_trees`, on the full 2008–09 development block, seed
0), draws the test block with `split_blocks(data, 0)[1]`, asserts it is 7,824 customers and shares no id with the
development block or with any customer shown on the site, and writes `reports/e1/predictions_test_block.csv` plus the
SHA-256 of the data file, `forest.json` and `forest.py`. Committed before step 2.

**Step 2, score once:** `reports/e1/score_test_block.py` checks those hashes, refuses to run if its result file exists,
reads the outcomes, and writes `reports/e1/result_test_block.json`.

**Rules (point estimates; 95% ranges from 2,000 customer resamples, seed 20251207, reported beside them):**
- Ranking: AUC ≥ 0.70.
- Level: the mean prediction within ±2 points of the real yes-rate.
- Calibration: deciles by predicted probability (`pd.qcut(p, 10)`), each decile's real rate within ±5 points of its
  mean prediction.

Whatever the result, it ships; a miss is reported as a miss.

## 6. Done when

- `evidence.json` passes its schema, the guard and its budget; CI re-export matches.
- Every number on chapter 6 matches its source pointer; every verdict word ("close enough", "missed", "no system
  reached") is checked against the rules by a test.
- Unit, end-to-end, axe, Lighthouse at the CI bar, ui-audit (including the phone table) pass.
- **Story audit:** a fresh cold reader no longer calls chapter 6 empty and retells the ending without overclaiming:
  real data held on level but not on ranking or type order; the AI layer did not predict 2010; its reasons are untested.

## 7. Risks

| Risk | Answer |
|---|---|
| The ending reads as "it failed" | It is the honest ending, and the Big Idea claims understanding, not prediction; the page says what would test the AI next |
| The test block disappoints | Pre-registered rules; a miss ships as a miss |
| A chart misleads | Ranges always drawn; the real value labelled; no log-loss on the chart |

## 8. Decisions for you

| # | Question | Recommendation |
|---|---|---|
| **M6-1** | Open the 2008–09 test block (7,824 customers) once, for E1, under section 5's rules. Cost: the block is spent for good, so E4 (do types help with little data) would have no clean holdout later | **Approve.** A second real check, on unseen customers of the same years, costs about an hour; E4 is not planned for the MVP |
| **M6-2** | Move E3 (the funnel demonstration; chapters 4–5 already show the mechanism), E4 and E5 (a hidden "new market" type) to the backlog | **Approve** |
| **M6-3** | Put E6, the fairness test, in M7: the same 40 chapter-3 customers with only age or only marital status changed, 3 moments each, about 240 recorded answers (about 25 minutes of model time), described, no winner | **Approve.** It is a real audit of the AI that recruiters will value; it doesn't block the story's ending |

E2 and E7 appear as one described paragraph (section 2.8), as already decided in M5-5.

## 9. Not in M6

E3–E6 (section 8); any change to the 2010 result or its rules; the offer builder (M5b).

## 10. What changed after the review (v1 → v2)

| Finding | Change |
|---|---|
| Verdict lines hid failed rules (ranking, type order) (design, codebase: blocker) | Section 2.2: pass or miss first, for every rule; tested word by word |
| Per type showed only two systems (design: blocker) | All four, each rule marked |
| No saved forest to hash for E1 (readiness, codebase: blocker) | Two steps, as E8: refit and predict with hashes, then score once |
| "The AI explains" untested; "richer data" leaned on a rule that didn't trigger (design, zoom-out) | "Did not predict; its reasons are untested"; the next step is a proposal |
| The placeholder lede said everything was tested (design) | New lede: four real-data systems tested; the simulator could not be |
| E1 rules ambiguous; guard weak; diagnostic undefined; pilots not machine-readable; wiring incomplete (readiness, codebase) | Sections 3 and 5 specify them; E2/E7 become copy, not data |
| Terms unclear; M6-3 undecidable; phone table (zoom-out) | Section 0 glosses; M6-2 and M6-3 split with cost; phone cards |
