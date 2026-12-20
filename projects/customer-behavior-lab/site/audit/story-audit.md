# Story audit, M7 part A2 (option A headlines), 2026-12-19

Pages audited: the build of b46561e (chapter names, role line, option A headlines, bar names), served locally.
Judge: Claude Code (Opus). Option A was decided by Claude on Hugo's delegation, 2026-12-19.

- [x] 1 Spine written; Big Idea approved by Hugo (approved earlier; the spine's chapter titles and answers updated tonight)
- [x] 2 Page text extracted; story_check.py passes
- [ ] 3 claim_check.py and copy_numbers_check.py pass on the copy (see section 2: older glyph fails; the numbers check passes apart from one non-figure, 2026-12-19)
- [x] 3b Model grade of the spine (calibrated): 5 of 6 pass, C6 fails. Copy grade not run
- [ ] 4 Three cold readers (three models): **fail** on both scorers
- [ ] 5 Five-second test: pending, Hugo's first look
- [ ] 6 Judge's reading: not done this round (the cold readers failed first)
- [x] 7 Report written

## 1. Spine changes tonight (`audit/story-spine.json`)

| Change | Why |
|---|---|
| Chapter titles and questions = the approved names | B-096 |
| Answers for persona, why, trust and built = the option A h1s | B-098 |
| Chapter 1's answer: "31,294 real customers fall into ten kinds of people" | It repeated chapter 2's answer (spine grade C5) |
| Three-minute story ends on the result ("held its overall level but not its ranking") | It ended on a pointer to chapter 6 (C4) |
| Protagonist line: the picked type travels in the link | Wording; C6 still fails (section 3) |
| Keyword "AI" became "AI persona" | `story_check` can't count a 2-letter word. A first swap to "algorithm" changed the meaning (the forest's word, not the "therefore") and was reverted; studio gap logged |

## 2. Scripted checks

