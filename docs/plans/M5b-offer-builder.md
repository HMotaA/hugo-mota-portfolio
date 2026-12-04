# M5b plan: the offer builder, whom to contact, and why people refuse (v2)

| | |
|---|---|
| Status | **Approved by the owner on 2026-12-03 (all decisions, as recommended; M6-0 decided by the owner).** v1 went through an EGM review (design, implementation readiness, zoom-out, codebase details): 3 blockers and 11 majors, all addressed (section 10) |
| Date | 2026-12-03 |
| Parent | PR Plan #1 v4.6–v4.7 (offer builder, decision B, user belief, `make live`); M5 (`docs/plans/M5-ai-personas.md`, M5-1 moved these here); the rejection map (`reports/rejection-map/`); decision B in Python (`spike/src/simulator/decision_b.py`, B-013d) |
| Branch and review | Branch `m5b` from `main` after M6 merges; one pull request; preview at `m5b.customer-behavior-lab.pages.dev` |

## 0. Words used here

- **An offer:** four levers: timing (sent after or before payday), clarity (plain words or bank jargon), lock-in (3 or 12
  months) and rate (2% or 3% a year): 16 offers, each on one of four channels. Chapters 4 and 5 show only the story's
  example offer (after payday, plain, 3 months, 2%).
- **How to reach a type** (chapters 4–5, "decision A") comes from the **synthetic** message history: the differences
  between offers and channels are this project's stated assumptions, not measured behaviour.
- **Whom to contact** ("decision B") comes from **real** data: 20 random forests, each trained on a different resample of
  the 2008–09 customers, give each type's chance of a yes with every customer set to the same contact (mobile) and
  campaign type (mass), so types compare fairly. Contacting pays when chance × value of a yes > cost of a contact; the
  reader sets the value-to-cost ratio. **Robust / Leaning / Depends on assumptions** say how many of the 20 forests agree.
- **Recorded answers:** AI persona answers generated once on the owner's Mac by the persona model (Qwen3.6-27B, the model
  tested on 2010) and shipped as data, as in chapter 3. The coder model (Qwen3.6-35B) stays loaded beside it; the Mac
  has 64 GB.
- **The card and the moments:** what each persona is told, and when the call comes (day, hour, balance, days since pay).
  For this milestone they are **reused word for word** from chapter 3's recorded answers.

## 1. What M5b delivers, and how a reader moves through it

| Chapter | In M5b |
|---|---|
| 5. Try it | **The offer builder:** four switches above the 200 futures; the chart, the leading channel and its label follow the chosen offer (`?offer=`). **Whom to contact** below it |
| 4. Why they say yes or no | The rivers follow the same `?offer=`. **Why people refuse:** the chosen type's refusals, by theme |
| 3. What the numbers can't see | **The same call, one change at a time:** a switch between the example call and three variants (jargon, 12 months, 3%), plus the same call asked again (how much answers change by chance) |

A reader picks an offer on chapter 5; when the offer is one of the recorded calls, a link opens chapter 3 on that call
with the same type; chapter 4's link and refusals keep the offer and type. Every number keeps its badge: decision A
Synthetic; decision B "Real model, standardized" with the ratio Illustrative; answers AI-inferred and Recorded.

## 2. The offer builder (chapters 4 and 5)

- **No new engine work:** one run already holds all 16 offers × 4 channels. The changes: a general `Offer` type for
  `offerIndex` (today typed to the example offer), and `fan.ts` and `rivers.ts` take the offer as an argument instead of
  reading `doc.example_offer`.
- `?offer=` follows the pattern of `?type=` and `?seed=` (`selectedType.ts`, `seed.ts`): `?offer=after-plain-3-2`
  (timing `after`/`before`, clarity `plain`/`jargon`, lock-in `3`/`12`, rate `2`/`3`); any other value falls back to the
  example, and the example offer writes no `?offer=`.
- Switch labels: "Sent after payday / before payday", "Plain words / Bank jargon", "3 months / 12 months", "2% / 3% a
  year". The example offer is marked "the story's example".
- One line under the switches: "Differences between offers follow this project's stated assumptions (chapter 7), not
  measured behaviour." Thin cells already get extra noise (M4); a test checks every one of the 64 offer × channel cells
  has data.
