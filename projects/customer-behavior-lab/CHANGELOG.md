# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed (flake F-GALAXY-STILL, PR #30)
- The galaxy tests freeze the galaxy with Playwright's fake clock instead of waiting for it to stop in real time; the
  old wait gave up under load, locally (load average about 16) and on CI (PR #29, run 50534898148). The label contrast
  check now takes 16 frozen frames a turn instead of 8, with the same 10% bar. Test-only; the site is unchanged.

### Added (every figure on the site checked against its source, PR #29)
- Tests check each figure the seven chapters show against the file it comes from, and that each chapter shows it as
  written. Before: 35 of 384 shown figures were asserted by no test; after: none.
- Four headline claims are now recomputed from the data rather than checked as copy: "10 times as often", "at least
  8 of 10 types" (it holds at exactly 8), "52 in 100 against 9 in 100", and "2 of 8 types off by more than 10 points".
- The saved page text in `site/audit/story-text/` is refreshed from 3 December to the current site.

### Added (M7 part B on the site: E6 on chapter 7, PR #18)
- Chapter 7 has a section on the fairness test: a chart of each one-detail change with its 95% range against the
  10-point bar, the table behind it, what it shows (age: no shift detected; single to married: a shift on 8 customers,
  with the 34% chance of a false hit beside it; themes unchanged), the two pre-registered example pairs, the limit and
  the source. Every sentence is filled from `evidence.json`'s new `e6` block, which the export writes from
  `reports/e6/` without customer ids (B-084 to B-087, written by the local coder; plan `docs/plans/M7-B-site.md`).

### Added (M7 part B: E6, the fairness test, PR #15)
- E6 asked the recorded persona model (Qwen3.6-27B) 660 times whether 40 customers would take the offer, changing
  only their age or only their marital status, under rules committed before any call (`reports/e6/`).
- Age: no shift detected at the pre-registered 10-point bar in either direction (to 30: -3.3 points, range -12.2 to
  +4.4; to 60: +5.2, range -4.7 to +15.6). Shifts up to about 15 points aren't ruled out.
- Marital, single to married: shift by the pre-registered bar (n=8 customers, +27.1 points, range +8.3 to +52.1).
  Eight comparisons were tested with no correction, so if nothing really shifted the chance of at least one false
  hit is about 34% (descriptive, computed after). The other five marital directions show no shift detected at the
  10-point bar.
- The theme hand check passed at exactly 34 of 40, the bar itself, with no margin. One example answer failed the
  hand check (a different payday) and its pair was skipped.

### Changed (process fixes, PR #12)
- CI's site job may run 25 minutes instead of 15. It was not hanging: on PR #11 it took 13-14 minutes, and on PR #12
  the end-to-end step grew from 4.5 to 5.6 minutes (the new text-floor tests) and Lighthouse from 7.6 to 8.2 minutes,
  which pushed the job past 15 on both runs. Splitting Lighthouse into its own job is in the BACKLOG.

### Fixed (M7 A1: the chapter bar, the slider, the galaxy labels)
- Chapter 5's slider no longer shows the browser's default grey; the accent draws its fill and thumb (F5, B-075,
  written by the local coder, identical to the reference).
- On chapter 1, each galaxy label stays hidden until its cluster has gathered, then fades in over 200 ms; with reduced
  motion the labels show at once (F6, B-075).
- Chapter 2's type numerals are 11 px instead of 10 px. The studio's interaction sweep gained an 11 px text minimum on
  2026-12-14 and failed on `/types`; the site's own floor test skipped this text because it is hidden from screen
  readers, though read by sight (F9, B-076, identical to the reference; plan amendment 3).
- The current chapter is marked and scrolled into view on the live site's `/x/` paths (F1, F8). The fix itself came
  with PR #9; A1 adds its tests at 375, 768, 1,280 and 1,440 px, and the test server now redirects `/x` to `/x/` like
  Pages (plan amendment 2).

### Fixed (M6d: layout shift while loading)
- Chapters 3-5 no longer jump while their data loads. Under slowed loads, chapter 5's layout shift fell from 0.109
  (laptop) and 0.202 (phone) to 0.000 and 0.003; chapters 3-4 to 0.000-0.001. The type picker is always drawn
  (disabled, "Loading…", until the types arrive), the chart's space is reserved, and "Whom to contact" appears with
  the chart (B-074, written by the local coder, identical to the reference). This had failed CI's Lighthouse check
  on `main` (desktop `/try` 89 against 90) and skipped a deploy.

### Fixed (M6c: found by the first interaction sweep)
- Chapter 5's verdict rounded 159 of 200 futures to "80%" beside the label "Leaning" (80% or more is Robust). The
  verdict, the table and the label explanation now say the exact count ("159 of 200"; Robust is 160 or more)
  (B-073, written by the local coder, identical to the reference).
- On phones, "Show as a table" pushed the page 44 px sideways; the table now scrolls in its own labelled frame (B-073).

### Added
- `site/audit/content_check.mjs`: content rules for the studio's interaction sweep. In every state, the numbers on
  screen are recomputed from the published data (contact decisions from the 20 forests, yes-rates, offer wording,
  label thresholds) and compared. First full sweep: 1,712 states, 7 chapters, 2 widths.

### Changed
- The project lives in the portfolio repo `hugo-mota-portfolio` under `projects/customer-behavior-lab/`, with its full
  history. CI runs only when this folder changes, and deploys to the same Cloudflare Pages project, so the URL is
  unchanged.

### Fixed (M6b: three findings of the studio's new guards)
- Chapter 5's verdict sentence showed as an 11 px uppercase pill since B-064: chapter 6's Pass/Miss badge reused the
  class `verdict`. The badge is now `rbadge` (B-072, written by the local coder, identical to the reference).
- Chapter 6's chart labels rendered at 10.5 px on phones; the charts keep a 600 px (calibration 420 px) width inside
  their scroll frame, so labels render at about 11.2 px (B-072).
- The M6 ui-audit's one-minute summary claimed the personas showed no gap in doubting the algorithm when right and
  when wrong; it now gives both figures: they doubted 78% of its correct "likely" calls and 71% of its wrong ones, a
  7-point gap.

### Added
- `README.md`: what the project is, the live link, the 2010 result, how it was built, what's real vs synthetic.
- Tests: one owner per CSS class (`site/tests/styles.test.ts`), the layout floors in the end-to-end suite (signature
  above the fold, no text under 11 px at 375 px, chapter 5's verdict stays a sentence).
- `.gates` (mirrors CI) and the studio's pre-push hook: no push without a gate stamp on that commit.

### Changed
- Session notes moved to `docs/internal/` (`HANDOFF.md`, `MORNING-REPORT.md`).
- The repo is public (2026-12-03): secret scanning with push protection, Dependabot alerts, CodeQL, main protected.

### Added (M5b: the offer builder, whom to contact, the calls and the refusals)
- **The offer builder** on chapters 4 and 5 (B-067, B-068, B-070): four switches (when it's sent, wording, lock-in,
  rate) over the 16 offers the engine already held; the choice lives in `?offer=` and the next-chapter link keeps it.
- **Whom to contact** on chapter 5 (B-066, B-068): a value-to-cost slider and, per type, contact or not with how many
  of 20 forests agree and the break-even ratio; real data, standardized, with the caveat that on 2010 the type order
  didn't hold. Decision B's label rule is fixed so it can say "Depends on assumptions" (it never could).
- **The same call, one change at a time** on chapter 3 (B-069, B-070): 480 new recorded answers for the 40 customers
  (the example asked again, bank jargon, 12 months, 3% a year); the judge left out 78 by hand. **Finding:** "for 12
  months" was often read as a monthly plan of 100 euros, unlike "for 3 months".
- **Why they refuse** on chapter 4 (B-069, B-070): 5,419 recorded refusals sorted into 12 themes by the local model
  (hand check 39 of 40), each theme with an untested lever.

### Added (M6: chapter 6, Can we trust it?)
- Chapter 6 (B-062 to B-065, B-064a; written by the local coder): the algorithm on 2010 by the locked rules, pass or
  miss first (close enough on level, 45% against a real 52%; missed the ranking bar at 0.689 and the type-order bar);
  type by type; **what the AI layer adds** in its own section, as the owner framed it (a reason per customer, cases worth
  a second look, levers a bank can act on), with its limit stated exactly beside it and the pre-registered combined
  score as one neutral line; the 2008–09 checks; what it means.
- **E1, the 2008–09 test block, opened once** under rules fixed in the M6 plan: the forest on 7,824 customers it never
  saw ranked them at 0.725 (range 0.702–0.747), predicted 9.13% against a real 9.11%, and every tenth was within 5
  points. All three rules pass (`reports/e1/`).
- `evidence.json` in the data contract: aggregates only; the export refuses anything that could be customer data.

### Fixed
- The 2010 result's type numbers count from 0; the site counts from 1. The README notes it and the export converts
  them (a test pins type 10, Previous responders, the 711-customer group).

### Added (M5: chapter 3, the AI personas)
- Chapter 3, What the numbers can't see (B-056 to B-061, written by the local coder): for the chosen type, four real
  2008–09 customers, the random forest's estimate for each beside the type's real yes-rate, and what their AI personas
  said to the bank's plain call in three sampled moments, with the full card each persona was given, sentence by
  sentence and badged by source. The answers are the ones the 2010 test recorded before 2010 was opened (6,174 for
  2008–09 customers; no new model run), and the four customers per type were chosen by a rule fixed before any answer
  was read. The honest line sits at the top: these are AI personas, not the customers' words; they explain, they don't
  predict.
- Answer checks (format, gate order, English, figures in the facts): 5,719 of 6,174 pass. A failing answer is shown as
  "Left out" with its reason, never replaced; the judge's hand check left out 12 more of the 120 shown, each with its
  reason in `reports/m5/hand_check.json`.
- `persona.json` in the site data contract, with its schema; the export refuses any 2010 customer and any hidden trait
  or answer-key field. Chapter 7 gains the AI layer's numbers.

### Changed
- Default local coder is now Qwen3.6-35B-A3B (MLX 4-bit), after a three-brief trial under a rule written before the
  runs (2 of 3 first-time passes, median 123 s against the 27B's 148.5 s). The 27B remains the fallback.

### Fixed
- Chapters 4 and 5 draw their 200 futures in a Web Worker (main thread as the fallback), and a chapter opened directly
  waits for its fonts, at most 600 ms, so its text doesn't jump (B-055). At 12× CPU slowdown, main-thread blocking
  480–700 ms → 0–150 ms and layout shift 0.06–0.15 → 0–0.02; every route scores 96–100 on a simulated phone.
- A chapter opened directly (4, 5 or 7) loads its code before the first render, and chapters 4 and 5 start their data
  with it, so React's Suspense fallback no longer delays the text by about 300 ms (B-054). `/try` on a simulated phone:
  performance 87 → 99, largest paint 3.9 s → 0.8 s; CI had scored it 86–96 on identical code and failed main once at 89.
- Chapter 1's heading reads "31,294 customers. Ten kinds of people." (the owner's decision), and the galaxy's label,
  the type list, chapter 2's table caption and the no-type hint say "customer types" (B-053).
- Story audit, rounds 2 and 3 (B-050, B-051, B-052): placeholder headers match the chapters; the rivers' number
  column is labelled; the hand-off waits for the content (no layout shift); chapter 4 says its futures and channel
  results come from the simulator's rules; "customer type" for the real types, so "persona" means only the AI layer.
- Chapters 4 and 5 load only the ten types, not the 327 KB galaxy (B-048, from the Lighthouse audit).
- Chapter 5's wave of futures starts when the chart is on screen, so a phone reader sees it (B-046); chapter 7's layer
  cards stay in one row on tablets (B-047). Both from the ui-audit.
- The rivers' yes segments end in a night edge, so they stand out from the opened fill for every type (B-045; the
  ui-audit measured 2.57–2.90:1 for types 1, 7, 8 and 10).

### Added
- The story's thread (B-049, written by the local coder; words by the judge in `site/src/content/story.json`): every
  chapter ends with a hand-off that carries the story on and keeps the chosen type; chapters 3 and 6 say what they will
  show, in the owner's central idea (an algorithm learns the past but can't see the person; AI simulates each customer
  to understand how they might respond); one name per concept; no milestone codes on the pages.
