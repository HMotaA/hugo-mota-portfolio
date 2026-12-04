# M4 plan: the decision engine in the browser (v2)

| | |
|---|---|
| Status | **Approved by the user on 2026-12-02 (M4-1 to M4-5, as recommended).** v1 went through an EGM review (design, implementation readiness, zoom-out, comprehension, codebase details): 4 blockers, 13 majors and 12 minors, all addressed below (section 12) |
| Date | 2026-12-02 |
| Parent | PR Plan #1 v4.6–v4.7 (`docs/plans/PR-001-v4.5-functional-mvp.md`): milestone M4, fix B1 (parity), "Budgets early"; the 7-chapter story of v4.7 (v4.6's chapters 3 and 6 are now chapters 4 and 7) |
| Branch and review | Branch `m4`, rebased on `main` after PR #2 (`m3-closeout`) merges; one pull request into `main` for the owner; Cloudflare preview at `m4.customer-behavior-lab.pages.dev` |

## 0. Words used here

- **Decision A:** *how* to contact a type (channel, timing, clarity, lock-in, rate), learned from the **synthetic** message history.
- **The engine:** M1's Python code, `spike/src/simulator/engine.py` and `cells.py`.
- **Cell:** one combination of keys for one rate. There are three rates, each estimated per type:
  - **R**, the open rate;
  - **B**, the call-back yes-rate (for people who never opened);
  - **S**, the yes-rate once opened.
