# M5 plan: chapter 3, the AI personas (v2, approved)

| | |
|---|---|
| Status | **Approved by the owner on 2026-12-03 (M5-1 to M5-5, as recommended).** v1 went through an EGM review (design, implementation readiness, zoom-out, comprehension, codebase details): 6 blockers, 16 majors, all addressed (section 12) |
| Date | 2026-12-03 |
| Parent | PR Plan #1 v4.6–v4.7 (`docs/plans/PR-001-v4.5-functional-mvp.md`), milestone M5; the AI persona design (`docs/spike/ai-persona-gates.md`); the 2010 result (`reports/e8/README.md`); the approved Big Idea (`site/audit/story-spine.json`) |
| Branch and review | Branch `m5` from `main` (`f9c6f91`, after PR #4); one pull request into `main` for the owner; Cloudflare preview at `m5.customer-behavior-lab.pages.dev` |

## 0. Words used here

- **Customer type:** one of the ten groups of real customers found by latent class analysis (chapters 1–2). Each
  customer has a **membership** in every type (how strongly they belong); their type is the one with the highest.
- **The forest:** the random forest trained on the real 2008–09 outcomes. Its **estimate** for a customer is its
  out-of-fold probability of a yes (`generated/forest/oof_predictions.csv.gz`, columns `customer_id, p_yes`): never
  fitted on the customer it scores. Across 2008–09 about 9 in 100 said yes, so most estimates are low.
- **AI persona:** the local language model (Qwen3.6-27B) given one real customer's facts and asked to answer an offer
  as that person, in one moment. Its instructions are the **card**. A persona is not the customer and its words are not
  the customer's.
- **Card v6 + R1 line:** the card used in the 2010 test: the customer's real fields; a **synthetic** money background,
  bank habits and staff notes written by this project's generator (the judge wrote the note templates); research-based
  tendencies; and one line with the customer's real history with earlier campaigns (added in refinement round R1).
- **Moment:** when the offer arrives (date in the customer's real call month and year, hour, what they're doing, days
  since pay, balance that day), sampled by code from the synthetic background.
- **Answer:** the persona's thought in its own words, and where it stopped: didn't understand, a deal-breaker (which),
  not interested, or would consider it.
- **The 2010 test (E8):** the one real test, run once on 2 December under rules written beforehand. The forest came
  within 7 points of 2010's real yes-rate; **the AI persona layer did not help**: its answers ranked customers at about
  chance (AUC 0.52, where 0.5 is chance) and made the forest's predictions worse.
- **Recorded:** generated once on the owner's Mac, hashed, and shipped as data. The site never calls a model.
- **The judge** (Claude) writes plans, tests and reference code and reviews; **the local coder** (Qwen3.6-35B) writes
  the production code from briefs; **ReelSaver** is the owner's other app that shares the Mac's model.

## 1. GitHub and hosting check (before naming branches, check the real state)

| Item | State on 2026-12-03 |
|---|---|
| Default branch | `main`; PRs #1–#4 merged, none open |
| Old branches | `m3-closeout`, `m4`, `fix/try-phone-speed` are merged (safe to delete on the owner's word); `spike/1a` |
| Cloudflare | Production from `main`; a preview per branch |
| Branch protection | Not available on this plan; the judge pushes only after CI passes and confirms CI after each push |

## 2. What M5 delivers

The story's **turn**. The Big Idea: *an algorithm learns from past data who is likely to say yes but can't see the
person, so AI simulates each customer, from who they are, their situation and the moment, to understand how they might
respond.* Chapter 3 shows what that looks like, and what it is not.

| Chapter | In M5 | Later |
|---|---|---|
| 3. What the numbers can't see | Built (section 3), from answers already recorded (section 5) | — |
| 7. How it's built | New rows: the AI layer (model, card, where the answers come from, check results, answers left out) | — |
| 4, 5 | Unchanged | The rejection map (why personas refuse) on chapter 4; the offer builder, "whom to contact" (decision B), user-edited assumptions and the interview-only live mode `make live` on chapter 5 (M5b) |

**The claim is understanding, not prediction**, stated at the top of the chapter, not only at the end.

## 3. What the page shows

For the chosen type (`?type=`; without one, the same rule as chapters 4–5: the type with the highest real yes-rate):

1. **Question, lede, and the honest line, together at the top.** The lede is the approved placeholder text. Beside it:
   "These are AI personas, not the customers' own words. They help explain why someone might say no; they don't
   predict who will. In 2010 their answers didn't tell who really said yes (chapter 6)."
2. **One call, four customers.** The bank's plain call script, word for word (the same terms as chapters 4 and 5's example offer: 3 months,
   2%, from EUR 100). Then four customers of this type, each a short card: age, job, family, loans and earlier campaigns
   (**Real**); the forest's estimate as "the algorithm's estimate: 14% chance of a yes" (**Real model**), beside the
   type's real yes-rate; and the persona's first answer, labelled "AI persona of customer #n, not their words"
   (**AI-inferred · Recorded**). No pairing of a score with an answer as if one corrected the other.
3. **The same persona, three moments.** Under each customer, a closed "Three moments": the persona met the same call on
   three sampled days (the moment in one line, then the answer). The moments are sampled; the variation shows how
   circumstances change an answer, not how real people vary. The forest's estimate is the same for all three.
4. **What the persona was told.** A closed "Show the card": the full card text, each part badged (table in section 4),
   with "the money background, habits and notes are synthetic, written by this project's generator".
5. **So what.** One line for a product manager: "Read the reasons, not the verdicts: the most common reason is the next
   thing to test with real customers." Hand-off to chapter 4 (unchanged).
6. **Footer.** "Recorded 2 December 2026 with Qwen3.6-27B, card v6 + R1 line, before the 2010 data was opened. How the
   answers were checked: chapter 7."

An answer that fails a check (section 5) stays in its place as "Left out: not in English" (or its reason), never
replaced by another.

## 4. Data: `persona.json`

- **Schema** `site/schemas/persona.schema.json` (added to `gen-types.mjs`'s list); a contract test as for the others.
- **Per type:** the four customers (id, real fields, forest estimate, membership), the card split into parts, and the
  three answers (moment text, thought, stopped-at, deal-breaker, check result, left-out reason). Plus the call script,
  the recording facts for the footer, and the check totals for chapter 7.
- **Card parts and badges**, by the card's own sentences: "You are a real bank customer… years old… working as…" Real;
  "Your money…", "Your loan payments…", "You have savings…", "You carry…", "You paid…", "The bank has no record…"
  Synthetic; "You are comfortable / not comfortable with financial terms…" Synthetic (inferred from real education and
  synthetic habits); "You consider offers…" (the caution tier) Synthetic; "Your habits with the bank…" Synthetic;
  "Recent contacts… as its staff noted them" Synthetic (generator, judge-written templates); the earlier-campaigns line
  Real; "What is known about people like you…" Research; the closing instructions Instruction. A test fails if any
  sentence matches no rule.
- **The export guard** (`spike/src/site_export/cli.py`, extended, not duplicated): persona.json joins `DATASETS`;
  the 2010 check reads its customer ids; a new check fails on any hidden-trait column name, `p_accept`, `truth` or a
  `group` other than "2008-09".
- **Budgets** (`site/scripts/check-budgets.mjs`, gzip): persona.json gets its own line (≤ 40 KB gzipped), is left out
  of the chapter 1–2 data sum, must not be named in the first load, and `Persona.tsx` joins the lazy-chunk list.

## 5. The answers: already recorded, chosen by a rule fixed now

**No new model run.** The 2010 test recorded the persona layer's answers for 2,058 randomly chosen 2008–09 customers
too, three moments each, on the same plain call: **6,174 answers**, committed and hashed before 2010 was opened
(`reports/e8/decisions_2010_run.jsonl.gz`, cards in `reports/e8/cards_2010_run.jsonl.gz`, both with `group`). Only the
`group == "2008-09"` rows are used; no 2010 row reaches the site. So the page shows exactly the layer that was tested,
with the offer chapters 4–5 use, and nobody chose answers after seeing them.

**Which four customers per type (decided before reading any of these answers):**
1. Start from the 2,058 recorded 2008–09 customers; remove every customer used in any pilot
   (`reports/pilots/*/results.jsonl` and `part_b.jsonl`), since prompts were tuned on some of them.
2. Type = highest membership (`generated/simulator/memberships.csv.gz`). Each type has 44–346 recorded customers.
3. Keep the type's 40 most typical (highest membership; ties by lower customer id).
4. Among those 40, take the customers nearest the 12.5th, 37.5th, 62.5th and 87.5th percentiles of the forest's
   estimate (ties by lower id), so the four run from a low to a high estimate.

**Checks** (`persona/answer.py`; run on all 6,174 for chapter 7's totals, and on the 120 shown):

| Check | Fails when |
|---|---|
| Format | a gate is missing, or the thought is empty |
| Gate order | the recorded answer needed the 2010 run's repair (`chain_violations` not empty) |
| Language | the thought contains ã, õ or ç, or two or more of: não, entendo, dinheiro, isso, prefiro, conta, agora, está, você, muito, pero, dinero |
| Facts | a euro amount in the thought is not within 5% of an amount in the card, the moment or the call script |

**Hand check (judge, all 120 shown answers), criteria fixed now:** an answer is left out if it states a fact about the
person not in the card or moment (children, other income, other debts, a different payday), or a figure that isn't the
given figures or simple arithmetic on them (sum, difference, a stated rate or term). Automated and hand exclusions are
counted separately on chapter 7, with one left-out example.

The 2010 run retried a malformed reply up to three times with new seeds; chapter 7 says so with the count from the
run's log.

## 6. Code

Production code by the local coder, tests first; no new model code (that waits for `make live`, M5b):

- `spike/src/persona/select.py`: the section 5 rule. `spike/src/persona/answer.py`: the checks.
- `spike/src/site_export/persona.py`: builds persona.json from the committed files, splits cards into badged parts.
- Site: `data/personaData.ts` (lazy, like `typesData.ts`), pure modules, `chapters/Persona.tsx` (also loads
  `typesData` for the type rule), `chapters.ts` marks chapter 3 built; `TypePicker`'s comment covers chapter 3.

## 7. Done when

- persona.json passes its schema, the export guard and its budget; CI re-export matches the committed file.
- The selection is reproducible from committed files (a test re-runs it).
- Chapter 3: unit and end-to-end tests; axe 0 serious; Lighthouse on every route at the CI bar (accessibility ≥ 95,
  performance ≥ 90, best practices ≥ 95; phone and desktop); `ui-audit` pass, including a phone read of the whole page.
- Chapter 7's new rows cite their files.
- **Story audit rerun:** the scripted check passes, and a fresh reader's one-line summary of chapter 3 says the AI
  explains why someone might say no and does not predict who will.
- CI green on `m5`; PR open for the owner. The judge merges only when the owner asks.

## 8. Briefs (5, local coder; tests and references by the judge)

| # | Brief | Kind |
|---|---|---|
| B-056 | `persona/select.py` and `persona/answer.py` | Python |
| B-057 | `site_export/persona.py`, schema, export guard, budget lines | Python + schema |
| B-058 | `personaData.ts` and the pure modules (a type's customers, answers by moment) | TypeScript |
| B-059 | `Persona.tsx`: sections 1–6 | React |
| B-060 | Chapter 3 built, end-to-end tests | TypeScript |
| — | Copy (`story.json`, `model-card.json`), the hand check, ui-audit, story audit, Lighthouse | Judge |

## 9. Decisions for you

| # | Question | Recommendation |
|---|---|---|
| **M5-1** | Chapter 3 only. The offer builder, "whom to contact", user-edited assumptions and `make live` move to a following milestone, M5b | **Approve.** Chapter 3 is the story's turn and the one place the story still reads as a promise. The offer builder needs a large new recorded run per example offer |
| **M5-2** | Use the answers the 2010 test already recorded for 2008–09 customers, not a new run | **Approve.** It's exactly the layer that was tested, on the same offer as chapters 4–5, recorded before 2010 was opened, so no one could pick answers. No model time, no redo rules |
| **M5-3** | A failing answer is shown as "Left out: (reason)" in its place, never swapped for a better one | **Approve.** Honest about the AI's flaws (one of the first answers is in Portuguese) |
| **M5-4** | The honest line ("not their words; explains, doesn't predict; 2010") sits at the top, beside the lede | **Approve.** A reader on a phone may never reach the bottom |
| **M5-5** | E2 (do the persona cards recover the patterns planted in the synthetic data?) and E7 (do personas accept and refuse offer variants as the known answers say?) move to chapter 6 in M6, described from the pilots already run, with no winner called | **Approve.** Without real behaviour data, matching our own synthetic answer key proves little (the rule set on 2026-11-30) |

## 10. Risks

| Risk | Answer |
|---|---|
| The four of a type all say no (the personas were stricter than real people: about 20% passed vs 52% yes in 2010) | Expected and disclosed: the copy doesn't promise a yes; chapter 6 explains the strictness |
| Many shown answers fail the checks | They stay visible as "Left out"; chapter 7 gives the rates. If more than a quarter of a type's answers are left out, the judge reports it to the owner before the PR |
| A reader takes a persona for a real person | "AI persona of customer #n, not their words" on every answer; the honest line at the top |
| The page is long on a phone | Moments and cards are closed by default; the ui-audit reads the whole page at 375 px |

## 11. Not in M5

The offer builder, decision B, user-edited assumptions, `make live`, the rejection map (M5b). Chapter 6 (M6). Any new
card or model run.

## 12. What changed after the review (v1 → v2)

| Finding | Change |
|---|---|
| The layout read as personas correcting the forest (design, blocker) | No score-vs-answer pairing; the estimate is context; the honest line at the top; "three moments" framed as sampled circumstances |
| The redo rule contradicted the unchanged card; hidden retries (design, blocker; major) | No new run at all (M5-2); retries disclosed |
| Card parity against an ignored file; pilots' cards are other versions (readiness, codebase, blockers) | No card builder: cards come from the committed, hashed file |
| Run output never named; moment code ambiguous (readiness, blockers) | The answers are the committed 2010-run file; its moment function is the one used |
| 2010 leak guard only covers types.json (codebase, blocker) | `cli.py` extended: persona.json ids, hidden fields, `group` |
| Too much build: module promotion, themes, 12 briefs (zoom-out) | 5 briefs; refusal themes and levers moved to M5b's rejection map |
| Undefined terms (comprehension) | Section 0 rewritten; E2, E7, decision B, `make live` defined |
| Budgets in gzip; schema location; `shownType` needs types data; forest estimate read as an observed rate (codebase) | Section 4 and 3.2 corrected |

## 13. Status (2026-12-03)

Built on branch `m5`: B-056 to B-061 (B-060a fixed one dropped word), all by the local coder, each identical to the
judge's reference. Every gate passes (Python 476 tests, site 346 unit and 54 end-to-end, budgets, Lighthouse 14/14,
ui-audit, story check). The hand check left out 12 of the 120 shown answers; with the automated checks, 28 of 120 are
left out, and three types pass the plan's "more than a quarter" line (type 4: 5 of 12; types 1 and 9: 4 of 12), which
the judge reports to the owner with the PR. Process slips logged: F-016 (a final run that could not pass) and B-060's
loose test; both prevention rules are in `coder-brief`.