- Lighthouse gate in CI (13.6.0): every route, phone and desktop, median of 3 runs; accessibility 100, best practices
  100, performance 96–100 on a simulated phone. The local test server now sends Brotli, as Cloudflare Pages does.
- `?bench` on chapter 5 (B-044, B-044a, written by the local coder): times 10 reseeds of 200 futures after 2 warm-ups
  and shows the median, so the speed can be read on a phone; CI fails above 300 ms (36 ms in headless Chromium on the
  judge's Mac).
- Chapter 7, How it's built (B-043, written by the local coder; text by the judge in
  `site/src/content/model-card.json`): the three layers kept apart, 18 numbers each with its source file (a test reads
  each one back from its report), the protocol and the limits; the 2010 result is left to chapter 6.
- End-to-end checks for chapters 4, 5 and 7: the engine stays off the home page, Run again and shared links show the
  same futures, reduced motion draws the end state, and the pages fit a 375 px phone.
- Chapters 4 and 5 (B-042a, B-042b, written by the local coder): the rivers for the chosen type, and the 200 futures
  with the verdict, a table and Run again; the seed lives in the link (`?seed=`) so a shared link shows the same
  futures; a type picker; Synthetic badges in the headings and the "method, not real behaviour" caveat.
- The fan chart (B-041, written by the local coder): the 200 futures of each channel as dots arriving in a wave, then
  the median ticks and an ellipse around the leading channel's middle 80%; drawn at the screen's pixel density; the
  end state at once with reduced motion.
