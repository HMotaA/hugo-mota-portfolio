# BUILD-ORDER: every task, in order (v2, aligned with `feat/guatemala-emigration` at 884ef51)

**Who:** *judge* = you (Claude Code, Opus), *coder* = the local Qwen via a brief, *night* = a heavy job in the night
window (`docs/runbooks/mac.md`), **Hugo** = a Stop. **Stop** = wait for Hugo. Nothing else waits for him.

**Where you start.** This plan picks up Hugo's own Claude Code work; it does not redo it. Before the first task,
run the start check (HANDOFF §0). Any task below whose result already exists on `feat/guatemala-emigration` (a
CHANGELOG entry, a results doc section, a committed report) is marked done in `docs/plans/BUILD-LOG.md` with the
commit that did it, and skipped.

## Rules for every task

1. **Studio skills are the method.** They live in `../../../studio/skills/` (linked into `~/.claude/skills/`). Load
   the one a task names before starting it. Where a project skill in `.claude/skills/` and a studio skill differ, the
   studio skill wins.
   - Code by the local coder: `coder-brief` (tests and a hidden reference first, plants, `dry_run_brief.py` exit 0,
     guarded run) and then `judge-review` (five steps, exact comparison, log, prevention rule).
   - Every model run, before any claim: `ds-audit` (card in `docs/`, `fit_warnings.py`, `interval_check.py`).
   - Every new or changed dataset, before any split or model: `data-audit`.
   - Every comparison and every locked block: `pre-registration`.
   - Every batch of model calls whose output is shown or scored (Qwen reads, explanations, agent answers):
     `recorded-ai-run`.
   - Every table read from the scan: `scan-to-verified-table`.
   - Docs and site text: `story-audit` (`claim_check.py`); site: `ui-design`, then `ui-audit`; before every PR:
     `code-audit`; a plan or reader-facing doc before Hugo sees it: a cold reviewer (EGM plugin or `goldfish-review`).
2. **Brief numbers** continue the project's series: read `briefs/` and take the next free number (B-021 at 884ef51).
   Numeric briefs keep to **4 functions plus `main`** (F-019); other briefs follow `coder-brief`'s size rules.
3. **Tests by the judge, code by the coder.** The judge never writes or patches production code to rescue a brief;
   the coder fixes its own code through a `B-0NNx` fix brief (`judge-review` §5). Infrastructure the coder cannot
   write (`opencode.json` denies `scripts/**`, `config/**`, `.gitignore`, `.gates`, `README.md`, `CHANGELOG.md`,
   `docs/**`, `tests/**`) is written by the judge.
4. **Gates:** a task is done when its acceptance holds **and** `bash ../../../studio/skills/judge-review/scripts/gate.sh`
   exits 0 on a clean tree (it stamps the commit; the `pre-push` hook refuses an unstamped push). Every new results
   doc gets its `interval_check.py` line and its `claim_check.py` file in `.gates` in the same commit.
5. **Numbers in docs** come from a file produced by code in the repo; A2 of `ds-audit`: recompute each headline by a
   second path.
