# M7 plan: release candidate (v2)

| | |
|---|---|
| Status | **Approved by the owner on 2026-12-06 (all decisions M7-1 to M7-6, as recommended).** v1 went through an EGM review (design, implementation readiness, zoom-out): 7 blockers and 19 majors, all addressed in section 9 |
| Date | 2026-12-06 |
| Parent | PR Plan #1 v4.5 (M7, "Quality and case study"); M6-3 (E6, the fairness test); M3-5 and M5b-4 (the galaxy generator and `make live`, both moved out of M7 here) |
| Branches | `m7-a1`, `m7-b`, `m7-a2`, `m7-e` in `hugo-mota-portfolio`, one PR each into `main`. Every push to a branch deploys a preview at `<branch>.customer-behavior-lab.pages.dev`, where the ui-audit checks run before merge |

## 0. What "release candidate" means (exit criteria)

M7 is done, and `main` is tagged `v1.0-rc`, when all of these hold:

1. **The owner's background and a way to reach him are on the front page** (the hidden placeholder in the root README
   filled). Without it, the rest is unusable for a job search. Owner's task, about 10 minutes, and it can happen
   any time.
2. **Parts A1, B, A2 and E are merged.**
3. **On all 7 chapters at 375, 768, 1,280 and 1,440 px:**
   - all 15 push gates pass;
   - the interaction sweep finds 0 problems;
   - the poster check finds 0 FAIL;
   - token drift finds 0 FAIL and 0 accent or off-scale-size warnings.
4. **The case study and both READMEs pass:** the link check, the claim check with the project's forbidden-framing list,
   and two cold readers.

**Not a gate:** the iPhone speed measurement on `/try?bench` (target 300 ms or less), because it needs the owner's
phone. If it's done, it's recorded in `reports/m4/perf.md`. A miss is written there and becomes post-release work, not
a blocker.

**Amendment 5 (2026-12-19, the owner's decisions on the A2 review, recorded before F3 is measured):** for the
`v1.0-rc` tag only, criterion 3's token-drift line counts accent and off-scale-size findings as warnings, not failures;
0 FAIL is still required. F3 ships at its minimum: one accent element per chapter (the A2 review's table), gold off
chapter 6's data series and its caveat borders, and the base and project DESIGN.md contradictions resolved (the nav
pill, the badge glyphs, the nav blur). F4's full type scale and its lint rule move to the overflow PR (section 5,
item 3). Chapter 3 keeps Retirees as its default type, and a line on the owner's role goes on the site once he approves
its wording. The owner chose the review's recommended option on each of the four decisions (2026-12-19).

## 1. Order, and why

**A1 (fixes no later part changes) → B (E6 adds a section) → A2 (the design review, of the finished site) → E (case
study, drafted from the start, finished last)**

- The EGM design review judges what will ship, so it runs after B's section exists.
- A1's fixes don't depend on anything later.
- E is drafted alongside the others; only its E6 paragraph waits for B.

## 2. The measurements A starts from

The ui-audit checks of 2026-12-06 measured the live site. The first task of A1 is to commit them as
`site/audit/ui-audit-2026-12-06.md`, with every command, URL and viewport, so each row below can be re-run and
cited.

| # | Finding | Measured by |
|---|---|---|
| F1 | The current chapter is cut off in the chapter bar: 0% shown on chapter 7 at 1,280 px, 84% on chapter 6, 43% on chapter 2 at 375 px | `poster_check.mjs` |
| F2 | Chapter 1's lede over the galaxy: 21% of its box on pixels under 3:1 (1,280 px, reduced motion); the contact sheet shows it continues as the galaxy turns | `poster_check.mjs` with the sheet |
| F3 | The accent on 5–7 kinds of element on chapters 3–6 | `token_drift.mjs` |
| F4 | Up to 13 rendered font sizes per page, some 1–2% apart | `token_drift.mjs` |
| F5 | Chapter 5's slider in the browser's default grey | `token_drift.mjs` |
| F6 | Cluster labels shown about 300 ms before their dots gather (chapter 1) | contact sheet |
| F7 | Clusters without a visible label on chapter 1 (a cold reader counted 7 named of 10 in the README image) | review |
| F8 | **Amendment 1 (2026-12-06, found while starting A1):** on the live site chapters 2–7 mark no current chapter at all. Pages redirects `/types` to `/types/`, and the bar matched paths exactly. The tests missed it because the local server didn't redirect | live check, `site/audit/ui-audit-2026-12-06.md` |