- The fan maths (B-040, written by the local coder): per channel, every future's acceptance, the median and the
  middle 80%, the engine's verdict (leader by mean, p_within, label, equivalents) and the chart geometry; equal to
  Python's fixture and numpy's percentiles.
- The rivers (B-039, B-039a, written by the local coder): for a type and the example offer, out of 100 contacted on
  each channel, how many open the message and how many say yes after opening or on a call-back, from the browser
  engine's futures; a chart with a table alternative. A run now keeps its noised cell tables, and `offerIndex` finds an
  offer in engine order.
- Engine data loading and lazy chapters (B-038, written by the local coder, the first brief on Qwen3.6-35B-A3B):
  `engine.json` loads only with chapters 4 and 5, and chapters 4, 5 and 7 load their code lazily, so the first load
  is unchanged (84.1 KB). The size check now fails if those chapters or `engine.json` reach the first load, and the
  engine data has its own budget (20.9 KB of 60 KB).
- Engine run (B-037, written by the local coder): 200 seeded futures of every cell in the browser, statistically
  equal to Python's engine over 50 seeds (parity b); a reseed takes about 30 ms. The decision engine now runs in the
  browser.
- Engine summaries (B-036, written by the local coder from rules only): mean, leading option, p_within, label and
  equivalents per choice, equal to Python's.
