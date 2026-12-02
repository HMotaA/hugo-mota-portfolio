# M4 plan: the decision engine in the browser, and the simulator

| | |
|---|---|
| Status | **Draft for the user's approval** (EGM review pending) |
| Date | 2026-12-02 |
| Parent | PR Plan #1 v4.6–v4.7 (`docs/plans/PR-001-v4.5-functional-mvp.md`): milestone M4, fix B1 (parity in two parts), "Budgets early" (rerun under 300 ms on a mid-range phone) |
| Done when (v4.6) | Parity (a) and (b) pass; a rerun of 200 futures takes under 300 ms on a mid-range phone |
| Branch and review | Branch `m4` from `main`; one pull request into `main` for the owner to review and merge; Cloudflare preview at `m4.customer-behavior-lab.pages.dev` |

**Words used here.**
- **Decision A** is *how* to contact a type (channel, timing, clarity, lock-in, rate), from the **synthetic** message history.
- **The engine** is M1's Python code (`spike/src/simulator/engine.py`). For each persona type it draws 200 possible futures of every cell (open rate R, call-back rate B, yes-rate once opened S) from their Beta posteriors. Then it computes acceptance `A = R·S + (1−R)·B` for every offer, and labels each choice *Robust*, *Leaning* or *Depends on assumptions*.
- **Parity** means the browser engine gives the same answers as the Python one.

## 1. GitHub and hosting check (done before writing, per the new rule)