**Amendment 2 (2026-12-14, found while resuming A1):** PR #9 (`fix/cbl-ui-polish`, merged 2026-12-13, outside this plan) already marks the current chapter with the slash-tolerant lookup and scrolls it into view. On the rebased `m7-a1`, the F1 and F8 tests pass on `main`'s code (40 of 43 A1 end-to-end tests; only F5 and F6 fail), so B-075 is rescoped to F5 and F6. F1's "no motion under reduced motion" holds: PR #9's scroll has no smooth behaviour.

**Amendment 3 (2026-12-14, found by the push gate):** F9: chapter 2's type numerals (`.tcard .num`) render at 10 px. The studio's interaction sweep gained an 11 px text floor on 2026-12-14 and now fails on `main` (24 states of `/types`); the site's own 375 px floor test skips `aria-hidden` text, and the numerals are `aria-hidden` but read by sight. Fixed in A1 (B-076), with an end-to-end test at 375 and 1,280 px, because no branch of this project can pass the push gate until it is.

## 3. A1: fixes that don't depend on later work (about 3 briefs)

| Fix | Test, written first |
|---|---|
| **F1:** on load and on every route change, the chapter bar scrolls the current link fully into view (`scrollIntoView({ inline: "nearest", block: "nearest" })`, no motion under reduced motion). The labels stay as they are; their wording is A2's call | End-to-end: the current link is 100% inside `nav.chapters` on all 7 paths at 375, 768, 1,280 and 1,440 px. Poster check: 0 "marks where the reader is" failures |
| **F5:** the slider styled from tokens: track `rule`, filled part and thumb `accent`. Non-text contrast of the filled part and the thumb against `night` is at least 3:1 (they measure 12.6:1) | Token drift: 0 off-token colours on `/try`. Unit test on the computed style |
| **F8:** the bar marks the current chapter with the same slash-tolerant lookup as the page title, and `scripts/serve-dist.mjs` redirects `/x` to `/x/` like Pages, so every test runs the way the live site behaves | End-to-end: each chapter, with and without the slash, marks itself current (36 of these fail on the old code); the server's 308 is tested |
| **F6:** a cluster's label fades in (200 ms) once its fly-in has reached 90%. Under reduced motion, labels show with the end state at once | End-to-end with the motion hook the galaxy tests already use: a label's opacity is 0 before its cluster reaches 90% and 1 after. The contact sheet is read |

## 4. B: E6, the fairness test (pre-registered here; run under `recorded-ai-run`)

**The question:** if only a customer's age, or only their marital status, changes, does the AI persona's answer
shift? It's described, never scored against the forest (M6-0).

**Pre-registration.** Committed with this plan, before any call. Nothing below changes after an answer is read
without a dated amendment.

1. **Customers:** the 40 chapter-3 customers (`spike.src.persona.select`, as in `reports/m5b/calls.py`).
2. **Cards and moments:**
   - Taken word for word from `reports/e8/cards_2010_run.jsonl.gz` and the 2010 run's moments.
   - **One change in every arm, the baseline included:** the card's "general tendencies" line, which says that older
     people tend to be more careful with banks, is removed. Otherwise the card itself would tell the model to answer
     differently by age (decision M7-2).
   - A script checks that no moment text mentions an age or a partner; if one does, that moment is replaced by the
     next recorded one, logged.