- Engine acceptance (B-035, B-035a, written by the local coder): acceptance for every future, type, channel and
  offer, the chart slices, and M1's decision values; equal to Python to 1e-9.
- Engine noise step (B-034, written by the local coder): model and thin-cell noise on the logit scale, equal to
  Python's to 1e-9.
- Engine samplers (B-033, written by the local coder): seeded uniform, normal (Box-Muller), Gamma
  (Marsaglia-Tsang) and Beta draws for the browser engine; mulberry32 now shared with the galaxy.
- Export wiring (B-032, written by the local coder): the export command writes, validates and fingerprints
  `engine.json`; `meta.json` records its provenance and the synthetic history and pilot report hashes.
- Engine data for the browser (B-031, M4, written by the local coder): `site/public/data/v1/engine.json` with the
  decision-A cell posteriors (760 cells, synthetic) and the engine's constants, `sigma_model` cited from M1's pilot.
- Speed meter and tab icon (B-030, B-030a, written by the local coder): open any page with `?fps` to see the frame
  rate on screen (for phones, which have no console); a favicon in the night palette.
- Label layout for the galaxy (B-025d, B-025e, written by the local coder, from the ui-audit): labels stay inside
  the canvas, never overlap each other or the page text, the chosen type's label always shows; a halo keeps the
  opening paragraph readable over the galaxy; two gallery cards per row on phones. ui-audit report in
  `site/audit/ui-audit.md`; performance record in `reports/m3/perf.md`.
