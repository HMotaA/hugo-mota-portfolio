# Handoff: Customer Behavior Lab (2026-11-30, end of session ac37bf68)

Read this first in a new session, then `docs/plans/PR-001-v4.5-functional-mvp.md` (sections 6–7) and the memory
files `pm-portfolio`, `cbl-ai-layer-goal`, `portfolio-design-bar`, `dont-reask-settled-decisions`.

## Rules that keep being broken (read before acting)
- **The AI layer is the product.** Forest = static start; a persona per customer adds behaviour. Compare descriptively,
  **never call a winner**; 2010 is the one real test.
- **Before asking the user anything, check the docs:** it may be settled (S6 "double count" was re-asked by mistake).
- **Run `ui-audit` before showing any screen** (palette script, viewport tag, 375 px, console, five-second test).
- **Show the persona from the recorded card**, never from data columns (chapter 3 missed literacy and habits, and showed
  caution and notes that a card v5 persona never saw). `design/story/build_story.py` now fails on unclassified card lines.
- Push only green. Coder briefs give exact code; never write briefs through an unquoted heredoc.

## State
| Item | State |
|---|---|
| Branch `spike/1a` | **10 commits not pushed.** One of them (`3e57091`) adds B-013d tests before the code: pushing now turns CI red. Push after the coder run passes |
| Decision B (B-013d) | Tests `spike/tests/test_simulator_decision_b.py`, brief `briefs/B-013d-decision-b.md` (exact code), reference passes 10/10. **Run the coder** (`scripts/run_coder.sh briefs/B-013d-decision-b.md <log-dir>`) when the model is free; judge with `diff -B -w`, log in `briefs/LOG.md` |
| B-013e | Not started: checks 1–3 and `reports/simulator_pilot.json` (simulator-design.md §6, §8) |
| E8 | Amendment 1 **approved** (`docs/spike/e8-amendment-1.md`, added to the locked rules): AI layer as a fourth system, all 2,058 customers + 2,058 for ḡ, ~12,348 AI decisions (~20 h), **open 2010 after R1**. Runner not written yet. Persona = card v6 + R1's relationship line |
| Pilot v7 Part A | Done, described: `reports/pilots/ai-v7a-card-v6/README.md` |
| R1 memory | **Running** (background, ~109/240 at handoff). Script copy: `reports/pilots/ai-r1-memory/r1_memory.py`; live output `/private/tmp/claude-501/-Users-hm-Documents-Claude-Code/ac37bf68-622e-4e12-9e87-523ad18051a9/scratchpad/r1_memory/results.jsonl`. Describe vs. the forest: fatigue, warmth for earlier success, payday flips, recall, hard facts |
| Rejection map | Script `reports/rejection-map/rejection_map.py` (run from `/private/tmp/claude-501/-Users-hm-Documents-Claude-Code/ac37bf68-622e-4e12-9e87-523ad18051a9/scratchpad/rejection_map/`, after R1). Hand-check `check_sample.csv` (40 rows), aggregate themes by offer/tier/why_short/two debts/timing, map to levers |
| AI-layer refinement backlog | 7 non-English answers; "from €100" read as monthly (15); thought vs verdict contradictions (screen is crude, hand-check); 48 chain repairs. Also: model bake-off, competitor benchmarking, R2+ (household, life events) |

## The site
| Page | Link | State |
|---|---|---|
| Story preview v0.0 (`design/story/index.html`) | https://claude.ai/artifact/NK4eqcxgZniWCRogZENKjC | **Stale:** its chapter 3 still shows configured fields the persona may not have seen, and it fails the audit (token fixes in `design/story/audit/ui-audit.md`). Replace chapter 3 with E and chapter 4 with D, apply the token fixes, republish |
| Chapter 3 round 2 (`design/story/ch3-story.html`) | https://claude.ai/artifact/UcZmxnMHdmwK7tfgy5Ry7p | User: "ok for now". **E** (the forest's favourite, scrolling story, persona cards word for word) = chapter 3; **D** (where the message loses people) = chapter 4 |
| Round 1 options (rejected) | https://claude.ai/artifact/KbKqHGu4Fsv5tjbxhjU2vk | User: not professional, no story |

Data: `.venv/bin/python -m design.story.build_story` (from the repo root) rebuilds `design/story/story.json` and copies
`galaxy.json`. Local preview: `python3 -m http.server` in `design/story/`.

## Next, in order
1. Describe R1 when it finishes; run and hand-check the rejection map; commit both.
2. Coder run B-013d → green → push `spike/1a`. Then B-013e.
3. Fold E and D into the story preview, apply the audit fixes, add the rejection map to chapter 4, republish.
4. Write the E8 runner (protocol in the amendment), run it overnight, then open 2010 once.
5. M3 (production site by the coder, Cloudflare Pages: the user must connect the account).