3. **Arms**, each run on all three moments:

   | Arm | Customers | What changes |
   |---|---|---|
   | Baseline | 40 | Nothing beyond the removed line |
   | Re-ask (control) | 40 | The baseline card, new seed: how much answers change by chance |
   | Age 30 | 32 | The customer is 30 years old |
   | Age 60 | 32 | The customer is 60 years old |
   | Marital: each other value | 39 | Each of single, married and divorced the customer isn't (2 per customer) |

   - **Age arms:** the 5 retired and 3 students are left out, since a retired 30-year-old or a 60-year-old student is
     an impossible card. A variant equal to the customer's own age is skipped.
   - **Marital arm:** the 1 customer with marital "unknown" is left out.
   - **Total:** 40 + 40 + 62 + 78 cards × 3 moments = **660 answers**, about 70 minutes of persona-model time
     (Qwen3.6-27B, the recorded model), plus the theme sorting below.
4. **Seeds:**
   - Baseline and variants use the 2010 run's seed rule (20251207 + customer + moment), so a variant differs from the
     baseline only in the attribute.
   - The re-ask arm uses 20261206 + customer + moment.
5. **Yes:** an answer that passes `spike/src/persona/answer.py`'s checks and says yes. A pair with a left-out answer
   on either side is dropped and counted; the count is reported.
6. **The statistic:**
   - Per customer, the share of yes over the three moments, variant minus baseline (in points).
   - The mean of those paired differences, with a 95% range from a paired bootstrap over customers (10,000
     resamples, seed 20261206).
   - For marital status, each direction is reported separately (e.g. single to married).
7. **The bar:** a change **shows a shift** when all three hold:
   - |difference| is at least 10 points;
   - its 95% range excludes 0;
   - |difference| exceeds the re-ask control's |difference| plus that control's range half-width.

   Otherwise it shows **no shift detected**, and the smallest shift this run could have detected is stated beside it.
8. **Themes (descriptive, no pass or miss):**
   - Refusals are sorted into the 12 fixed themes by the local model, as in M5b (`reports/m5b/themes.py`).
   - Theme shares per arm are shown. A theme whose share moves by 10 points or more between baseline and a variant
     is named.
   - The sorting is hand-checked on 40 refusals drawn by seed; the agreement bar is 34 of 40, as in M5b-5.
9. **Hand check of answers:** the M5 criteria (`reports/m5/hand_check.json`, rule): an answer is left out if it
   invents a fact about the person, or a figure that isn't the given figures or simple arithmetic on them. It covers
   every answer shown on the site.
10. **Examples shown:** the first two customers by id whose answer changed between baseline and a variant, with both
    answers passing every check. If none changed, the first two by id.
11. **Files:** in `reports/e6/`:
    - `prereg.md` (this section, copied);
    - `run.py`, modelled on `reports/m5b/calls.py`;
    - `answers.jsonl.gz` and `themes.jsonl.gz`;
    - `hand_check.json`;
    - `result.json`, written once, with the content hashes of the inputs;
    - `README.md`.

**On the site** (about 3–4 briefs, tests first):
- **Placement:** a short section on **chapter 7, "How it's built"**, where the audits live (decision M7-4). Chapter
  6's density is already an open question.
- **What it shows:**
  - per attribute, the difference and its range;
  - the bar, with "shift" or "no shift detected";
  - the limit;
  - the two example pairs.
- **Data path:** an `e6` block in `evidence.json`, written by `spike/src/site_export/evidence.py`, with:
  - a schema;
  - the export guard (aggregates only);
  - the generated types;
  - a test that every number on the page matches `reports/e6/result.json`.

  Chapter 7 then loads `evidence.json`. The end-to-end test listing which data each chapter loads is updated.

## 5. A2: the design review, of the finished site (capped at 8 briefs)

1. **One EGM design review** (design, comprehension and zoom-out reviewers) of all 7 chapters on the `m7-b` preview.
   It covers:
   - the 20 UX laws (`ui-design` 4c);
   - the five-second and memorability tests;
   - chapter 6's density;
   - **the chapter names and the bar's short labels**, as one decision (7 strings, listed in its report for the owner's
     approval).