- **User belief** (editing the engine's assumptions): not in M5b (decision M5b-3).

## 3. Whom to contact (chapter 5)

- **Input:** `generated/simulator/standardized_forest.csv.gz` (the 20 forests, standardized), through
  `decision_b.type_rates`. Exported as a new `decision_b` block in `engine.json`: `F[forest][type]` (20 × 10), type numerals
  1–10 (Python's 0–9 + 1). Wiring: `engine.schema.json` (new block, badged real), `gen-types.mjs`, `meta.py` provenance,
  the budget recheck. `design/story/build_story.py`'s copy of `type_rates` is removed (one source).
- **A bug fixed first:** `decide` can never return "Depends on assumptions" (the majority share is always at least half).
  New rule, as decision A's: **Robust** when at least 80% of forests agree, **Leaning** at 60–80%, **Depends on
  assumptions** below 60%. Python first (test, then fix), then the browser copy, parity-tested on fixtures.
- **The page:** a slider "a yes is worth *r* times the cost of a contact" (1 to 100, log scale; default 20, labelled
  illustrative). For each type: contact or not, how many forests agree, the label, and the type's **break-even ratio**
  (the value above which contacting pays), so the default doesn't decide the outcome.
- **The caveat beside it:** "The 20 forests agree with each other on 2008–09. On 2010, the forest's order of the types
  did not hold (chapter 6)."

## 4. The same call, one change at a time (only if M5b-2 is approved)

- **Reused word for word:** each of chapter 3's 40 customers' card and three moments, from the committed files
  (`cards_2010_run.jsonl.gz`, `decisions_2010_run.jsonl.gz`); **only the call's words change.** Same model (27B), same
  answer format and checks. Timing is not a call: the recorded moments already fall before or after payday, so chapter 3
  labels each moment's timing instead.
- **Four calls** (appendix A, fixed now): (1) the same call asked again, new sampling seed: how much answers change by
  chance; (2) bank jargon; (3) 12 months; (4) 3% a year. Each changes one phrase of the example call.
- 40 customers × 3 moments × 4 calls = **480 answers**, about 50 minutes. Output committed at
  `reports/m5b/calls.jsonl.gz` with the card and model recorded per answer. One run per call; nothing re-run for nicer
  answers; the same checks and hand check as M5; failing answers shown as "Left out".
- **Shown as changes in reasons, not as effects:** chapter 3 shows each customer's answers side by side, with the
  same-call-again answers as the yardstick, and the line "AI-inferred, not a forecast: compare with how much the same
  call changes by chance."

## 5. Why people refuse (chapter 4)

- **Module:** `spike/src/persona/themes.py`, lifting the rejection map's 12 themes, prompt and answer schema
  (`reports/rejection-map/rejection_map.py`, whose imports are broken) and the families (`aggregate.py`); the levers'
  wording from `rejection_map.py`'s `LEVERS` only (the story prototype's other wording is dropped).
- **Input:** refusals among the 5,719 recorded 2008–09 example-call answers that **passed** the checks (about 4,600),
  read straight from `decisions_2010_run.jsonl.gz`; missing input fails the run. The variant calls (section 4) are
  sorted too but shown separately.
- **Run:** the local model sorts 10 refusals per request (about an hour); output committed at
  `reports/m5b/themes.jsonl.gz`.
- **Hand check, bar fixed now:** the judge checks 40 random refusals (seed 20261203). **At least 34 of 40 (85%)**
  agreeing, as the earlier map's 35 of 40, shows themes; below that, the page shows the three families only (the
  earlier check found the "money right now" themes blur).
- **The page:** per type, the share of refusals by family, and the top three themes with their levers, each lever badged
  "untested idea"; beside it: "The personas were stricter than real customers in 2010 (chapter 6)."

## 6. `make live`

Moved to M7 (decision M5b-4): it never ships publicly, and its spec (a localhost-only build flag, LM Studio's endpoint
and CORS, the same checks on live answers, a guard test on the public build) is best done with M7's interview prep.

## 7. Briefs (about 7, local coder; tests and references by the judge)