| Check | Result | Evidence |
|---|---|---|
| `story_check.py` | PASS (warnings: long "sentences" are tables and lists without full stops) | `audit/story-check.md` |
| `claim_check.py` on the 7 pages and the README | FAIL: 23 glyph fails (the ◇ ✦ ● badges, the README's ©), all older than tonight; 0 fails in tonight's new copy | run 2026-12-19 |
| `claim_check.py` on `story.json` | 2 glyph fails, the same at HEAD before tonight | run 2026-12-19 |
| `copy_numbers_check.py` (studio fix reads TS tests) | 1 of 384 unpinned, a non-figure: "87.5th percentile" read as 87. Was 35 of 384 before `tests/figures-data.test.ts` and `e2e/figures.spec.ts` | run 2026-12-19 on fresh page text, tests in site/tests, site/e2e, spike/tests, scripts |

## 3. Model grade of the spine (Qwen grading Claude's spine, calibrated, 3 samples)

C1 to C5 pass 3 of 3. **C6 (one protagonist) fails 3 of 3**: the default type differs by chapter (chapter 3:
Retirees, decision 3; chapters 4 and 5: the type that says yes most often). Older than tonight. The options for Hugo
are in the morning batch; recomputing showed that for Retirees the phone call leads, so defaulting chapter 4 to
Retirees would contradict its h1. Record: `grades/story-spine.story-spine.json`.

Copy grade: not run. Its grader (Llama 70B, 43 GB) doesn't fit beside the loaded Qwen (37 GB) on 69 GB, and the judge
doesn't unload a model it didn't load. Advisory by Hugo's decision.

## 4. Cold readers (`audit/cold-reader.md`)

Three readers (Sonnet, Haiku, Opus), text plus still screenshots, same prompt (sha256 430570abc1cf).

| Question | Judge's score | Second scorer (Sonnet, strict) | Stands |
|---|---|---|---|
| 1 Central idea | 3 of 3 pass | 3 of 3 pass | **PASS** |
| 2 Chapter jobs | 3 of 3 pass (each chapter gets a job) | 0 of 3 (topics, not jobs tied to the idea) | **MISS** (stricter) |
| 3 Nothing removable | 0 of 3 (chapter 2 named by readers 1 and 3, chapter 4 by reader 2) | 0 of 3 | **MISS** |
| 4 One minute ends on the answer | 0 of 3 (two end on weak spots, one on the next step) | 0 of 3 | **MISS** |
| 5 Find chapter 5 from the bar | 0 of 3 from the bar alone | 0 of 3 | **MISS** |

Baseline, the same test on main (1f39e72, before tonight): same three models, same prompt, same kind of material, same
strict scorer (`audit/cold-reader-baseline-main.md`).

| Question | Main 1f39e72 (strict) | Tonight (strict) | Option A made it worse? |
|---|---|---|---|
| 1 Central idea | PASS, 2 of 3 | PASS, 3 of 3 | No (one reader better) |
| 2 Chapter jobs | MISS, 0 of 3 | MISS, 0 of 3 | No |
| 3 Nothing removable | MISS, 0 of 3 (ch4 twice, ch2 once) | MISS, 0 of 3 (ch2 twice, ch4 once) | No |
| 4 One minute ends on the answer | MISS, 0 of 3 | MISS, 0 of 3 | No |
| 5 Find chapter 5 from the bar | MISS, 0 of 3 (every short name shown, but "Try it" doesn't say "offer"; found by elimination or the heading) | MISS, 0 of 3 (numbers only) | No, the same miss; the Chapters menu is the fix being built |
| 5 rerun with the Chapters menu (B-101): bar plus one click | — | 2 of 3 Claude readers pass; the different-family reader (Qwen, text only) missed (`audit/cold-reader-q5-menu.md`) | — |

So the FAIL is older than tonight: questions 2 to 5 missed on main too. Main's reader 3: "no single line on the site
says it" (the central idea); tonight's option A headlines state each chapter's answer as a claim.

What option A caused, and what was done:
- **Chapter 4's h1 "8 of 10 types" wasn't visible on the page** (reader 1; reader 1's one-minute pitch ends on it).
  Fixed in B-100: the lede opens "Whatever offer you build below, app push or SMS gets the most yeses for at least 8
  of the 10 types. The bars show one type at a time." Pinned in `tests/headlines.test.tsx`.
- **Question 5 is the bar change (B-097/B-099), not option A**: in still frames only the current chapter shows a name.
  The hover and focus labels exist and pass e2e, but a reader scanning the bar can't see them. This was one of the
  conditions for accepting the bar change, and it fails.

Older than tonight: chapter 2 overlapping chapter 1 (readers 1 and 3), chapter 4 overlapping chapter 5 (readers 2 and
3), chapter 6's density, "Missing-data group" not explained, chapter 7's last line pointing back to chapter 6.

## 5. Five-second test

Pending: Hugo's first look.

Result: FAIL (cold readers miss questions 2 to 5 on the stricter score; spine grade C6; claim_check glyph fails older than tonight; the bar condition of the chapter-bar change fails)

---

# Previous round (kept as it was at HEAD)

## Story audit (previous round)

**Big Idea** (approved):
> An algorithm learns from past data who is likely to say yes but can't see the person, so AI simulates each customer, from who they are, their situation and the moment, to understand how they might respond.

**ABT:** And A bank's history shows who said yes, and an algorithm trained on it predicts who is likely to say yes next **But** it only learns from the past: it can't see the person, why they say no, or how they would react to a new offer **Therefore** AI simulates each customer as a persona, from who they are, their situation and the moment, to understand how they might respond, with every layer labelled and tested on a year no model saw

| Check | Result | Detail |
|---|---|---|
| Big Idea is one sentence, a claim, ≤ 40 words | ✅ pass | 37 words, 1 sentence(s) |
| ABT has and, but, therefore | ✅ pass | all three written |
| Spine names its three-minute | ✅ pass | A bank's history shows who said yes to past offers, and an algorithm trained on it can rank 31,294 real customers by how likely they are to say yes. But an algorithm only knows the past and the numbers: it can't see the person, why a likely customer still says no, or how they would react to a new offer, channel or moment. So the lab gives every customer an AI persona built from who they are (real bank data), their situation (a synthetic financial background) and the moment the offer arrives, and lets each one answer in their own words. A simulated message history then tests channels across 200 possible futures. Every layer stays labelled, and chapter 6 tests all of it on a year no model saw. |
| Spine names its audience | ✅ pass | A hiring manager or product leader reading a PM portfolio, on a phone or laptop |
| Spine names its action | ✅ pass | Understand what an algorithm can and can't know, and how AI personas fill the gap, without mistaking a simulation for a prediction |
| Spine names its protagonist | ✅ pass | the persona type the reader picks in chapter 1 or 2, carried through every chapter |
| Owner approved the Big Idea | ✅ pass | yes |
| Ch 1 Meet them: page text found | ✅ pass | story-text/01-type-6.txt |
| Ch 1 Meet them: its question is on the page | ✅ pass | Who are the bank's customers? |
| Ch 1 Meet them: serves the Big Idea (uses a keyword) | ✅ pass | yes, real |
| Ch 1 Meet them: has a role in the arc | ✅ pass | setup |
| Ch 1 Meet them: hands off to the next chapter | ✅ pass | looked for: Ten kinds of people, chapter 2, /types |
| Ch 1 Meet them: tension (Olson) | ✅ pass | 1 contrast(s), 1 and(s), 192 words |
| Ch 2 Ten kinds of people: page text found | ✅ pass | story-text/02-types-type-6.txt |
| Ch 2 Ten kinds of people: its question is on the page | ✅ pass | Who says yes? |
| Ch 2 Ten kinds of people: serves the Big Idea (uses a keyword) | ✅ pass | past, yes, real |
| Ch 2 Ten kinds of people: has a role in the arc | ✅ pass | setup |
| Ch 2 Ten kinds of people: hands off to the next chapter | ✅ pass | looked for: What the numbers can't see, chapter 3, /persona |
| Ch 2 Ten kinds of people: tension (Olson) | ✅ pass | 1 contrast(s), 2 and(s), 236 words |
| Ch 3 What the numbers can't see: page text found | ✅ pass | story-text/03-persona-type-6.txt |
| Ch 3 What the numbers can't see: its question is on the page | ✅ pass | Why does a 30% customer still say no? |
| Ch 3 What the numbers can't see: serves the Big Idea (uses a keyword) | ✅ pass | past, yes, persona, ai, real |
| Ch 3 What the numbers can't see: has a role in the arc | ✅ pass | turn |
| Ch 3 What the numbers can't see: hands off to the next chapter | ✅ pass | looked for: Why they say yes or no, chapter 4, /why |
| Ch 3 What the numbers can't see: tension (Olson) | ✅ pass | 1 contrast(s), 3 and(s), 115 words |
| Ch 4 Why they say yes or no: page text found | ✅ pass | story-text/04-why-type-6.txt |
| Ch 4 Why they say yes or no: its question is on the page | ✅ pass | Where does the offer lose people? |
| Ch 4 Why they say yes or no: serves the Big Idea (uses a keyword) | ✅ pass | yes, persona, ai, simulated, real |
| Ch 4 Why they say yes or no: has a role in the arc | ✅ pass | evidence |
| Ch 4 Why they say yes or no: hands off to the next chapter | ✅ pass | looked for: Try it, chapter 5, /try |
| Ch 4 Why they say yes or no: tension (Olson) | ✅ pass | 1 contrast(s), 4 and(s), 200 words |
| Ch 5 Try it: page text found | ✅ pass | story-text/05-try-type-6-seed-42.txt |
| Ch 5 Try it: its question is on the page | ✅ pass | What would my offer do? |
| Ch 5 Try it: serves the Big Idea (uses a keyword) | ✅ pass | simulated, real |
| Ch 5 Try it: has a role in the arc | ✅ pass | explore |
| Ch 5 Try it: hands off to the next chapter | ✅ pass | looked for: Can we trust it?, chapter 6, /trust |
| Ch 5 Try it: tension (Olson) | ✅ pass | 1 contrast(s), 3 and(s), 202 words |
| Ch 6 Can we trust it?: page text found | ✅ pass | story-text/06-trust-type-6.txt |
| Ch 6 Can we trust it?: its question is on the page | ✅ pass | Does it hold up? |
| Ch 6 Can we trust it?: serves the Big Idea (uses a keyword) | ✅ pass | persona, ai, simulated, real |
| Ch 6 Can we trust it?: has a role in the arc | ✅ pass | evidence |
| Ch 6 Can we trust it?: hands off to the next chapter | ✅ pass | looked for: How it's built, chapter 7, /built |
| Ch 6 Can we trust it?: tension (Olson) | ✅ pass | 0 contrast(s), 3 and(s), 84 words |
| Ch 7 How it's built: page text found | ✅ pass | story-text/07-built-type-6.txt |
| Ch 7 How it's built: its question is on the page | ✅ pass | What's real, what's synthetic? |
| Ch 7 How it's built: serves the Big Idea (uses a keyword) | ✅ pass | past, yes, persona, ai, simulated, real |
| Ch 7 How it's built: has a role in the arc | ✅ pass | appendix |
| Ch 7 How it's built: tension (Olson) | ✅ pass | 1 contrast(s), 18 and(s), 726 words |
| The protagonist runs through the story (≥ 80% of chapters) | ✅ pass | 'type' in 6 of 6 story chapters |
| The arc has a problem or a turn | ✅ pass | setup → setup → turn → evidence → explore → evidence → appendix |
| The story ends on a resolution, the reader's own exploration, or an appendix | ✅ pass | appendix |
| One name for 'customer type' | ✅ pass | no variants |
| One name for 'possible futures' | ✅ pass | no variants |
| One name for 'said yes' | ✅ pass | no variants |

## Tension by chapter (Olson's narrative index: contrasts per 100 'and's)

| Chapter | Role | Words | Contrasts | Ands | Index | Protagonist |
|---|---|---|---|---|---|---|
| Ch 1 Meet them | setup | 192 | 1 | 1 | 100 | yes |
| Ch 2 Ten kinds of people | setup | 236 | 1 | 2 | 50 | yes |
| Ch 3 What the numbers can't see | turn | 115 | 1 | 3 | 33 | yes |
| Ch 4 Why they say yes or no | evidence | 200 | 1 | 4 | 25 | yes |
| Ch 5 Try it | explore | 202 | 1 | 3 | 33 | yes |
| Ch 6 Can we trust it? | evidence | 84 | 0 | 3 | 0 | yes |
| Ch 7 How it's built | appendix | 726 | 1 | 18 | 6 | yes |

**Result: PASS** (scripted checks only; the cold-reader test and the judge's reading are sections 3 and 4 of the skill).

## Rounds (2026-12-03)

| Round | What changed | Scripted check | Cold reader (a new agent each time) |
|---|---|---|---|
| 1 | — (the site as M4 left it) | **Fail**: chapters 3 and 6 served no part of the Big Idea; the protagonist missing from half the chapters; "group" for "type"; no hand-offs | Central idea read as "types, then a channel simulator"; no "but"; chapter 2 "removable"; lost on unexplained names, milestone codes, the 2010 status |
| 2 | Owner's Big Idea; `story.json` hand-offs and placeholder teasers (B-049); one vocabulary; model-card fixes | **Pass** | The "but" now visible in chapter 3; still lost on "persona" meaning two layers, the placeholder header style, the rivers' unlabelled number |
| 3 | "Customer types" (persona means the AI layer only); placeholder headers and the rivers' column heading (B-050); chapter 1's hand-off; the reader got screenshots too | **Pass, no warnings** | Central idea: real types → a labelled simulation for the channel → AI personas for the "why" (chapter 3) → a sealed 2010 test (chapter 6). The idea's "therefore" is understood, but as a **promise**: chapters 3 and 6 are not built |
| 4 | Chapter 3 built (M5: B-056 to B-060a) | **Pass, no warnings** | Chapter 3 read as real content: "AI personas that explain a no in plain words, with a strong disclaimer that they don't predict anything". Lost on: the question's "30% customer" against customers rated 3–10%; a card whose first answer is left out looked blank, "like a bug"; the call's label ("the offer chapters 4 and 5 use") against chapter 4's "a different offer" |
| 5 | Chapter 3's question "Why would someone still say no?", a note on a left-out first answer, the call's label (B-061; `story.json`) | **Pass, no warnings** | Central idea: real data shows which customers say yes, AI personas suggest why a likely customer might still say no, the layers kept apart and labelled. Chapter 3: "the numbers can't explain a no, so AI personas give reasons… honest that they don't predict anything" (the M5 done-when). Lost on: "card v6 + R1 line" (jargon; removed from the footer afterwards); chapter 4's menu name; chapter 5's "come next"; chapter 6 empty, and chapter 3's line on 2010 read as a spoiler |
| 6 | Chapter 6 built (M6: B-062 to B-065), the owner's framing of the AI layer; chapter 3's top line | **Pass, no warnings** | Chapter 6 read as real content: "tests the algorithm on 2010: close on level, missed on ranking and type order; shows where the personas disagreed". Lost on: chapter names (menu vs heading), chapter 4's rates vs chapter 2's, chapter 6's density, and "about as often" understating the personas' disagreement where the algorithm was right (78% vs 71%; the wording was made exact afterwards). Read the neutral combined score as "made it worse" |
| 7 | M5b: the offer builder, whom to contact, chapter 3's calls, chapter 4's refusals | **Pass, no warnings** | Retells the whole arc and the AI as reasons with untested levers. Lost on: "whom to contact" said nothing at its default (every type "Contact, Robust" at 20; now starts at 10, B-071); chapter 3's and chapter 4's refusal shares counted different groups without saying so (chapter 4 now says it counts every recorded customer of the type); menu names vs headings and chapter 6's density (open, M7); "10 times" in chapter 2 checked and right (5.4% vs 54.8%) |

## Verdict (round 6, after M6)

**Scripted checks: pass. Cold reader: the story now has its ending.** Every chapter is built; the reader retells the
whole arc (who, how, why, and what held up) and the AI layer as reasons, not predictions. Open items for the owner:
chapter names that differ between the menu and the heading (accepted earlier, worth revisiting in M7); chapter 6's
density (a candidate for M7's design review); the reader's "made it worse" reading of the neutral combined score, kept
by the owner's decision (M6-0).

### Round 5's verdict (after M5)

**Scripted checks: pass. Cold reader: pass for chapter 3.** The fresh reader retells chapter 3 as the plan intends:
the AI explains why someone might say no and does not predict who will. What remains is the story's ending: chapter 6
(the 2010 test, M6) is still a placeholder, so the reader ends on "a method, not a finding". Chapter 3's line that the
personas didn't predict 2010 was read as a spoiler; it stays, by the owner's decision M5-4 (a reader must never take an
explanation for a prediction). Chapter 5's "come next" points to M5b's offer builder.

### Round 3's verdict (kept for the record)

**Scripted checks: pass. Cold reader: partial, for a structural reason.** The story now states the Big Idea's "but"
and "therefore" and every chapter hands off to the next, but the two chapters that pay the idea off (3, the AI personas;
6, the 2010 test) are M5 and M6. Until they exist, a reader takes away the built chapters, the types and the channel
simulation, and sees the AI layer as an IOU (round 3's word). That is expected at this milestone and is not fixable by
copy; the test is rerun when chapter 3 ships.

## Open, for the owner

| # | Finding (round 3) | Proposed |
|---|---|---|
| 1 | **"31,294 real customers" may overstate.** The data has no client id (`reports/data_quality.json`: "returning clients cannot be grouped"), so a row is a contact; "every point is a person" may count some people twice | **Decided by the owner (2026-12-03): "31,294 customers".** Chapter 1's heading drops "real" (the Real badge in the lede already says where it comes from); no footnote. Done in B-053, which also changed four "persona type" labels the scripted check couldn't see (an `aria-label`, a table caption, and the no-type hint) to "customer type" |
| 2 | Phone comes last in the simulation, though every real campaign was by phone | State on chapter 4 that the channel effects are the simulator's stated assumptions (with a link to chapter 7) |
| 3 | "200 possible futures" appears on chapter 4 before chapter 5 explains it | One clause on chapter 4: "averaged over 200 possible futures (chapter 5 shows them)" |
| 4 | One chapter, three names (menu, question, heading) | Accepted by design: title, question and claim. Revisit with the case study (M7) |
| 5 | The Real badge sits on model outputs (forest AUC, the types), read as "measured" | Chapter 7: say once that Real means "from the bank's real data", including models fitted on it |
| 6 | Chapter 1's type cards repeat chapter 2's numbers | Kept: chapter 1's list is the galaxy's keyboard and no-3D twin, so it must carry the same information |