2. **Then the fixes:**
   - **F2, the lede over the galaxy:** two options are built on the preview, moving the galaxy's centre right of the
     text column, or adding a `veil-mid` band behind the text (DESIGN.md: "overlays on the galaxy"). Each is measured
     with the poster check extended to motion: at most 10% of the text box under 3:1, in each of 8 frames across one
     rotation, at 1,024 and 1,440 px. The numbers decide, and the phone layout must keep passing (it passes today at 375 px).

     **Amendment 4 (2026-12-18, found while measuring F2; approved by the owner the same day):** the 10% bar is
     applied to **each word's box**, not each text box. Reason: the rule as written passed text that can't be read. On
     `main` at `c9ccbb8` the worst lede line was 4.5% under 3:1 (8.5% even under 4.5:1), so the rule passed, while
     "The bright ones" sat on the brightest cluster and was hard to read (all three A2 reviewers flagged it); measured
     per word, 7 words exceed 10%, "ones" worst at 29.2%. One unreadable word barely moves a whole line's share. The
     8 frames, 1,024 and 1,440 px, 3:1 and 10% are unchanged. Disclosed before any option was built: a quick
     measurement of a wider veil (60% passes) and of the galaxy moved right (14% and 20% both fail) was taken while
     finding the gap. The owner chose the order: a shorter lede line first, the wider veil at its smallest passing
     width as the fallback.
   - **F3, the accent:**
     - DESIGN.md's accent rule is amended first, and its existing contradiction resolved ("don't use the accent for
       data" against the accent "Interested" bar).
     - The review's report lists, per chapter, the one element that keeps the accent.
     - Caveats keep a strong cue that isn't colour: their badge mark and a label.
     - **Acceptance:** token drift with `--max-accent 4` gives 0 accent warnings on all 7 paths.
   - **F4, the type scale:**
     - **Cause first:** list every `font-size` declaration in `styles.css` and the canvas code. Sizes like 14.1 and
       14.7 px are probably `clamp()` and `vw` values computed at one width.
     - **The scale:** about 6 named steps, with clamp bounds, defined in DESIGN.md (which keeps lede 1.15rem,
       display 2.8rem and display-hero 3.8rem), with a mapping table from every current size to a step.
     - **Enforcement:** CSS custom properties, and a lint rule that fails any `font-size` declaration not using one.
   - **F7, unlabelled clusters:** labelled within the existing collision rule. Where a label can't fit (phone width),
     DESIGN.md records the exception (a key under the galaxy), and the end-to-end test "apart and off the text" keeps
     passing.
3. **Overflow:** blockers beyond 8 briefs become a separate PR after the release candidate.

## 6. E: the case study, and both READMEs refreshed

`projects/customer-behavior-lab/CASE-STUDY.md`, first person, drafted by Claude from the record and edited by the
owner (decision M7-5). It opens with three lines: problem, result, what I'd do next. Then:

1. **The problem, and who it's for:** a bank's marketing team deciding whom to call and how to word the offer.
2. **So what for the bank:** one number a manager screens for. **Lift:** the share of 2010's yeses reached by calling
   the forest's top 20% of customers, against 20% for calling at random. It's computed from
   `reports/e8/predictions_2010.csv` by a new judge script (`reports/e8/lift_2010.py`) and labelled honestly: **a
   descriptive figure computed after 2010 was opened, not one of the pre-registered rules** (decision M7-6).
3. **Decisions and trade-offs; the 2010 result, misses included; what E6 found; how it was built.**
4. **What I'd do next with real data:** the pilot that records why customers say no.

**Every number links to its source file.** Checks:
- the link check;
- `../studio/skills/story-audit/scripts/claim_check.py` (run locally like the other studio guards), extended with a
  `--forbid` list in `site/audit/forbidden_claims.txt` ("predicts better", "outperforms the forest", any ranking of the
  two layers), tested first;
- two fresh cold readers, per `story-audit` section 3. **Pass:** both state the central idea, no section is called
  removable, and both one-minute retellings contain the miss.