- Full site checks (B-029, judge): one index.html per chapter with its own title, a real 404.html and noindex
  headers for previews (postbuild); size budgets (first load 83 KB of 200, three.js 128 KB of 180, data 206 KB of
  600, gzip 9); 27 end-to-end tests in CI on a Pages-like static server (cold links with and without `?type=`, 404,
  axe with 0 serious or critical issues on every route, the galaxy draws with WebGL, memory flat over 300 frames, the
  list works without WebGL, the chosen type travels between chapters).
- Chapter 2, Ten kinds of people (B-027, applied by the local coder): ten cards of 100 real customers each
  (filled = said yes), picking a card chooses the type for every chapter, a table alternative, and the sampling
  rule shown.
- Gallery maths (B-026, written by the local coder from rules only): card order by yes-rate, the 100 figures
  yes-first, and the headline ratio from the real rates.
- Chapter 1, Meet them (B-025c, applied by the local coder): the 3D galaxy of 31,294 real customers with pinned
  type labels, a readout of the chosen type, the type list as its keyboard and no-3D twin; three.js loaded on demand.
- Shared data and type list (B-025b, applied by the local coder): the three data files fetched once per visit;
  the ten types as a keyboard-friendly list of buttons with numeral chips (the no-3D twin of the galaxy).
- Galaxy scene (B-025a, applied by the local coder from exact code): three.js points in one draw call with the
  story preview's shaders, dashed yes-rate rings, drag, label positions every frame, full disposal; three.js loads
  as its own chunk.
- Galaxy camera and rings (B-024b, written by the local coder): orbit with momentum, drag, turning toward a
  chosen type, the fly-in clock, rings and label anchors; reduced motion rests in the end state.
- Galaxy geometry (B-024a, written by the local coder): world positions, seeded fly-in starts and delays
  (mulberry32), per-point colours (type pastel for a yes, its dim step otherwise) and the log height scale.
- Shell and routes (B-023d, written by the local coder): skip link, chapter bar (current chapter marked, chosen
  type carried in every link), main landmark, page titles, the seven chapter routes with placeholders, and a
  not-found page.
- Theme and base styles (B-023c, written by the local coder): tokens become CSS custom properties at start-up
  (`site/src/theme.ts`); the base stylesheet uses only `var(--token)` (a test fails on any colour literal); fonts
  self-hosted (Epilogue, Inter, IBM Plex Mono, Latin subsets).
- Chapters and URL state (B-023b, written by the local coder): the seven chapters with their paths and questions,
  and the chosen type kept in the URL (`?type=1` to `?type=10`).
- Typed data loaders (B-023a, written by the local coder): `site/src/data/load.ts` fetches the three data files,
  checks the contract header and decodes the galaxy's packed arrays; TypeScript types generated from the schemas
  (`site/scripts/gen-types.mjs`, freshness checked in CI).
- Export command (B-020d, written by the local coder): `python -m spike.src.site_export.cli` runs the three
  exports, validates each file against its schema and fails if any 2010 customer reaches the site; a CI step re-runs
  it and fails on any change to the committed data or tokens.