| # | Brief |
|---|---|
| B-066 | `decision_b.decide` labels fixed (Python), export of `decision_b` into `engine.json`, schema and wiring |
| B-067 | General `Offer` type, `fan.ts` and `rivers.ts` take the offer, `?offer=` |
| B-068 | The offer switches on chapters 4–5 and the "whom to contact" panel (TS port of `decide`, parity-tested) |
| B-069 | `persona/themes.py`, the refusal export (`persona.json` gains themes), chapter 4's panel |
| B-070 | The variant calls in `persona.json` (if M5b-2) and chapter 3's switch |
| B-071 | Wiring, links between chapters, end-to-end tests |
| — | Judge: the recorded run, the theme run, hand checks, copy, ui-audit, story audit, Lighthouse |

## 8. Decisions for you

| # | Question | Recommendation |
|---|---|---|
| **M5b-1** | Order: M6 first, then M5b | **Approve.** M6 finishes the story; M5b adds tools to it |
| **M5b-2** | Record 480 answers: the same 40 customers and moments, the example call asked again, and three one-change calls (jargon, 12 months, 3%); about 50 minutes of model time | **Approve.** It shows what a persona's reasons do when one thing changes, with chance measured beside it. Only 4 of the builder's 16 offers will have recorded reasons; the rest say so |
| **M5b-3** | Leave "user belief" out | **Approve.** It needs careful design to not mislead; the offer builder already lets readers explore |
| **M5b-4** | Move `make live` to M7 | **Approve.** It never ships publicly and fits M7's interview preparation |
| **M5b-5** | Sort the about 4,600 passing refusals into themes with the local model (about an hour), with the hand-check bar of 34 of 40 | **Approve** |

## 9. Not in M5b

User belief; `make live` (M7); new card versions; any change to the 2010 result.

## 10. What changed after the review (v1 → v2)

| Finding | Change |
|---|---|
| Whom-to-contact looked validated (design: blocker) | The caveat beside it; "Real model, standardized"; break-even ratios shown |
| `decide` can't return "Depends on assumptions" (design) | Bug fixed in Python first, then ported |
| "Before payday" isn't a one-lever change; jargon call wasn't one lever; scripts unwritten (readiness: blocker; design) | Cards and moments reused word for word; timing dropped as a call; appendix A fixed now; a same-call-again baseline |
| Offer builder doesn't need to rerun the engine (codebase) | Section 2: offer type and arguments only |
| Rejection-map code broken; no bar; variants mixed in (readiness, codebase, design) | A module; passing answers only; variants apart; bar 34/40 with a fallback |
| Decision B input file unnamed; schema and wiring (readiness, codebase) | Named; wiring listed; one copy of `type_rates` |
| `make live` out of scope (zoom-out) | Moved to M7 |
| Overclaiming rationale; how chapters connect; terms (zoom-out) | Rewritten; section 1 says how a reader moves; section 0 glosses |

## Appendix A: the calls (fixed before the run)

The example call, as recorded (`reports/e8/ai_layer_run.py`, `OFFER_TEXT`):

> Phone call from your bank, the agent says: 'Hello, I'm calling about a simple savings option: you put aside from 100
> euros for 3 months, it earns 2% a year, no fees, and you get it all back at the end. Would that interest you?'

1. **The same call again:** the text above, unchanged; a new sampling seed (20261204).
2. **Bank jargon** (clarity only): "Phone call from your bank, the agent says: 'Hello, I'm calling about a term deposit:
   minimum subscription 100 euros, 3-month maturity, TANB 2% gross, no commissions, capital reimbursed at maturity.
   Would that interest you?'"
3. **12 months** (lock-in only): the example with "for 3 months" changed to "for 12 months".
4. **3% a year** (rate only): the example with "it earns 2% a year" changed to "it earns 3% a year".

## 11. Status (2026-12-03)

Built on branch `m5b`: B-066 to B-070 by the local coder (B-071's wiring folded into B-070). The recorded run (480
answers, no failures), the theme run (5,419 refusals, in four parts with one run's seeds) and both hand checks (78
answers left out; themes 39 of 40) are committed under `reports/m5b/`. Every gate passes (Python 521, site 389 unit
and 58 end-to-end, budgets, Lighthouse 14/14, ui-audit). One design change during the build: chapter 5's switches sit
under the verdict so the 200 futures stay above the fold.