| Item | State on 2026-12-02 |
|---|---|
| Default branch | `main` (PR #1 merged, `faa4e89`) |
| Open PRs | #2 `m3-closeout` (speed meter and favicon), waiting for the owner |
| Cloudflare | Production from `main`; every branch gets a preview |
| Branch protection | Not available (private repo, free plan); "push only green" is kept by the judge |

## 2. What M4 delivers

The engine runs in the browser. M3's placeholders for chapters 4 and 7 become real pages:

| Chapter | In M4 | Not yet (later milestone) |
|---|---|---|
| 4. Why they say yes or no | **The rivers:** for the chosen type and an offer, out of 100 contacted on each channel, how many open and how many say yes. **The 200 futures:** a fan of acceptance per channel with the leading channel, its label and why. The viewer picks the offer (timing, clarity, lock-in, rate) and reruns live | The AI personas' answers and the rejection map (recorded AI text: M5) |
| 7. How it's built | **Data and model card:** the layers (real, synthetic, AI), sources, the ML protocol, the E8 result and the limits. Static text and tables from committed files | — |

Everything in chapter 4 carries the **Synthetic** badge: the message history is simulated, so the decision-A numbers show the method, not real behaviour. The page says so in the heading.

M3's placeholders for chapters 3, 5 and 6 stay.

## 3. Data: `site-data/v1` gains `engine.json`

Written by a new export (`spike/src/site_export/engine.py`) from the committed synthetic history and memberships, with the same rules as M3: a schema, freshness in CI, no timestamps and field-level provenance.

| Field | Content | Source |
|---|---|---|
| `levels` | The option lists: channel (4), timing (2), clarity (2), lock-in (2), rate (2) | Synthetic |
| `cells.R / B / S` | Per type and key: `alpha`, `beta`, `n_w` (80, 40 and 640 cells) | Synthetic |
| `constants` | N = 200, seed, δ = 1 point, the thin-cell rule, the label thresholds 0.8 and 0.5 | Illustrative (method choices) |

About 760 cells, a few tens of KB.

## 4. Parity, the two parts (fix B1)

numpy's random draws can't be reproduced in JavaScript, so parity is checked in two parts:

| Part | How | Pass |
|---|---|---|
| **(a) Maths** | Python exports a fixture: fixed R, B, S draws for all types (a small N, e.g. 20 futures), plus Python's acceptance, decision values, regret, `p_within`, best option and label. The browser engine runs on the **same draws** | Every number within 1e-9; best options, labels and equivalents identical |
| **(b) Randomness** | The browser draws with its own seeded generator (mulberry32 → normal via Box–Muller → Gamma via Marsaglia–Tsang → Beta), N = 200, on the real cells | For every type and decision, the same best option and the same label as the Python run; `p_within` within ±0.05 |

Plus statistical tests of the samplers themselves: the mean and variance of 100,000 Beta draws within tolerance of the exact values for several (α, β), small α included.

## 5. Budgets

| Budget | Limit | Checked by |
|---|---|---|
| A rerun of 200 futures, all types (about 152,000 Beta draws) | ≤ 300 ms on a mid-range phone; ≤ 100 ms in CI (Node) | CI timing test; on the phone with `?bench` (a twin of `?fps`) |
| First load | stays ≤ 200 KB; the engine loads with chapter 4, not on the home page | Build check |
| `engine.json` | ≤ 60 KB gzipped | Export test |

The Python engine does the same work in about 10 ms. A Web Worker is **not** planned unless the phone measurement misses the budget.

## 6. The briefs (about 12)

The judge writes the tests, a hidden reference and the brief; the coder writes the code; the full suite runs on the reference in the repo before each brief (F-009); every brief ends with "re-run all checks after your last edit" (F-010).

| # | Brief | What the coder writes |
|---|---|---|
| B-031 | Engine export | `site_export/engine.py`: cells → `engine.json`, plus the schema, run by the export command |
| B-032 | Parity fixture export | Python writes `site/fixtures/engine-parity.json`: fixed draws and the engine's results |
| B-033 | Samplers | `site/src/engine/random.ts`: normal, gamma, Beta from a seeded generator |
| B-034 | Engine maths | `site/src/engine/engine.ts`: acceptance, decision values, regret summary, labels (parity a) |
| B-035 | Engine run | `run()`: draw the cells from the posteriors with thin-cell noise, then summarise (parity b, timing) |
| B-036 | Rivers maths | Per type and offer: opened and said-yes out of 100 per channel, from the posterior means |
| B-037 | Rivers chart | SVG rivers, keyboard-usable, with a table alternative |
| B-038 | Fan maths and chart | 200 futures per channel for the chosen offer: positions, medians, the leading channel and its ellipse |
| B-039 | Offer controls | Timing, clarity, lock-in and rate as pill groups (`aria-pressed`), kept in the URL with the type |
| B-040 | Chapter 4 page | The page: heading with the Synthetic badge, rivers, fan, controls, verdict sentence |
| B-041 | Chapter 7 page | The data and model card from committed files (layers, sources, E8 result, limits) |
| B-042 | Checks | End-to-end: chapter 4 reruns under budget; the URL keeps type and offer; axe; `?bench` (judge-written gate) |

## 7. Decisions for you

| # | Question | Recommendation |
|---|---|---|
| **M4-1** | Chapter 4 in M4 is the rivers and the 200 futures; the AI answers and the rejection map join it in M5 | **Approve**: the engine is synthetic and ready; the AI parts need M5's persona cards |
| **M4-2** | Build chapter 7 (data and model card) in M4, so v0.1 can go public with chapters 1, 4 and 7 | **Approve**: it's static, and v0.1 needs it |
| **M4-3** | "Edit any range" (user-belief scenarios, re-badged) moves to M5 with the offer builder | **Approve**: it keeps M4 to the engine and two pages |
| **M4-4** | No Web Worker unless the phone misses 300 ms | **Approve**: about 10 ms in Python suggests it isn't needed |
| **M4-5** | Parity tolerances: 1e-9 for the maths; ±0.05 on `p_within` with identical best options and labels for randomness | **Approve** (from B1, approved 2026-11-30) |

## 8. Risks

| Risk | Mitigation |
|---|---|
| A Beta sampler wrong for small α (the Marsaglia–Tsang boost) | Sampler tests on known moments, including α < 1; parity (b) on the real cells |
| Every M1 call is *Robust*, so the *Leaning* and *Depends* paths are untested by real data (M1's honest limit) | Parity (a) uses a fixture with forced near-ties, so all three labels are exercised |
| A synthetic result read as real | The Synthetic badge in the heading; "the method, not real behaviour" in the lede; no money figures |
| The coder on a numeric port | Spec briefs give the formulas and draw order; parity (a) catches any maths slip to 1e-9 |
