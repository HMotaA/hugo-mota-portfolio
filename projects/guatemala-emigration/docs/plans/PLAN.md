# PLAN: Guatemala emigration, Full scope (source of truth)

Version 2, 13 Dec 2026 (re-based on `feat/guatemala-emigration` at 884ef51 and the studio skills). Scope chosen by Hugo: **Full** (backlog GT-001 to GT-014, `Portafolio-Ideas/Guatemala Data
with AI/backlog/`). Tasks: `BUILD-ORDER.md`. Evaluations: `EVALS.md`. Site: `SITE.md`.

## 1. The story

> An AI system rebuilt Guatemala's 2002 census from a 278-page scan, proved how well it reads, and then asked what
> the numbers say about who left between 2008 and 2018.

The study has Parts 1–2 and Part 3 step 3.1 done and audited; Part 4 is designed. This plan:
1. fixes what a reviewer still finds first (false status line, the open statistics points) and finishes Part 3
   (steps 3.2–3.6) and the plan's gap map;
2. turns the hidden extraction into a measured AI system with Hugo's own trained reader and a routing layer;
3. checks that the study's findings survive plausible misreads;
4. adds a small agent that answers only from published aggregates and cites the printed cell;
5. builds Part 4 with a publication rule;
6. ships one story site in the portfolio's design system.

Non-goals: a general OCR, a public chatbot with a key, any person-level output, time-series forecasting, night
lights, causal ML (all cut in the audit), a new design system, new human labelling.

## 2. What exists (facts this plan relies on, checked 13 Dec 2026)

**Study** (`hugo-mota-portfolio/projects/guatemala-emigration/`, branch `feat/guatemala-emigration` at 884ef51;
`main` is behind it): 331 municipalities on 2002 boundaries; 18 development departments, 4 test departments opened at
step 9; results in `docs/results-part2.md`, `docs/results-prediction.md`, `docs/results-part3-municipios.md`;
20 coder briefs (B-001…B-020) with `briefs/LOG.md`; every R call through `src/rlog.py`; the ds-audit card
`docs/ds-audit-parts1-3.md` with its fix list done and three items open (F1 outside figure, spatial stability refits,
full-covariance GMM); `.gates` run by studio `gate.sh` with `/opt/anaconda3/bin/python3`, `claim_check.py` and three
`interval_check.py` lines; 11 gates pass. Findings after the audit: **urban share is the only association that
holds in every fit**; education's interval reaches 0 on the k = 5 graph; education and border distance fail Holm.
README still says "plan approved, no results yet". No CI for this project.

**Studio** (`HMotaA/portfolio-studio`, local `~/pm-portfolio/studio`): the method this plan follows (`coder-brief`,
`judge-review`, `ds-audit`, `data-audit`, `pre-registration`, `scan-to-verified-table`, `recorded-ai-run`, and the
UI and story skills). PR #12 (`interval_check.py`, boundary-case trap) is open; the project's gates need it (S0).

**Extraction** (`Portafolio-Ideas` branch `feat/emigration-drivers`, `Guatemala Data with AI/tools/ine2002/`):
- INE 2002 report, 278 pages, scan with no text layer; PDF not redistributed (SHA-256 begins `5ecb14a493961466`).
- Municipal long file in the study: **77,123 rows**: 70,567 `verificado` (column sum), 4,824 `verificado A1`
  (two readers + sum), 3 `verificado A4`, 74 `dudoso` (empty), 1,655 `promedio` (averages, derived). 333 rows
  mention Hugo's reading in `estado`.
- Readers: macOS Vision OCR (Swift helpers), Qwen `qwen/qwen4-35b-a3b` in LM Studio (`vision_reader.py`, judged
  module from brief B-007b), Claude's blind eye.
- Existing held-out result: 300 cells, every 5th page: Qwen 298/300, Claude 300/300 (OCR supplied those labels, so
  it cannot be scored there).
- Hugo's hand reads: `records/manual_read/` (23 lines), `manual_read2/` (215 + 2 late), `manual_read3/` D1 (39);
  their keys include 30 decoys and use column indices. 333 `estado` rows mention him: 257 "lectura de Hugo, A2",
  29 "ronda 2, A3", 46 on page 89 (26 A2, 20 A3) and 1 "no cuenta". The hard set is fixed in T-105.
- `method/export_cells.py`: 64×150 right-aligned crops from `muni_raw.json`, `muni_verified.json` and page renders
  `mh/png/`. Those working files are not tracked; T-102 locates or rebuilds them.
