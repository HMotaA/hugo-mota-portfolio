# Handoff: Customer Behavior Lab (2026-12-01, overnight session; previous: ac37bf68)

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
| Branch `spike/1a` | **Pushed** through `e7359e1`; CI green on `d557217` (B-013d), check the run for `e7359e1` |
| M1 engine | **Done:** B-013c engine, B-013d decision B, B-013e checks 1–3 (`reports/simulator_pilot.json`, all pass; every decision-A call came out Robust, so Leaning/Depends are untested) |
| R1 memory | Described: `reports/pilots/ai-r1-memory/README.md`. **Design flaw:** contact 3 repeats contact 1's date; fix before any memory run. Relationship (earlier campaigns) not described: no sampled customer had one |
| Rejection map | Done: `reports/rejection-map/README.md` (2,058 refusals, 12 themes, hand check 35/40), in story chapter 4 |
| **E8 AI layer** | **Running** (`reports/e8/ai_layer_run.py`, output `reports/e8/run/`, ignored by git while it runs): 12,348 decisions, ≈ 8/min, ≈ 26 h. Resumable: stop it for coder runs (the model does one job at a time), restart with the same command; it skips done decisions. **Nothing is scored; 2010 is still sealed** |
| DESIGN.md | `design/DESIGN.md` (M2 system), lint 0 errors; known gaps listed there (types 6/7 near brand colours, numerals not drawn yet) |
| AI-layer refinement backlog | 7 non-English answers; "from €100" read as monthly; thought vs verdict contradictions; R1 date flaw; also model bake-off, competitor benchmarking, R2+ (household, life events) |

## The site
| Page | Link | State |
|---|---|---|
| Story preview v0.0 (`design/story/index.html`) | https://claude.ai/artifact/NK4eqcxgZniWCRogZENKjC | **Version 4**: ch. 3 = E, ch. 4 = D + rejection map + rivers, ch. 5 = decision A (200-futures fan) + decision B. ui-audit rounds 3–5 pass (`design/story/audit/ui-audit.md`). The browser pane needed approval overnight, so the audits ran in headless Chromium (`chrome-headless-shell` from the Playwright cache) on a self-contained copy |
| Chapter 3 round 2 (`design/story/ch3-story.html`) | https://claude.ai/artifact/UcZmxnMHdmwK7tfgy5Ry7p | Folded into the story; kept for reference |

Data: `.venv/bin/python -m design.story.build_story` (from the repo root) rebuilds `design/story/story.json` (now with the
fan draws and the rejection map). Local preview: `python3 -m http.server` in `design/story/`.

## Next, in order
1. Read `docs/internal/MORNING-REPORT.md`; the user decides the open points there (opening 2010, re-hueing types 6/7, R1 re-run, Cloudflare).
2. When the E8 run completes: commit its output, then **open 2010 once, with the user**, scoring the four systems under the locked rules (`docs/spike/e8-pass-rules.md`). The scorer is not written yet: write it (tests first) before opening.
3. M2: draw the type numerals (B2), resolve the colour gaps, storyboard read by 2–3 outsiders.
4. M3 (production site by the coder, Cloudflare Pages: the user must connect the account).