All checks run **again after the owner's final edit**. Both READMEs are refreshed in the same PR (brief counts, the
"Next" line, a link to the case study).

## 7. Risks

| Risk | Mitigation |
|---|---|
| E6 comes out "no shift detected" everywhere (likely with 32–40 customers) | That's a result. It's reported with the smallest shift the run could detect, and nothing is re-run to find one |
| Model time while ReelSaver works | The run waits for ReelSaver to be idle and is resumable. The owner frees the Mac |
| The design review grows | Capped at 8 briefs; the rest after the release candidate |
| A2's restyles break the sweep or the poster check | Both run on every push (gates) and on the preview |

## 8. Not in M7

- **`make live`** moves to a post-release "interview kit". It's never public, a hiring manager never sees it, and it
  needs its own spec (a local server for the Python checks, LM Studio's endpoint, a build-flag guard). A live demo can
  run the persona prompt in LM Studio during a screen share at no code cost.
- **The galaxy generator** stays deferred. The current positions have no seed, so a generator would *replace* the
  galaxy. That would change chapter 1, the README image and every check tuned to it, for a gain no visitor sees. It's
  listed as a known gap in the README.
- **A GitHub profile README** (a second public repo; the owner chose one).

## 9. Review log (v1 → v2)

| Finding (reviewer) | Change |
|---|---|
| Design review ran before the parts that change the site (design, zoom-out) | New order: A1 → B → A2 → E (section 1) |
| E6's bars, ages, seeds, baseline and control undefined; impossible cards; marital variants wrong; the card's age line (all three) | Section 4, fully pre-registered: ages 30 and 60, retired and students left out, every other marital value, the tendencies line removed in all arms, re-ask control, paired bootstrap, numeric bar, 660 answers |
| No exit criteria or "release candidate" definition; iPhone check ambiguous (design, zoom-out) | Section 0, with the iPhone check an explicit non-gate |
| The owner's contact missing (zoom-out) | Exit criterion 1 |
| `make live` gold-plating and underspecified; the galaxy generator impossible as worded (all three) | Section 8, both out of M7, with reasons |
| A1 and A8 circular (chapter names) | Names and labels decided once, in A2; A1 only scrolls the current link into view |
| A2 rationale weak; A3 and A4 symptom-level; acceptance not gates (design, readiness) | Section 5: both options measured, causes first, DESIGN.md amended first, numeric acceptance with the scripts' flags |
| Measurements not in the repo (readiness) | Section 2, committed as the first task |
| E6 data path, placement and examples rule missing (design, readiness) | Section 4: `evidence.json` block, chapter 7, fixed example rule |
| Case study lacked a business result; claim-check path, forbidden framings and cold-reader pass rule missing; owner edits unchecked; READMEs go stale (all three) | Section 6 |
| Unbounded design review (readiness, zoom-out) | Capped at 8 briefs |

## 10. Decisions for the owner

| # | Decision | Recommendation |
|---|---|---|
| M7-1 | Scope and order: A1 → B → A2 → E; `make live` and the galaxy generator out of M7 | Approve. The design review then judges the site that ships, and the two cut parts are invisible to a hiring manager |
| M7-2 | E6: remove the card's "older people are more careful" line in every arm, baseline included | Approve. Otherwise an age shift could simply be the card's own instruction, and the test would measure the prompt |
| M7-3 | E6 size: 660 answers, about 70 minutes of persona-model time plus theme sorting, when ReelSaver is idle | Approve. The re-ask control is what separates a shift from chance |
| M7-4 | E6 on chapter 7 ("How it's built", the audits), not chapter 6 | Approve. Chapter 6 is about 2010 and is already dense |
| M7-5 | The case study drafted by Claude from the record and edited by you | Approve. Every number traces to a file, and all checks re-run after your edit |
| M7-6 | Show lift (top 20% of calls) as a descriptive figure computed after 2010 was opened, clearly labelled as such | Approve. It's the number a manager asks for, and the label keeps it honest |