- `records/ref_digit_reader.py`: SVM digit reader, about 88.7% exact, not shipped. Prior art for M2.

**Old app** (`Portafolio-Ideas` `Guatemala Data with AI/`, main): Streamlit NL→SQL over microdata. Unsafe to publish
(returns microdata rows; personas narrate real records). Retired in M9; its DuckDB lockdown tests are reused in M6.

**Build setup:** Claude Code (Opus) writes briefs, tests, references and judges; the local Qwen coder writes modules
(`scripts/run_coder.sh`, 900 s limit, ReelSaver guard); the Mac Studio (M1 Ultra, 64 GB) runs 24x7.

## 3. Architecture

```
  INE 2002 scan ──render──▶ page images ──grid──▶ cell boxes ──crop──▶ data/cells/ (crops, index)
                                                                     │
       ┌─────────────────────────────────────────────────────────────┼──────────────────────────┐
       ▼                    ▼                     ▼                  ▼                          ▼
  Vision OCR           Qwen vision          Claude blind       Reader network (M2)     whole-row Qwen baseline
       └──────────── reads (contracts/cell_read) ───────────────────┘
                                   │
                      M1 scorer (src/eval_extraction.py) ──▶ reports/extraction/ + RunResult
                                   │
                      M3 desk: router (confidence ▸ escalate ▸ column sum decides) + explainer (Qwen)
                                   │                                     │
                      M4 error budget: 200 draws over alternative readings ─▶ "holds in X of 200"
                                   │
  study CSVs + results ──▶ src/suppress.py ──▶ published aggregates ──▶ site/public/data/*.json
                                   │                                     │
                      M6 agent (local Qwen, tools only) ──▶ recorded answers (contracts/answer)
  2018 microdata (Mac only) ──DuckDB──▶ M7 Part 4 cells (aggregates) ──▶ bake-off ──▶ suppressed tables
```

### New folders in the project

| Path | What | Tracked |
|---|---|---|
| `extraction/` | Imported method (`method/`), `vision_reader.py`, `records/` from the extraction branch (T-101) | only after S1b = yes |
| `data/work/` | Page renders and working JSON (regenerable) | no |
| `data/cells/` | `index.jsonl` (tracked), `crops/*.png` (not tracked; `crops.sha256` tracked) | partly |
| `data/eval/` | Hard set, representative and column sets, reads per reader (keys live in `~/gtm-private/`) | after S1b |
| `models/reader/` | Trained weights (`.pt`, under 10 MB, tracked with hash), training log | yes |
| `agent/` | Question sets (dev tracked; sealed half in `~/gtm-private/`), recorded answers | partly |
| `src/` | New modules beside the study's (flat, as today) | yes |
| `site/` | The story site (React + Vite + TS), structure copied from Customer Behavior Lab | yes |
| `~/gtm-private/` | Outside the repo: sealed sets, answer keys, hidden references | never |

### Key interfaces (contracts in `contracts/`)

- `cell.schema.json`: one row of `data/cells/index.jsonl` (cell id, table, department, municipality row, variable,
  page, box, value, status, readers, split).
- `cell_read.schema.json`: one reader's answer for one cell (value or null, raw text, confidence, seconds, reader
  version).
- `run_result.schema.json`: one evaluation run's metrics, with prereg commit and split.
- `explanation.schema.json`: the desk's explanation of a disagreement.
- `answer.schema.json`: an "Ask the study" answer (same shape as Remittance Desk's answer contract, with citations
  that can be a table row, a document section or a scan cell).
- `site_table.schema.json`: a published aggregate table with its suppression record.
- `replay.schema.json`: one page's recorded desk run, replayed on the site.

**Cell id:** `"{cuadro}|{departamento}|{fila}|{variable}"`, using the long file's columns, unique across the
municipal file (checked in T-103). Every artefact keys on it.

## 4. Design decisions

### 4.1 M0 setup
- Environment: the study keeps `/opt/anaconda3/bin/python3` and its packages at the versions T-003 records. Packages
  the new work needs and the anaconda Python lacks go into `.venv` (made with `--system-site-packages`), locked with
  hashes, after Hugo's yes (S3). No version is guessed in this plan; T-003 records what the Mac runs.
- `config/paths.yaml` (git-ignored) holds local paths; `make paths` searches a few named roots and never guesses
  between two candidates.