- **Posterior:** each cell's Beta(α, β), estimated from the weighted synthetic history.
- **A future:** one draw of every cell. In it, acceptance is `A = R·S + (1 − R)·B` for every offer.
- **Offer:** timing × clarity × lock-in × rate (16 combinations), sent on one of 4 channels.
- **Thin cell:** a cell with fewer than `THIN_N` = 100 weighted messages behind it. It gets extra logit-scale noise, at least `THIN_FLOOR_SD` = 0.5 / 1.645.
- **`sigma_model`:** the model-error noise added to every cell on the logit scale. It is 0.035250 (M1's check 1, `reports/simulator_pilot.json`).
- **`p_within`:** the share of futures in which an option is within δ = 1 percentage point (0.01) of that future's best option.
- **Label:** Robust if `p_within` ≥ 0.8; Leaning if 0.5 ≤ `p_within` < 0.8; Depends on assumptions otherwise.
- **Equivalent:** another option with `p_within` ≥ 0.8.
- **Parity:** the browser engine gives the same answers as the Python one, checked in the two parts of section 5.

## 1. GitHub and hosting check (done before writing; the rule from 2026-12-02)

| Item | State on 2026-12-02 |
|---|---|
| Default branch | `main` (PR #1 merged, `faa4e89`) |
| Open PRs | #2 `m3-closeout` (speed meter `?fps`, favicon), waiting for the owner. **M4 starts after it merges** (`?bench` reuses its pattern) |
| Cloudflare | Production from `main`; a preview per branch |
| Branch protection | Not available (private repo, free plan); "push only green" is kept by the judge |

## 2. What M4 delivers (following the storyboard)

| Chapter | In M4 | Later |
|---|---|---|
| 4. Why they say yes or no | **The rivers:** for the chosen type, out of 100 contacted on each channel with the story's example offer, how many open and how many say yes (two segments: yes after opening, and yes by call-back) | The AI personas' answers and the rejection map (M5) |
| 5. Try it | **The 200 futures** for the chosen type and the example offer: per channel, 200 dots (one per future), the median, `p_within`, the leading channel and its label, and a **Run again** button that draws 200 new futures | Offer builder, "edit any range" (user belief), decision B (M5) |
| 7. How it's built | **Data and model card:** layers (real, synthetic, AI), sources, the ML protocol, limits. Text written by the judge; every number cites its source file | — |

The **example offer** is the story's "Plain 3-month offer at 2%, sent after payday": timing `after_payday`, clarity `plain`, lock-in 3, rate 2.0. M4 has **no offer picker**; the offer builder is M5.

Chapters 4 and 5 carry the **Synthetic** badge in the heading, and the lede says the numbers "show the method, not real behaviour". Chapter 7 links to the E8 result as "chapter 6, coming", so it never shows the AI-layer result without chapter 6's framing.

`chapters.ts` changes: chapters 4, 5 and 7 become built (arrives `null`), chapter 5's placeholder goes, and decision B stays labelled for M5 in the chapter 5 lede.

## 3. What the page shows, defined

All computations are on one type t (engine index `t = type_id − 1`) and the example offer o.

| Output | Formula |
|---|---|
| Rivers: opened, per channel c | `100 · mean_s R[s, t, c, τ]` over the 200 futures, rounded with `toFixed(1)` |
| Rivers: yes after opening | `100 · mean_s (R·S)[s, t, c, τ, k, l, r]` |
| Rivers: yes by call-back | `100 · mean_s ((1 − R)·B)[s, t, c]` |
| Fan: one future's value, per channel | `A[s, t, c, o]`, in percent |
| Fan: median per channel | median over the 200 futures |
| Fan: `p_within` per channel | share of futures with `max_c' A[s, t, c', o] − A[s, t, c, o] ≤ 0.01 + 1e-12` |
| Fan: leading channel | **the highest mean `A` over futures** (Python's rule; the preview's "highest `p_within`" is dropped); ties go to the first index |
| Fan: label | from the leading channel's `p_within`, with the thresholds in section 0 |
| Fan: equivalents | other channels with `p_within` ≥ 0.8 |
| Verdict sentence | "`<Channel>` leads for `<type>`: within 1 point of the best in `<p>`% of 200 futures (`<Label>`)", plus ", as good: `<channels>`" when there are equivalents |

**Fan layout:**
- x is `A` in percent, on a linear axis from 0 to the ceiling of the largest value plus 1.
- Each channel is one row. A future keeps its place, with fixed jitter `((i·9301 + 49297) mod 233280)/233280 − 0.5` across 55% of the row height (as in the preview).
- The ellipse surrounds the leading channel's middle 80% of futures (10th to 90th percentile).
- **Reduced motion:** the end state, with no animation.
- **Table alternative:** channel, median, `p_within`, label.
- Channels are **displayed** in the story's order (app, SMS, email, call). The engine's order is alphabetical (app, call, email, sms); the code keeps the two apart.

**Run again:**
- The draws don't depend on the offer, so the page draws once per seed.
- "Run again" picks a new seed and writes it to the URL (`?seed=`), so a shared link shows the same futures.
- Picking a type re-slices the same draws without drawing again.

## 4. Data: `site-data/v1` gains `engine.json`

The judge writes `engine.schema.json` and the `meta` schema change before any brief.

| Field | Content | Source |
|---|---|---|
| `levels` | Python's sorted order: channel [app, call, email, sms], timing [after_payday, before_payday], clarity [jargon, plain], lock-in [3, 12], rate [2.0, 3.0] | Synthetic |
| `cells.R` | `alpha`, `beta`, `n_w`: flat row-major arrays, type × channel × timing (80) | Synthetic |
| `cells.B` | the same, type × channel (40) | Synthetic |
| `cells.S` | the same, type × channel × timing × clarity × lock-in × rate (640) | Synthetic |
| `constants` | N = 200; seed; δ = 0.01; thresholds 0.8 and 0.5; `THIN_N` = 100; `THIN_FLOOR_SD` = 0.5/1.645; clip 1e-9; tie epsilon 1e-12; `sigma_model` | Illustrative (method choices); `sigma_model` cites `reports/simulator_pilot.json` and its SHA-256 |
| `example_offer` | after_payday, plain, 3, 2.0 | Illustrative |

- Floats are stored unrounded. The export imports `cell_tables` and `posterior_arrays` from the engine and never re-derives them, and it doesn't import the generator.
- A contract test checks that the browser's posterior mean α/(α+β) for named keys equals Python's.
- `engine.json` loads only with chapters 4 and 5, through a lazy `loadEngineData()`, not the home page's `loadSiteData()`.
- Its budget is separate from chapters 1–2's data.

## 5. Parity (an amendment to B1, approved 2026-11-30)

**(a) Maths, exact.** The judge writes `site/fixtures/engine-parity.json`, with N = 20 futures:
- the raw Beta draws `p` and the standard normals `z` for every cell;
- the noised cells, `A` for every offer, and the fan outputs for every type × offer × channel (`p_within`, mean, leader, label, equivalents);
- M1's four decision summaries (channel, timing, clarity, lock-in) with the offer left free, tested though not shown.

The browser engine starts from the same `p` and `z`. Every number must agree within 1e-9, and leaders, labels and equivalents must be identical.
- The fixture includes thin and thick cells.
- It includes forced near-ties placed at least 1e-6 from equality, from δ and from both thresholds, so all three labels are exercised. (M1's real calls are all Robust.)
- Rules: the first index wins; `within = top − v ≤ δ + 1e-12`; `p_within = count / N`.
- CI regenerates the fixture and fails on any difference. The fixture records numpy's version.

**(b) Randomness, statistical.** The judge commits `site/fixtures/engine-reference.json`: Python run with K = 50 seeds, N = 200, the real cells and `sigma_model`. It holds, per type × offer × channel:
- the mean and the 10th and 90th percentiles of `A`;
- the distribution of `p_within`;
- how often each label and each leader came up.

The browser runs K = 50 seeds with its own generator. Passing means:
- **Distribution** (mean, 10th and 90th percentiles of `A`, and `p_within`, per type × offer × channel): no
  systematic shift (the average z-score over all 640 cells within ±0.25), no cell beyond 6 standard errors, and at
  most 0.5% of cells beyond 5. *Amended 2026-12-02 during the work:* the plan said "within 4 standard errors" per
  cell, but Python against itself (other seeds) reaches z = 4.4 over 640 correlated cells, so 4 per cell fails by
  chance. A wrong sampler shows as a shift across many cells, and a test proves a 1% shift is caught.
- **Leader:** the browser's leading channel is one Python led with in some seed, or one whose Python mean is within
  δ of the best (practically tied by the engine's own definition).
- **Label:** must match only where Python's label was the same in at least 95% of seeds (stable); the borderline
  calls are listed in the reference and excluded.

**Samplers:**
- mulberry32 moves from `galaxy/geometry.ts` to a shared module. Uniforms are mapped to (0, 1) so no log(0).
- Normal by Box–Muller, with no cached second value.
- Gamma by Marsaglia–Tsang, with the α < 1 boost drawing its uniform after the main draw.
- Beta = X/(X + Y), with a guard for 0/0.
- Draw order: all Betas of R, then of B, then of S (cell order as in the layout), then all normals in the same order.
- The sampler test passes when, for (α, β) = (0.05, 2), (0.3, 2), (1, 1), (6.5, 43), (3000, 2000) and (1e9, 1e9), |mean − exact| ≤ 4 standard errors and the variance is within 5%, over 100,000 draws.

## 6. Done when

1. CI is green on the PR, including the new tests.
2. Parity (a) passes exactly and parity (b) passes statistically (section 5).
3. Chapters 4, 5 and 7 open from cold links, with 0 serious or critical axe issues, the Synthetic badges, and their table alternatives.
4. `?type=` and `?seed=` survive a reload and a shared link; Run again changes `?seed=` and redraws.
5. **Speed:**
   - A reseed (200 futures, all cells, about 152,000 Beta and 152,000 normal draws) takes:
     - in CI (Node): a median of 5 runs after 2 warm-ups, ≤ 150 ms;
     - on the owner's iPhone, at `?bench` on the preview: a median of 10 warm runs, ≤ 300 ms.
   - Results go in `reports/m4/perf.md` with the device named.
6. First-load budget unchanged (≤ 200 KB gzipped). The engine and chapters 4–5 load lazily; `engine.json` ≤ 60 KB gzipped.

## 7. Briefs

Every brief:
- the full suite runs on the reference **in the repo** before the brief (F-009, `briefs/LOG.md`);
- every brief ends with "re-run all checks after your last edit" (F-010, `studio/skills/coder-brief`);
- at most 2 new files and about 150 lines.

| # | Brief | Mode | Coder writes | Acceptance |
|---|---|---|---|---|
| B-031 | Engine export | Spec | `site_export/engine.py`: cells → `engine.json` (imports the engine) | Identical to the reference; schema-valid |
| B-032 | Export wiring | Exact | `cli.py` DATASETS, `meta.py` inputs and provenance | Freshness test; meta valid |
| B-033 | Samplers | Spec, pseudocode | `site/src/engine/random.ts` (with the shared mulberry32) | Sampler moment tests |
| B-034 | Cell noise | Spec, pseudocode | `noise.ts`: clip, logit, thin-cell sd, `+ sd·z`, inverse logit | Parity (a) transform rows to 1e-9 |
| B-035 | Acceptance and slices | Spec, strides as pseudocode | `acceptance.ts`: A for every offer; slice (t, o) | Parity (a) `A` to 1e-9 |
| B-036 | Summaries | Spec | `summary.ts`: `p_within`, leader, label, equivalents; M1's four decisions | Parity (a) exact |
| B-037 | Run | Spec | `run.ts`: draw in order, noise, acceptance, cached by seed | Parity (b); CI timing |
| B-038 | Engine data loading | Spec | `loadEngineData()`, lazy routes for chapters 4, 5, 7 | Entry chunk unchanged; vitest |
| B-039 | Rivers maths and chart | Spec + exact CSS | rivers from the run's means; two-segment bars; table | DOM tests |
| B-040 | Fan maths | Spec | positions, jitter, medians, ellipse (10th–90th) | vitest vs reference |
| B-041 | Fan chart | Exact (canvas drawing ported from the preview) | the canvas and reduced-motion end state | e2e + screenshots |
| B-042 | Chapters 4 and 5 pages | Spec | the two pages, verdict template, Run again with `?seed=` | DOM tests, e2e |
| B-043 | Chapter 7 page | Exact (text by the judge in `model-card.json`) | the page rendering the card | DOM tests, axe |

**Judge-written gates** (never coder briefs):
- the `engine.json` schema and `meta` schema change;
- both parity fixtures and their generators;
- the sampler, parity and timing tests;
- the `?bench` page check;
- the budget script split;
- the e2e tests for chapters 4, 5 and 7;
- the chapter 7 text.

## 8. Decisions for you

| # | Question | Recommendation |
|---|---|---|
| **M4-1** | Follow the storyboard: chapter 4 = rivers, chapter 5 = the 200 futures at the example offer, **no offer picker** (offer builder, user belief and decision B in M5) | **Approve** |
| **M4-2** | Build chapter 7 now, with judge-written text, so v0.1 can go public with chapters 1, 4 and 7 | **Approve** |
| **M4-3** | Keep the **live engine** in M4 (the approved v4.5 product: "live engine in the browser, parity-tested") rather than precomputing all 160 fans in Python | **Approve**: precomputing would be simpler for M4, but M5's user-belief edits need the live engine anyway, and the parity work is the same either way |
| **M4-4** | **Change to an approved item:** no Web Worker unless the phone misses 300 ms (v4.6 said "in a Web Worker") | **Approve**: about 152,000 draws; measured on the phone before deciding |
| **M4-5** | **Amend B1:** parity (b) becomes the multi-seed statistical check in section 5 (the approved "same winners and labels, ±0.05" can fail by chance near thresholds and passes trivially on all-Robust calls) | **Approve** |

## 9. Risks

| Risk | Mitigation |
|---|---|
| A Beta sampler wrong for small α | Moment tests including α = 0.05; the distribution check in parity (b) |
| Labels flip near a threshold on Run again | The page shows `p_within` beside the label; the URL keeps the seed; the borderline types are known from the reference |
| A synthetic result read as real | Synthetic badge in the headings; "the method, not real behaviour"; no money figures |
| numpy's random stream changes across versions | Fixtures record numpy's version; CI regenerates and diffs them |
| The coder on numeric loops over flat arrays (F-007's failure mode) | Strides and loops given as pseudocode; parity (a) catches any slip to 1e-9 |
| The coder writes charts (v4.6 said Claude writes render shells) | Follows M3's practice: chart drawing is an exact-code brief ported from the preview |

## 10. Not in M4

- The offer builder, "edit any range" and decision B (M5).
- The AI answers and the rejection map (M5).
- Chapter 6 (M6).
- A Web Worker (only if the phone misses its budget).

## 11. Numbering note

This plan uses the 7-chapter story (v4.7). v4.6's "v0.1 = chapters 1, 3 and 6" is chapters **1, 4 and 7** here.

## 12. What changed after the review

| Finding | Change |
|---|---|
| Parity tested numbers the page never shows | The fan's outputs are defined (section 3) and are in both parity checks; M1's four decisions are tested but not shown |
| `sigma_model`, thin-cell rule, no reference run | Constants exported with their source; a named multi-seed Python reference |
| Parity (b) a formality or a lottery | Multi-seed, standard-error tolerances, leader-or-equivalent, stable labels only, a distribution check (an amendment to B1, M4-5) |
| `engine.json` undefined; coder writing schemas | Layout table, orders, `type_id` mapping; judge writes the schemas; the lists of files to edit are named |
| Fan in the wrong chapter; offer picker as new scope | Storyboard followed (M4-1); picker cut |
| Simpler path not weighed | Raised as M4-3 |
| Parity (a) skipped the noise step; no tie rules | Raw `p` and `z` stored; N = 20; tie rules; near-ties at least 1e-6 apart |
| Coder writing its own gates | Gates listed as judge work |
| Briefs too big; missing columns | 13 briefs with Mode, Files and Acceptance; pseudocode for strides |
| Samplers and draw order unpinned | Pinned in section 5, with named test cases |
| "Done when" untestable; Web Worker reversal unflagged | Numbered criteria, named phone and statistic, CI median; M4-4 flagged as a change |
| "Why", verdict and ellipse undefined | Verdict template; ellipse = 10th–90th percentile; "why" dropped from M4 |
| Units and outputs undefined | Section 0 and the table in section 3 |
| "Reruns live" undefined | Draw once per seed; Run again reseeds into the URL |
| Rivers formula ambiguous | Means over the run's futures; two segments; `toFixed(1)` |
| Chapter 7 without content | Judge-written `model-card.json`; links to chapter 6 for E8 |
| URL, accessibility, fixture freshness | `?seed=` and `?type=`; table alternative and reduced motion; CI regenerates fixtures |
| Minors | Shared mulberry32; separate budgets; sampler pitfalls; preview data not used as a reference; `chapters.ts` updates; PR #2 first; numbering note; "offer" defined; references named |

## 13. Status (2026-12-02, night)

| Done when | State |
|---|---|
| 1. CI green on the PR | Green on every push to `m4` since `ca100e9` (F-012); the PR's own run is linked there |
| 2. Parity (a) exact, parity (b) statistical | **Pass** (B-034 to B-037) |
| 3. Chapters 4, 5, 7: cold links, axe, badges, tables | **Pass** (end-to-end: cold links and axe on all seven routes; Synthetic badges in 4 and 5; a table on each) |
| 4. `?type=` and `?seed=` survive reload and shared links; Run again | **Pass** (end-to-end) |
| 5. Speed | Node 34.6 ms (≤ 150); headless Chromium `?bench` 36 ms (≤ 300, gated in CI); **the owner's iPhone at `?bench`: still to measure** (`reports/m4/perf.md`) |
| 6. First load unchanged, lazy engine, `engine.json` ≤ 60 KB | **Pass**: 84.3 KB; lazy chunks; 20.9 KB |

Changes to the brief list during the work, all logged in `briefs/LOG.md`:
- B-042 was split into B-042a (seed and type picker) and B-042b (the pages); B-042b and B-043 were exact-code briefs
  because the wording is the judge's.
- B-044 (`?bench`) was added: the plan named the check but no brief built the page part.
- B-039a, B-044a and B-045 are fixes (a retry, a nit, a ui-audit finding).
- From B-041 the coder is Qwen3.6-35B-A3B, after the trial written down before B-038 (`studio/docs/model-bakeoff.md`,
  addendum 3).