6. **Commits:** one per task, `<milestone> T-NNN: <what>`, ending with
   `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
7. **The 2018 microdata never enters your context.** You never print, `head`, `cat` or open a 2018 row, and never
   read a coder log line that holds one. DuckDB queries you run return counts and aggregates only. Tests use
   synthetic fixtures.
8. **One heavy lane at a time:** the coder and bulk model reads both use LM Studio and the GPU; they never overlap
   (`docs/runbooks/mac.md`). DuckDB and R jobs may run beside either.
9. A task that fails twice: stop (HANDOFF §4).

---

## M0: Setup and the open must-fixes · branch `feat/gtm-m0-setup` (from the head of `feat/guatemala-emigration`)

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-000 | judge | Copy the hand-off package into the project (HANDOFF §1). Add to `.gitignore`: `.venv/`, `data/work/`, `data/cells/crops/`, `logs/`, `run/`. Add deny rules for `contracts/**`, `extraction/**` and `site/schemas/**` to `opencode.json` and a test that reads `opencode.json` and asserts every deny rule CLAUDE.md lists | package files, `.gitignore`, `opencode.json`, `tests/test_opencode_rules.py` | Every target path was new or is an additive edit; PR into `feat/guatemala-emigration` open. **Stop S1: Hugo merges it** |
| T-001 | judge | Baseline: run `gate.sh` as it is and record every line's result and the test count | `docs/plans/BUILD-LOG.md` | All gates pass (needs studio PR #12, Stop S0). Nothing changed |
| T-002 | judge | `scripts/find_paths.py` and `make paths`: resolve the 2002 PDF (SHA-256 prefix `5ecb14a493961466`), the three 2018 CSVs (`PERSONA - BDP.csv`, `HOGAR_BDP.csv`, `MIGRACION_BDP.csv`; first look where `src/dataset.py` and `src/target2018.py` already read them), and the extraction working folder (holds `muni_verified.json`). Search only the roots listed in `config/paths.example.yaml` (`~/pm-portfolio`, `~/Documents`, `~/Downloads`), depth 4, never all of `~`. Write `config/paths.yaml` (git-ignored) | `scripts/find_paths.py`, `config/paths.example.yaml`, `Makefile`, `tests/test_find_paths.py` | Each key resolves to exactly one path with its hash or size. **Stop S2 only if a key finds 0 or 2+ candidates.** A missing working folder is recorded as `extraction_work: null` (T-102 handles it) |
| T-003 | judge | Install list: check which modules the new work needs that `/opt/anaconda3/bin/python3` lacks (import test only, no install); record the versions the study runs on today (Python, numpy, pandas, scikit-learn, scipy, statsmodels, duckdb, R, mgcv); write `requirements-extra.in` (only the missing packages) and `docs/plans/INSTALL.md` from the template below | `requirements-extra.in`, `docs/plans/INSTALL.md` | **Stop S3: Hugo's one yes.** Then: `/opt/anaconda3/bin/python3 -m venv --system-site-packages .venv`; lock the extras with hashes for this Mac (`requirements-extra.lock`); `.venv/bin/pip install --require-hashes -r requirements-extra.lock`; the study's packages stay the anaconda ones at their recorded versions. Switch `.gates` to `.venv/bin/python` only after one full `gate.sh` run gives the same results as T-001 |
| T-004 | judge | R guard for machines without R: `tests/conftest.py` skips tests that need `Rscript` with "Rscript not found; runs on the Mac" | `tests/conftest.py` | Without R: 0 failures, skips named. With R: same as T-001 |
| T-005 | judge | GT-002, the items still open after the ds-audit fix list: footnote baseline (b) (shown "calibrated: yes" with no footnote in `docs/results-prediction.md`), as (a) is footnoted | `docs/results-prediction.md`, `CHANGELOG.md` | Dated entry; no pre-registered number changes; `interval_check` still passes |
| T-006 | coder + judge | GT-002: post-hoc run of model (d) tuned on municipality-weighted MAE, same folds and seeds; `reports/prediccion/posthoc_d_mae.csv`. Every R or fit call goes through `src/rlog.py`; `ds-audit` C1 on its logs | `src/predict_ml_posthoc.py`, `tests/test_predict_ml_posthoc.py` | Rerun gives the same hash; labelled "post hoc, computed after" in the file, the doc and CHANGELOG; never replaces the pre-registered result |
| T-007 | coder + judge | GT-002: minimum detectable effect of the comparison rule by simulation over the 18 folds (1,000 simulations, seed stream from `docs/rule-seeds.md`) | `src/mde.py`, `tests/test_mde.py`, `reports/prediccion/mde.json` | MDE stated beside "no model beat (b)", labelled "computed after" |
| T-008 | judge | GT-002: dated disclosure in `docs/design-part4.md`: the 4 test departments' municipal emigration rates were opened at step 9, so the Part 4 locked test is not clean for the outcome's municipal level. The design itself is not changed (Stop S4 asks Hugo whether to amend) | `docs/design-part4.md`, `docs/data-decisions.md` | Committed and pushed before any Part 4 outcome exists |
| T-009 | judge | GT-001: results-first project README. Findings as the branch has them now (`docs/ds-audit-parts1-3.md`): **urban share is the only association that holds in every fit**; education's interval reaches 0 on the k = 5 graph; education and border distance fail Holm. "Review it in 5 minutes" block; links to every results doc and the ds-audit card. Root README row: "results; site in progress" | `README.md`, `../../README.md` | `claim_check` passes; `interval_check` line added for README if it shows intervals; status agrees in both files |
| T-010 | judge | `Makefile` targets of CLAUDE.md "Commands" (stubs print "not built yet (<milestone>)"); `make check-prereg` diffs the bars in each `docs/prereg-*.md` against `config/*.yaml` | `Makefile`, `tests/test_makefile.py` | `make help` lists them |
| T-011 | judge | Optional CI, Linux: ruff, pytest (R tests skip), checksum checks, schema validation of `contracts/examples` by `src/validate_contracts.py` (judge-written). Studio gates stay local (`gate.sh`) | `.github/workflows/guatemala-emigration.yml`, `src/validate_contracts.py` | Green on the branch, or dropped with a line in BUILD-LOG if Hugo prefers no CI for this project |
| T-012 | judge | M0 PR into `feat/guatemala-emigration` | — | `code-audit`, gates 0; PR body per HANDOFF §7. **Stop S5 (merge), non-blocking** |

### Template for `docs/plans/INSTALL.md` (T-003)

```
# Install list for Hugo's one yes (stop S3)

Approving this list lets Claude Code, on this Mac, in projects/guatemala-emigration only:
1. Create .venv with /opt/anaconda3/bin/python3 (Python <version found>) and --system-site-packages, so the study
   keeps the packages and versions it runs on today (<recorded list>).
2. Install only these packages, with their pinned dependencies, from requirements-extra.lock (hash-checked):
   <only the ones T-003 found missing, from: torch (PyTorch, for the reader network on Apple's GPU), jsonschema,
   pypdfium2, pyyaml, pip-tools, bandit, pip-audit>
3. Record R packages with renv only if renv is already installed; otherwise record versions in INSTALL.md.
4. In site/: npm ci of the site's package-lock.json (the Customer Behavior Lab stack plus d3-geo, d3-scale, d3-shape,
   topojson-client; mapshaper at build time). Playwright's browser: `npx playwright install chromium`.
Nothing else is installed. No model is downloaded. A package not on this list needs a new yes.
Disk: about <n> GB.
```

---

## P3: Finish Part 3 (design-part3 steps 3.2–3.6, plan step 10) · branch `feat/gtm-p3-part3`

Picks up at **step 3.2**, the next step of Hugo's own session. Every step follows `docs/design-part3.md` as approved
on 9 Dec 2026 (rules, seeds `SeedSequence(20261210)` streams 0–5, publication thresholds in its §6). Steps 3.2 and
3.3 are also Part 4 steps 1 and 2: they are built once here and reused in M7. This milestone can start right after
T-001; it does not wait for M0's merge.

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-P301 | judge (`data-audit`) + coder | Step 3.2 / Part 4 step 1: audit of the three 2018 files by aggregate queries only (design-part4 §3 step 1 list), including the `PCH15` remittance codes against the official dictionary, households with no head or two, `PEI2` vs `PEI2_E`, year 9999. Also the ds-audit card's open item **F1 outside figure** (official 2018 totals against the files) | `src/audit2018.py`, `tests/test_audit2018.py`, `reports/data_quality_2018.json`, `docs/data-audit-2018.md` | Only counts and aggregates written; every loss explained (ds-audit B1); F1 verdict on the card |
| T-P302 | coder + judge | Step 3.3 / Part 4 step 2: household rebuild for each year 2008–2018 (design-part4 §3 step 2), bounding run (a) primary | `src/rebuild.py`, `tests/test_rebuild.py` (synthetic 200-household fixture, brute-force count) | Equal to the hidden reference on the full data (compared as aggregates); plants caught, boundary cases per `coder-brief` |
| T-P303 | judge (`pre-registration`) | Household-types rule (design-part3 §3: k rule, starts, stop rule, sensitivity run dropping `PEI2` > `PEI2_E`) committed and pushed before any fit | `docs/rule-household-types.md` | Pushed before T-P304 |
| T-P304 | coder + judge, night | Step 3.4: latent class EM on answer-pattern counts (split into briefs of 4 functions or fewer) | `src/lca.py`, `tests/test_lca.py` (synthetic classes recovered; log-likelihood never falls) | `ds-audit` card rows C2, C3, C5, E2 filled with evidence |
| T-P305a | judge | `src/suppress.py`: household and person-year thresholds, complementary suppression across every published table, with tests that plant recoverable cells | `src/suppress.py`, `tests/test_suppress.py` | Every planted recoverable cell caught |
| T-P305 | coder + judge | Step 3.5: emigrant cross-tabs (cells with ≥ 10 emigrants, design-part3 §6), plus the municipal remittance-receiving share from `PCH15` (site chapter 7) | `src/crosstabs.py`, `src/remittances.py`, tests, `reports/part3/*` | Every published cell meets §6 and passes `suppress.py` |
| T-P306 | coder + judge | Step 3.6: look-alike counts and the decision-4 label (shown only if the expected count is ≥ 50 and the household type has ≥ 1,000 households nationally) | `src/lookalike.py`, tests, `reports/part3/lookalike.csv` | Thresholds tested on and just past their boundaries |
| T-P307 | coder + judge | Plan step 10, gap map: observed vs predicted by the all-themes model, with intervals; only municipalities whose interval excludes 0 are coloured (plan §5 step 10) | `src/gap_map.py`, tests, `reports/gap_map.csv` | Intervals from the model's own uncertainty; `interval_check` line in `.gates` |
| T-P308 | judge, night | The ds-audit card's other open items: spatial stability refits (about 55 processor-hours per graph; night lane, resumable) and the full-covariance GMM check | `reports/espacial_*`, `reports/tipos_municipios/full_cov.csv` | Card rows E1, C5 updated "held / changed" |
| T-P309 | judge | `docs/results-part3-households.md` (3.4–3.6) and the gap-map section; `ds-audit` card for Part 3; cold audit (ds-audit G) | docs, `.gates` | `claim_check` and `interval_check` pass; every flag disclosed beside its number |
| T-P310 | judge | P3 PR into `feat/guatemala-emigration` | — | **Stop S5, non-blocking** |

---

## M1: Evaluated extraction (GT-004) · branch `feat/gtm-m1-extraction`

Skills: `scan-to-verified-table`, `pre-registration`, `recorded-ai-run`; project skills `extraction-eval`,
`blind-read`. **At the start of M1 ask Stop S1b** (publish the extraction records in the public repo?). Until he
answers, everything stays in git-ignored folders and nothing from `extraction/` is committed.

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-101 | judge | After S1b = yes: import from Portafolio-Ideas `feat/emigration-drivers` `tools/ine2002/`: `method/` → `extraction/method/`, `vision_reader.py` → `extraction/vision_reader.py`, `records/` → `extraction/records/`. First commit: files byte-identical, hashes and source commit in `extraction/SOURCE.md`. Second commit: only the test's import path (`tests/test_vision_reader.py`) | `extraction/**`, `tests/test_vision_reader.py`, `data/ine2002/README.md` | First commit's hashes equal the source; second commit's diff is the import line only. S1b = no: copy to `data/work/extraction/` (ignored) instead |
| T-102 | judge + night | Working layout: copy from `extraction_work` if found. If not, rebuild **boxes from the method's final box sources** (per-row tilt `boxes_v2`, `d1_boxes`, `lost_rows_boxes`, the page-89 boxes) and page renders at the method's scales. Then the box test of `scan-to-verified-table` §2.3 on a box-test pool (500 confirmed cells, seeded): the OCR number inside each box equals the confirmed value | `data/work/` (ignored), `reports/extraction/box_test.csv`, `docs/plans/BUILD-LOG.md` | Right / wrong / no number / one row off reported. Cells whose box is wrong are excluded from crops and listed; over 2% wrong: stop and report |
| T-103 | coder + judge | Cell index: one row per municipal count cell (averages excluded), box, `estado`, `lectores`, keyed by cell id; schema-valid | `src/cells.py`, `tests/test_cells.py`, `data/cells/index.jsonl` | 0 duplicate ids; every `verificado*` cell has a box or a listed reason |
| T-104 | coder + judge | Crops: 64×150 right-aligned at scale 2.2 (same rule as `export_cells.py`) and 4.4-scale crops for vision readers; `crops.sha256` | `src/crops.py`, `tests/test_crops.py`, `data/cells/crops/` (ignored) | Equal to `export_cells.py` output on 200 sampled cells where its working files exist; hashes recorded |
| T-105 | judge | Hard set from Hugo's hand reads: his typed answers in `records/manual_read*/` joined to cells by the key's column indices (mapped to variable names in a tested table); decoys (30) excluded; the "no cuenta" row excluded; page-89 cells their own stratum. **Truth = his typed answer**, not the published value; where they differ, both are kept and counted | `src/eval_sets.py`, `tests/test_eval_sets.py`, `data/eval/hard_set.jsonl`, `data/eval/HARD-SET.md` | Count fixed and explained against the 333 `estado` rows; 0 decoys; differences listed |
| T-106 | judge | `docs/prereg-extraction.md` (EVALS §1): page split for all of M1–M3 (test = every 5th page, validation = 10% of the rest by seed, train = the rest); representative set; **column sets**; readers and versions; metrics; bars; decoy gate; review protocol; what a miss means | prereg | **Committed and pushed before T-107** |
| T-107 | judge | Draw with the prereg seed: representative set (2,500 cells, test pages; `verificado` and `verificado A1` only, no derived, A4, page-89 or average cells) and column sets (120 whole columns on test pages, 120 on validation pages); record SHA-256s as amendment "sets drawn, no rule change" | `src/eval_sets.py`, `data/eval/*.jsonl` | Same hashes on a rerun; 0 overlap with the hard set |
| T-108 | night | Vision OCR reads of every set from fresh crops | `data/eval/reads/vision/*.jsonl`, `run.json` | `recorded-ai-run` record; valid `cell_read` rows |
| T-109 | night | Qwen reads via `extraction/vision_reader.py`, resumable; model id, quantisation, LM Studio version recorded | `data/eval/reads/qwen/*.jsonl`, `run.json` | As T-108 |
| T-110 | judge | `src/blind_sheets.py` (sheets of **24 crops**, about 10% decoys from every table family, keys kept outside the repo in `~/gtm-private/keys/`); then Claude blind reads by fresh subagents (`blind-read`); answers hashed before any key is joined; a sheet that fails the decoy gate does not count | `src/blind_sheets.py`, `tests/test_blind_sheets.py`, `data/eval/reads/claude/*.tsv`, `*.sha256` | Every cell read or marked "?"; hashes committed before scoring |
| T-111 | coder + judge, night | Whole-row baseline (Qwen reads the printed row strip and returns all numbers; mapped to columns by position) | `src/row_reader.py`, tests | Valid for ≥ 95% of cells or reported as failed with the reason; at most 2 night windows |
| T-112 | judge | Scorer `src/eval_extraction.py` (EVALS §1). **A reader is scored only on cells whose accepted value did not use its own reading** (from `lectores`); n per reader reported. Column-set acceptance: two readers agree and the printed check holds | `src/eval_extraction.py`, tests, `reports/extraction/*.csv`, `results/extraction/*.json` | Hand-computed unit tests for every metric; rerun identical |
| T-113 | judge | Compensating-error rate by planted pairs drawn from the measured error types | `src/eval_compensating.py`, test | Rate with interval |
| T-114 | judge (fresh subagent) | Mismatch review (EVALS §1.5): a fresh subagent sees the crop, the truth and the reader's answer and says "reader wrong", "truth wrong" or "unreadable". It is labelled **not independent of the Claude reader** (same family). "Truth wrong" never changes data: it is listed for Hugo as a proposed correction PR | `data/eval/judge/*.jsonl` | Each mismatch has a verdict |
| T-115 | judge | `docs/results-extraction.md`; CHANGELOG; cold review | doc, `.gates` | `claim_check`, `interval_check` pass |
| T-116 | judge | M1 PR; first line of its body says what it publishes | — | **Stop S5, non-blocking** |

---

## M2: Reader network (GT-013) · branch `feat/gtm-m2-reader`

Skills: `ds-review` (before the prereg), `pre-registration`, `ds-audit`; project skill `reader-train`.

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-201 | judge | `docs/prereg-reader.md` (EVALS §2) on M1's page split | prereg | Pushed before T-204. Training cells ≥ 30,000, else stop and report |
| T-202 | coder + judge | Dataset by split, `estado` weights, augmentations | `src/reader_data.py`, tests | No page in two splits; no hard, representative or column-set page in train |
| T-203 | coder + judge | CRNN + CTC under 2 M parameters; greedy decode; sequence probability | `src/reader_model.py`, tests | Parameter count asserted; runs on CPU |
| T-204 | coder + judge, night | Training on MPS, fixed seeds, early stop, temperature scaling on validation; card | `src/reader_train.py`, tests | Two seeded runs within 0.1 pt; weights under 10 MB, hash recorded |
| T-205 | judge | SVM baseline retrained on the same split (`extraction/records/ref_digit_reader.py`) | `src/eval_svm_baseline.py` | Scored on every set |
| T-206 | judge | Scoreboard (network, SVM, readers, votes), ECE, speed; `ds-audit` card | `reports/reader/*`, `results/reader/*.json` | Bars evaluated as registered; a miss means the network is not a reader in M3 |
| T-207 | judge | Results section and a 20-crop failure gallery | doc | `claim_check` passes |
| T-208 | judge | M2 PR | — | **Stop S5, non-blocking** |

---

## M3: Reading desk (GT-014 A) · branch `feat/gtm-m3-desk`

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-301 | judge | `docs/prereg-desk.md`: threshold grid, escalation order, acceptance rule (two readers agree and the column check holds, `scan-to-verified-table` §3.2), explanation causes | prereg | Pushed before T-302's results are read |
| T-302 | coder + judge | Router over recorded reads, per threshold: accept / escalate / accept-with-check; coverage, error, seconds | `src/desk_router.py`, tests | Replays recorded runs only |
| T-303 | coder + judge, night | Explainer (Qwen vision: crop + readings → one cause or "unclear"); `recorded-ai-run` | `src/desk_explain.py`, tests | Schema-valid for 100%; invalid = "unclear", counted |
| T-304 | judge (fresh subagent) | Blind check of 50 explanations (seeded) | `data/eval/judge/explanations.jsonl` | EVALS §3 bars |
| T-305 | judge | Threshold chosen on the **validation column set**, reported on the test column set; replays for 2 pages | `reports/desk/*`, `site/public/data/replay/*.json` | Replays schema-valid |
| T-306 | judge | Bonus: the desk on the 8 open columns; a column that now closes is a proposed correction for Hugo | `docs/data-decisions.md` | Reported as a bonus |
| T-307 | judge | M3 PR | — | **Stop S5, non-blocking** |

---

## M4: Error budget (GT-005) · branch `feat/gtm-m4-budget`

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-401 | judge | `docs/prereg-error-budget.md` with the sampler of EVALS §5 written out, the 10% downgrade rule and the timing rule | prereg | Pushed before T-403 |
| T-402 | coder + judge | Draw generator: 200 seeded datasets (ignored files) | `src/budget_draws.py`, tests | Reproducible by hash; every checked column still meets its check |
| T-403 | judge + night | Timing run, then Part 2 per-theme models and the Part 1 comparison per draw, through `rlog.py` | `src/budget_run.py`, `reports/budget/*` | "Holds in X of 200" per claim; `ds-audit` C1 on the logs |
| T-404 | judge | Lines under each finding; CHANGELOG | docs | `claim_check` passes |
| T-405 | judge | M4 PR | — | **Stop S5, non-blocking** |

---

## M5: Cards and coder note (GT-011, GT-010) · branch `feat/gtm-m5-cards`

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-501 | judge | Data card | `docs/data-card.md` | Every number linked; biases listed |
| T-502 | judge | Model card: Parts 1–3 models, reader network, desk (M3), agent (M6), Part 4 (M7) | `docs/model-card.md` | Role per model (pre-registered, sensitivity, post hoc) |
| T-503 | coder + judge | Counts from `briefs/LOG.md` | `src/log_stats.py`, tests | Match a hand count on 5 entries |
| T-504 | judge | `docs/how-the-coder-was-judged.md`, under 400 words, naming the studio skills used | doc | Word count checked by script |
| T-505 | judge | M5 PR | — | **Stop S5, non-blocking** |

---

## M6: Ask the study (GT-006 + GT-014 C) · branch `feat/gtm-m6-ask`

Skills: `recorded-ai-run`, `pre-registration`; project skills `agent-eval`, `suppression-check`.
(`src/suppress.py` was written in P3, T-P305a.)

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-601 | judge | Extend `suppress.py` tests to every table the agent can reach | `tests/test_suppress.py` | Every planted recoverable cell caught |
| T-602 | coder + judge | Published aggregates DB from published tables only | `src/publish_aggregates.py`, tests | No table outside the allow-list; 0 suppressed values |
| T-603 | judge | 160 questions with scripted answers, **written by a fresh subagent that never sees the agent's prompts**; 80 dev / 80 sealed by seed; at least 10 per category (EVALS §4); sealed half to `~/gtm-private/eval-agent/` (outside the repo), hash in the prereg | `agent/questions_dev.jsonl`, `src/agent_questions.py` | Mix per EVALS §4 |
| T-604 | judge | `docs/prereg-agent.md` | prereg | Pushed before the first dev run |
| T-605 | coder + judge | Tools `query_aggregates`, `lookup_study`, `scan_cell`; port the old app's DuckDB lockdown tests | `src/agent_tools.py`, tests | Lockdown tests pass; every result through `suppress.py` |
| T-606 | coder + judge | Agent loop over the local LM Studio endpoint; `answer` JSON; number checker (judge) | `src/agent_loop.py`, `src/agent_check.py`, tests | 100% schema-valid on dev |
| T-607 | judge | Dev iterations (prompt and tool text only; bars fixed), at most 5 | `results/agent/dev-*.json` | Each logged |
| T-608 | judge | `make open-agent-sealed`, once | `results/agent/sealed.json` | Run once; pass or miss reported |
| T-609 | judge | 12 recorded showcase answers for the site | `agent/recorded/*.json` | Schema-valid; numbers re-checked |
| T-610 | judge | M6 PR | — | **Stop S5, non-blocking** |

---

## M7: Part 4 (GT-009) · branch `feat/gtm-m7-part4`

Follows `docs/design-part4.md` v2 **as approved** (leave one development department out; the 4 test departments
opened once after; scikit-learn HGB + MLP ensemble + mgcv; year as a category; PCA as design-part3 §2 fits it).
Steps 1–2 were done in P3. **Ask Stop S4 at the start of M4** so the answer is in by T-704.

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-701 | coder + judge | Step 3: person-year risk set and cells in DuckDB (aggregates only) | `src/part4_cells.py`, tests on synthetic households | Equal to a brute-force count on the fixture and to the reference on the full data (aggregates) |
| T-702 | judge | Step 4 timing run | `docs/plans/BUILD-LOG.md` | Decision recorded |
| T-703 | judge | E1 list: grep design-part4 and the plan for every run promised (bounding runs (a) and (b) with 20 imputations, the `PEI2` > `PEI2_E` sensitivity, the extended schooling model, others found) | `docs/plans/part4-runs.md` | Every hit listed with its output file |
| T-704 | judge | `docs/prereg-part4.md` (design-part4 step 5) with Hugo's S4 answers. **If S4 is unanswered, stop here** | prereg | Pushed before T-705 |
| T-705 | coder + judge, night | Step 6 bake-off and every run on the T-703 list | `src/part4_bakeoff.py`, `src/part4_models.R`, tests | Winner by the §6b rule; `ds-audit` card |
| T-706 | judge | Open the 4 test departments once (`make open-part4-test`) | `results/part4/test.json` | Run once; the T-008 disclosure beside it |
| T-707 | coder + judge | Step 7 outputs through `suppress.py` | `src/part4_outputs.py`, `reports/part4/*` | 0 cells under thresholds; titles say "still abroad in 2018" |
| T-708 | judge | `docs/results-part4.md`; model card section | docs, `.gates` | `claim_check`, `interval_check` |
| T-709 | judge | M7 PR | — | **Stop S5, non-blocking** |

---

## M8: Site (GT-007, GT-008) · branch `feat/gtm-m8-site`

Skills: `ui-design` (DESIGN.md first), `ui-audit`, `story-audit`; project skills `site-chapter`,
`suppression-check`. Spec: `SITE.md`. Previews deploy from `main` only.

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-801 | judge | Boundaries with an open licence (geoBoundaries gbOpen first); licence in `data/geo/LICENSES.md`; none found: stop and report | `data/geo/` | Licence and hash recorded |
| T-802 | coder + judge | Dissolve to 331 municipalities on 2002 boundaries via `data/crosswalk`; TopoJSON under 400 KB | `src/geo_dissolve.py`, `site/public/geo/muni2002.topo.json` | 331 features; centroids within 5 km of `geo_2002.csv` for ≥ 95% |
| T-803a | judge | `ui-design`: UX first (first screen, reading order), then three art directions on the studio's shared base, each with its own accent, OKLCH tokens in light and dark, shown on the first screen and the gap map | `site/design/directions.md` | **Stop S5b: Hugo picks one** (T-801, T-802, T-804 do not wait) |
| T-803 | judge | Site scaffold from Customer Behavior Lab's structure (not its tokens); `site/design/DESIGN.md` from the picked direction | `site/**` | `npm run check`, e2e, axe green on an empty chapter list |
| T-804 | coder + judge | `make site-data` from committed reports through `suppress.py`, schema-valid | `src/site_export.py`, tests | Fresh export leaves `git diff --exit-code site/public/data` clean |
| T-805 … T-813 | coder (one brief per component) + judge | Chapters 1–9 per SITE.md | `site/src/chapters/*` | Each chapter's acceptance |
| T-814 | judge | `ui-audit` (all scripts), axe, Lighthouse, 4 widths, reduced motion, `story-audit` with a cold reader | `site/audit/*` | All pass |
| T-815 | Hugo | **Stop S6:** connect Cloudflare Pages once (production branch `main`) | — | Preview works after the first merge to `main` |
| T-816 | judge | M8 PR | — | **Stop S5** |

---

## M9: Close (GT-012, final review) · branch `feat/gtm-m9-close`

| Task | Who | What | Files | Acceptance |
|---|---|---|---|---|
| T-901 | judge | In Portafolio-Ideas, branch `chore/retire-guatemala-app`: `Guatemala Data with AI/README.md` (create it if missing) marks the app a private sketch superseded by the study; personas relabelled or the panel removed; PR | Portafolio-Ideas files | PR open; no public link to the app |
| T-902 | judge | Root README row "live" with the site link | READMEs | `claim_check` |
| T-903 | judge (fresh subagent) | Final review of the whole project with `judge-review`, `ds-audit` G and `story-audit` | `docs/plans/FINAL-REVIEW.md` | Every finding fixed or answered |
| T-904 | judge | CHANGELOG summary; backlog statuses set to `done` in the T-901 PR | — | — |
| T-905 | judge | M9 PR | — | **Stop S5** |
