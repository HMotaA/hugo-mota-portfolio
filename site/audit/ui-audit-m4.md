# ui-audit: chapters 4, 5 and 7 (M4), 2026-12-02 (night)

Built site served like Cloudflare Pages (`site/scripts/serve-dist.mjs`). Screens: chapter 4 (the rivers), chapter 5
(the 200 futures), chapter 7 (the model card). Widths 1,440, 768 and 375 px in the browser pane (and 375 × 560 for a
chart below the fold); the end-to-end suite checks 375 px for sideways scroll and chapter 7's layout at all three.

**Verdict: pass**, after two rounds. Round 1 found the rivers contrast (B-045); round 2, at the owner's request to make
the audit approve, added the 768 px pass and found two more (B-046, B-047). Every finding is fixed and gated by a test.
Lighthouse was added at the owner's request (2026-12-03) and passes.

| Check | Result |
|---|---|
| Palette (`palette_check.py`, `audit/pairs-m4.json`, tokens + `styles.css` in `audit/site-palette.css`) | **Failed on the first pass, fixed (B-045):** the rivers' yes segment (type colour) sat directly on the opened fill (the type's dim): 2.57–2.90:1 for types 1, 7, 8 and 10, under the 3:1 a data mark needs. Each yes segment now ends in a 2 px night edge, so its neighbour is night (7.6:1 or more for every type). Now 96 checks pass; no raw colours. Accepted textures, each with its reason in the pairs file: fan gridlines, chip and table borders, the opened fill, the call-back stripes |
| No horizontal page scroll | **Pass** at 1,440, 768 and 375 px; end-to-end test at 375 px for all three pages. Chapter 7's table scrolls inside its own labelled, focusable region on phones |
| Layout at 768 px | **Failed in round 2, fixed (B-047):** chapter 7's three layer cards wrapped two and one, leaving the AI card alone. A 200 px minimum keeps them in one row on tablets and stacked on phones; an end-to-end test checks the rows at 1,440, 768 and 375 px |
| Labels | Fan channel names in their own column (78–92 px); rivers labels kept on one line on phones (fixed in the reference before B-042b: "PHONE CALL" wrapped) |
| Signature moment (chapter 5) | The futures arrive in a wave (900 ms), then medians and the leader's ring; Run again redraws mid-wave; a reload or shared link shows the same futures (end-to-end test). **Failed in round 2, fixed (B-046):** on a phone the chart sits below the fold and the wave played unseen; it now starts when 35% of the chart is on screen (end-to-end test at 375 × 560) |
| Reduced motion | **Pass**: the fan's end state at once (unit and end-to-end tests) |
| Console | No errors on `/why`, `/try`, `/built` |
| Honesty | Synthetic badge in the headings of chapters 4 and 5, and "the numbers show the method, not real behaviour"; chapter 7 names the file of every number (a test reads each back) and leaves the 2010 result to chapter 6 |
| One meaning per mark | A dot is always one future of one channel; the ring is always the leader's middle 80% |
| axe | **Pass**: 0 serious or critical on all seven routes (CI) |
| Keyboard | Type picker (a native select) and Run again are reachable and show the site's focus ring; the fan canvas has a text alternative and a table; the rivers have a sentence per track and a table |
| Lighthouse 13.6.0 (`npm run lighthouse`, also in CI) | **Pass** on all seven routes, phone and desktop, median of 3 runs: accessibility 100 and best practices 100 everywhere; performance 97–100 on the phone, 97–100 on desktop (`audit/lighthouse.json`). The first run failed the phone on `/` (71), `/why` and `/try` (76): the local server sent files uncompressed (Pages sends Brotli; the Cloudflare preview scored 91–100), and chapters 4 and 5 downloaded the 327 KB galaxy for ten names. Fixed: Brotli in the local server, and B-048 (types only) |

## Five-second and memorability

| Screen | After five seconds | The sentence they keep |
|---|---|---|
| Chapter 4 | "Four bars per channel: who opened, who said yes" | "Many open, very few say yes; app push and SMS beat email and calls" |
| Chapter 5 | "Clouds of dots per channel, one circled" | "For this type app push leads in almost every possible future" |
| Chapter 7 | "A model card: three layers and their sources" | "Only who said yes is real; the message history is simulated; AI is kept apart" |

## Open

- The phone measurement at `?bench` (owner's iPhone, median of 10 warm reseeds, ≤ 300 ms): `reports/m4/perf.md`.