- R tests skip with a reason where `Rscript` is missing; optional Linux CI runs what needs no studio and no R.
- Gates stay as Hugo runs them: studio `gate.sh` over `.gates`.
- GT-002, the items still open after the ds-audit fix list: footnote for baseline (b), the post-hoc MAE-tuned
  boosting run, the minimum detectable effect, and a dated disclosure that the 4 test departments are not clean for
  Part 4. `docs/design-part4.md` is otherwise kept as approved; S4 lets Hugo amend it.

### 4.1b P3 finish Part 3
`docs/design-part3.md` as approved on 9 Dec 2026, from step 3.2: the 2018 audit (shared with Part 4 step 1), the
household rebuild (Part 4 step 2), household types by latent class EM, emigrant cross-tabs, look-alike counts and
the decision-4 label, then plan step 10 (gap map with intervals). It also closes the ds-audit card's three open items.
The `PCH15` remittance share for site chapter 7 is produced here, codes checked in the audit.

### 4.2 M1 evaluated extraction
- Two test sets from existing data; no new human labelling:
  - **Hard set:** Hugo's hand-read cells, decoys excluded (count fixed in T-105). Truth = **his typed answer**; where
    it differs from the published value both are kept and counted. Biased toward hard cells; never an overall rate.
  - **Representative set:** 2,500 cells drawn from `verificado` and `verificado A1` cells on **test pages** only
    (every 5th page with verified cells, as `export_cells.py` defines), stratified by table family (A, B, C, D), digit
    count (1–2, 3, 4, 5+) and page quality (tilted or not, from the method's tilt records). Truth = the column-sum
    value. No derived, A4, page-89 or average cells. A reader is scored only on cells whose accepted value did not
    use its own reading (`lectores`). Seed and strata in `docs/prereg-extraction.md`.
  - **Column sets:** 120 whole columns on test pages and 120 on validation pages, so acceptance by "two readers agree
    and the column check holds" can be measured (and M3's threshold chosen on validation columns).
- Every reader reads both sets **blind from fresh crops**. OCR's score on the representative set is an upper bound
  (OCR supplied most labels); stated in every table.
- A fresh Opus subagent (not the one that read; labelled not independent of the Claude reader) reviews each cell where a reader's answer differs from the truth and decides "reader wrong",
  "truth wrong" or "unreadable". A "truth wrong" verdict is a data finding: logged, and proposed as a dated data
  correction in its own PR.
- The pivot gate in the backlog becomes a **reported finding**: if OCR alone meets the near-perfect bar and the
  other readers add nothing measurable, the story says the readers' value was in the hard cells, not that the
  project changes course.

### 4.3 M2 reader network
- Split by page, never by cell. Test pages = M1's test pages ∪ every page holding a hard-set cell. Validation =
  10% of the remaining pages (seed in prereg). Train = the rest. Stop if fewer than 30,000 training cells.
- Labels: accepted values; `estado` kept so training can weight `verificado A1` cells (default weight 1; ablation in
  the prereg).
- Model: CRNN + CTC, under 2 M parameters, alphabet `0123456789,` (comma = thousands separator), PyTorch on MPS.
- Calibration: temperature scaling on validation pages; confidence = sequence probability.
- Baselines on one scoreboard: SVM digit reader (retrained on the same split), Vision OCR, Qwen, Claude, the
  three-reader vote and the four-reader vote.
- No TrOCR or other downloaded model in this plan (it would need a new yes).

### 4.4 M3 Reading desk (GT-014 option A)
- Order of effort: network → Vision OCR → Qwen → Claude (session). A cell is accepted when two readers agree **and**
  its column sums; above the confidence threshold, the network's read plus the column sum is enough.
- Threshold chosen on the validation column set from a pre-registered grid; reported on the test column set.
- Explainer: local Qwen vision sees the crop and the readings only, returns one cause from a fixed list or
  "unclear". It never decides a value.
- All site interactions replay recorded runs; nothing calls a model from the site.

### 4.5 M4 error budget
- 200 draws; every cell accepted on fewer than three agreeing readers, derived, or "one variant that makes the column
  sum" takes an alternative reading from its records with probability from M1's per-reader error rates; the 74 empty
  cells are imputed within the column-sum constraint. Re-run Part 2 per-theme models and the Part 1 comparison per
  draw (fast path; mgcv on a pre-registered subsample if the timing run says so). The sampler is written out in
  EVALS §5.
- Rule committed before the run: a claim graded "stable" that fails in more than 10% of draws is downgraded.

### 4.6 M5 cards
Data card and model card (`docs/data-card.md`, `docs/model-card.md`), every number linked; the coder note
(`docs/how-the-coder-was-judged.md`, under 400 words, counts computed by script from `briefs/LOG.md`).

### 4.7 M6 Ask the study (GT-006 + GT-014 C)
- Local Qwen with tool calls through LM Studio's local endpoint; three tools only:
  `query_aggregates` (read-only DuckDB over the **published** tables, allow-listed, every result re-checked by
  `suppress.py`), `lookup_study` (results docs, prereg, cards, by section id), `scan_cell` (cell id → crop path,
  page, status, readers).
- Every number in an answer comes from a tool result; a deterministic checker verifies each number against the
  cited source. Refuses person-level, causal and small-cell questions with the reason and the closest honest answer.
- 150 questions written before the agent by a fresh subagent: 75 dev (tracked), 75 sealed (in `~/gtm-private/`,
  hash in prereg).
- The site shows recorded answers only; `make live` runs it on the Mac.

### 4.8 M7 Part 4 (GT-009)
As `docs/design-part4.md` v2 as approved, from step 3 (steps 1–2 are done in P3), with every run it promises
(bounding runs, the `PEI2` > `PEI2_E` sensitivity, the extended schooling model); Hugo's publication rule (S4); suppression at 1,000 person-years and 10 events. Models: mgcv logistic (department random intercept),
scikit-learn HistGradientBoosting, MLPClassifier deep ensemble of 5 seeds, exactly as the design note says (no
LightGBM; PyTorch is not used for Part 4). If they tie, the logistic wins by the §6b rule and the page says so.

### 4.9 M8 site
One story site on the studio's shared design base, with its own art direction picked at Stop S5b (not Customer
Behavior Lab's night and gold). Chapters in
`SITE.md`. Municipal map on 2002 boundaries, from an openly licensed ADM2 source dissolved through the study's
crosswalk; licence recorded; stop if not open.

### 4.10 M9 close
Retire the Streamlit app as a private sketch (one PR in Portafolio-Ideas), root README row "live", final judge pass
by a separate reviewer subagent.

## 5. Decisions already settled (do not reopen)

| Decision | Settled by | Date |
|---|---|---|
| Scope Full (GT-001…GT-014) | Hugo | 13 Dec 2026 |
| Part 3 design and order (3.1–3.6) | Hugo, design-part3 | 9 Dec 2026 |
| Studio skills are the method; gates through `gate.sh` | Hugo, studio | 7–9 Dec 2026 |
| No paid API; Claude reads in sessions; local evals | Hugo | 13 Dec 2026 |
| No new human labelling; his hand reads are the hard set | Hugo | 13 Dec 2026 |
| Own reader network (GT-013) and the AI layer (GT-014, A + C) | Hugo approved; option pick from backlog | 13 Dec 2026 |
| Part 4 model trio and implementation (sklearn + mgcv) | Hugo, design note | 9 Dec 2026 |
| Wording, suppression, test-department lock | Hugo, plan v4 | 8 Dec 2026 |

Open for Hugo: S1b (publish extraction records), S3 (installs), S4 (Part 4 publication rule; keep or amend the
locked test).

## 6. Risks

| Risk | Guard |
|---|---|
| Working files for crops are gone and rebuilt boxes are wrong | T-102 rebuilds from the method's final box sources and runs the box test; wrong boxes excluded; stop over 2% |
| The plan and Hugo's own session drift apart | Start check (HANDOFF §0) reads every commit since 884ef51; one session at a time |
| Studio gate missing on the Mac | S0: PR #12 merged and pulled before any gate run |
| Network learns OCR's blind spots | Hard set is the headline; hard pages excluded from training |
| Compensating errors inside "truth" | Fresh-subagent mismatch review (labelled not independent); planted-pair simulation |
| Leaks through the agent | Tools over published aggregates only; suppression re-check on every result; planted small-cell questions; 0 tolerated |
| Profiling in Part 4 | Publication rule before outcomes; fixed crossings; wording; suppression |
| Mac contention | One heavy job at a time; night window; lock file |
| Calendar | Full ends late January to early February 2027; cut line in HANDOFF section 6 |
| Coder context overflow | Briefs of 4 functions or fewer (F-019) |