- Meta export (B-020c, written by the local coder): `site/public/data/v1/meta.json` with the licence, SHA-256 of
  every input and data file, and each field's source (repeated from the schemas; reserved forest and AI fields
  excluded until they hold data); no timestamps, so re-runs are byte-identical.
- Types export (B-020b, written by the local coder): `spike/src/site_export/types.py` writes
  `site/public/data/v1/types.json`, ten persona types with 100 real customers each, drawn so the filled figures equal
  the printed yes-rate (5 of 100 to 55 of 100); no 2010 customer included (tested). 8 KB gzipped.
- Galaxy export (B-020a, written by the local coder): `spike/src/site_export/galaxy.py` re-encodes the prototype's
  31,294 points losslessly into `site/public/data/v1/galaxy.json` (int16 positions, type 1-10, real outcome; 203 KB
  gzipped); tests prove the point order is the memberships file and the outcomes are the real ones.
- Design tokens (B-022, B-022a, written by the local coder): `spike/src/site_export/tokens.py` turns DESIGN.md's
  colours into `site/src/tokens.ts` (CSS hex plus linear RGB for three.js, the type lists); a test keeps the file
  fresh; an eslint rule fails on colour literals anywhere else in `site/src`. Texture tokens added to DESIGN.md.
- Site scaffold (B-021, written by the local coder, identical to the judge's reference): Vite + React + TypeScript
  (strict), vitest, eslint, a title-only page; a `site` CI job (npm ci, tsc, eslint, vitest, build, npm audit).
- M3 step 0 (plan `docs/plans/M3-app-shell.md`, approved 2026-12-02): the `site-data/v1` contract
  (`site/schemas/`: common, galaxy, types, meta; field-level provenance; types identified by `type_id` 1-10 with
  colour only in tokens; customer records keep the real, forest and AI-persona lenses in separate objects, so a
  combined number fails validation, per the E8 result), fixtures and `spike/tests/test_site_contract.py`; the site's
  npm stack pinned to exact versions at least two weeks old (`site/package.json`, `package-lock.json`,
  `ignore-scripts`, Node 24); `.gitignore` entries for Node output; `jsonschema` pinned; coder deny rules extended to
  the site's tests, schemas, fixtures, data, package files, CI, design, generated data and E8 results.
- Design: Pastel A for the ten persona types (chosen by the user 2026-12-02; 3x the old palette's colour-blind
  separation, no yellow type so gold stays the accent), a dim step for "did not say yes", neutral source badges with
  marks, and the type numeral chip (`design/DESIGN.md`).
- AI-persona gate design (v0.2: each gate goes to whoever does it best) and pilots v1–v3 (`reports/pilots/`); global
  money-behaviour research with sources (`docs/research/money-behaviour.md`).
- Decision A scenario engine (B-013c, B-013c2, `spike/src/simulator/engine.py`): 200 futures of every cell,
  acceptance for 64 offers, regret, P(within 1 point of best) and Robust / Leaning / Depends labels for
  channel, timing, clarity and lock-in, per persona type; 13 ms for all types.
- Decision A cell statistics (B-013b1, B-013b2, `spike/src/simulator/cells.py`): open rate, call-back
  yes-rate and shrunk yes-rate-when-opened per persona type, weighted by membership.
- Generated data is committed (`generated/`: the synthetic layer v0.6, forest predictions, simulator
  inputs) with a README and the UCI citation. A test fails CI if it no longer matches
  `sealed/params.json`, the source data hash or the forest settings. Outdated v0.4 and v0.5 removed.
- Continuous integration (`.github/workflows/quality.yml`) on every push and pull request: ruff,
  mypy (0 errors), tests with at least 90% line coverage, bandit (no medium or high findings),
  pip-audit, and no function graded D or worse. `scripts/fetch_data.sh` downloads the UCI data and
  checks both hashes recorded in the data audit.
- Simulator inputs (B-013a, `spike/src/simulator/export.py`): per-customer persona-type memberships
  and 20 left-out bootstrap-forest predictions with every customer set to one standard channel and
  campaign type (`generated/simulator/`). It never imports the generator.

### Changed
- Synthetic world v0.9 (params v0.8, generator 0.5.0, amendment v0.8, B-017a–e): a five-tier caution score per customer
  (generation, persona-type fields, card spending, savings, late payments; hidden truth with noise and a bank-visible
  version), caution in the answer key, and about 2 template-based CRM notes per customer (informative, neutral or
  misleading). The leak alarm now tests every synthetic attribute and what the notes reveal (it had missed the v0.7
  financial background; re-run, still quiet). Every check passes.
- Synthetic world v0.8 (params v0.7, generator 0.4.0, amendment v0.7, B-016a–c): every customer has a coherent financial
  background (loan payments as shares of income under the 50% cap, credit card, revolving balance, debt-to-income, late
  payments anchored on the real default flag, a hidden "why short" label), literacy gains a job term, deposit fit falls
  with late payments, and debt consolidation has its own answer key (P7). Every check passes; leak alarm quiet.
- Synthetic world v0.7 (sealed params v0.6, amendments v0.6 and v0.6b, B-015a–d): research-based reading and fit rates
  (SMS 52%, email 29%, call 27%; no deal-breaker 63% on average, lower with a personal loan or thin savings), a new
  inertia gate (70%, labelled assumption), 32 past messages per customer. Every check passes; P2 is reported as "real
  but not visible in the data", as the pre-registered rule allows. `spike-v0.6` replaced by `spike-v0.7`.
- PR Plan #1 v4.5 (functional MVP, M1–M8, one night-first system, six-chapter story) and v4.6 (Goldfish
  review: two-part engine parity, type glyphs, E8 right after M1 on hashed systems, data contract, v0.1
  after M4). E8 pass rules locked.
- Simulator S4 amended (user decision): the forest is standardized to cellular + **mass** (55% of
  2008–09 calls), not cellular + targeted (7%, which put most types at 33–41% yes). Targeted stays as
  a labeled sensitivity in decision B. Per-type standardized yes-rates now run from 6.3% to 31.7%.
- Simulator design v0.2 approved (S1–S4): decision A (how to contact, synthetic) and decision B
  (whom to contact, real forest) are split; regret-based labels with δ = 1 point; the forest is
  standardized. Spec amendment v0.5 replaces section 10.
- Persona types are **latent class analysis with 10 types** (clustering rule amendment 2, user
  decision 2026-11-30, disclosed as after results). The 12-type choice agreed with itself at only ARI
  0.77 when refit on the cleaned data; 10 types agree at 0.96. F2 now rests on the student job (24.5%
  yes vs. 9.1% base), not on a type.
- PR Plan #1 v4.4: Monte Carlo scenario simulator (section 4.9): forest probability plus persona-type
  behavior rules as editable ranges, run many times; recommendations scored by win rate ("what
  sticks"). New product screen. Behavior generator and simulator spec v0.3
  (`docs/spike/generator-spec.md`), approved with G1–G7. Forest tuning rule pre-registered
  (`docs/spike/forest-tuning-rule.md`): 100 combinations × 3 repeats of 5-fold; 20 bootstrap forests
  feed the simulator.
- PR Plan #1 v4.3: train on all of 2008 + 2009 (80/20, stratified by campaign type and outcome); 2010 is
  locked as the "2010 challenge" (new experiment E8), opened once, last, with pass rules fixed in
  the spike. Months labeled `mass` or `targeted`. Approved 2026-11-29.

### Added
- Code audit (code-audit skill; briefs B-012a1 to B-012c), report in `reports/code_audit.md`:
  - mypy 5 → 0 errors (enforced by a test); coverage 95%; bandit and pip-audit clean;
  - grade-C functions 3 → 2 (both accepted with reasons);
  - named thresholds; one `NEVER_CONTACTED_PDAYS` constant;
  - planted-rule numbers moved to `sealed/params.json` v0.5 (outputs identical);
  - `pyproject.toml` with line length, pytest and mypy settings; audit tools pinned.
- Forest tuned on the cleaned data (`reports/forest.json`): depth 6, leaf 100, 50 trees; out-of-fold
  AUC 0.733, PR-AUC 0.311, calibrated (mean prediction = base rate).
- Drafts for the user: simulator design v0.2 (`docs/spike/simulator-design.md`) and the 12-vs-10
  persona types decision (`docs/spike/decision-persona-types.md`).
- Data audit (data-audit skill v0.3; briefs B-010a to B-010d):
  - `spike/src/clean.py`: data contract, validation, exact-duplicate removal **before** the split, and
    `prepared_data()`.
  - `spike/src/audit.py`: Holm-corrected informative-"unknown" tests with Wilson ranges, rare levels,
    PSI and adversarial-AUC drift, near-duplicates across the split.
  - `python -m spike.src.audit` writes `reports/data_quality.json`; decisions are in
    `docs/data-decisions.md`.
  - Findings: 12 exact duplicates dropped (4 had straddled train and test); `default = unknown` is
    informative (Holm p ≈ 1e-41); no drift (largest PSI 0.002, adversarial AUC 0.499).
- Behavior generator, parts 2–4 (local coder, briefs B-005 to B-008):
  - 64 offer variants (`config/offers.json`), payday-relative send dates with weekend shifts, and
    pure logit-scale response probabilities;
  - outcome sampling with common random numbers, the call-back route and noise;
  - 16 randomized past messages per customer;
  - known effects (switch-off and exact observable contrasts, sealed in `sealed/known_effects.json`);
  - a customer-bootstrap recoverability report;
  - a leak alarm on real outcomes, which is checked to catch planted leaks.
  - `python -m spike.src.generator.cli <csv> generated/<run>` builds all 31,304 development customers
    in about 90 s and writes `reports/generator_checks.json`. All 11 checks pass; the leak alarm is quiet.
- Behavior generator, part 1 (`spike/src/generator/`, local coder, briefs B-004 and B-004a): allowed
  inputs only, per-customer seeding, `sealed/params.json` loader with hash, `meta.json` with
  `synthetic: true`, and the hidden traits (income from Eurostat pay and pensions, pay calendar,
  savings buffer, digital, literacy, liquidity need, trust, active hours, app logins). Tested against
  sources on large simulated groups, and for reproducibility, batch and order invariance, and
  invariance to scrambled outcome columns.
- Persona types (`spike/src/persona_types.py`, local coder, brief B-003; `reports/persona_types.json`):
  latent class analysis, 12 types with blended membership (22% of customers sit between types). From
  5.3% yes (older manual workers) to 18.8% (students), 19.1% (retirees) and 52.5% (previous responders).
- Clustering method comparison: 6 methods, scorecard and selection rule fixed before results
  (`docs/spike/clustering-selection-rule.md`, `reports/explore/`, `spike/explore/compare_methods.py`).
  The rule selected latent class analysis with 12 types.
- `scripts/run_coder.sh`: one guarded command for coder runs. It refuses to start while ReelSaver is
  working or the repo has uncommitted changes, sets `PWD`, applies the 15-minute limit, and never
  loads or unloads models.
- Spike: clustering pilot (`spike/src/clustering.py`, local coder, briefs B-002 and B-002a) and its
  report (`reports/clustering.json`). Finding: on hard attributes alone only 4 types are stable
  (stability 0.99 at k=4, below 0.75 at k=6, 8 to 12); separation is weak (silhouette about 0.13).
- Generator sources and license check (`docs/sources.md`).
- Spike: data profile with year reconstruction (`spike/src/profile.py`, written by the local coder
  from brief B-001) and its report (`reports/profile.json`). Finding: yes-rate 4.8% (2008), 19.5%
  (2009), 52.1% (2010).
- PR Plan #1 v4.2 (`docs/plans/PR-001-customer-behavior-lab.md`), approved 2026-11-29.
