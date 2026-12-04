# ui-audit: story preview v0.0 and chapter 3 options (2026-11-30)

The audit was **not run before the story preview was first published**; the user asked, and it was run afterwards.

| Check | Story `index.html` (v1 as published) | `ch3-options.html` |
|---|---|---|
| Palette (`palette-*.md`) | **Fail:** `--faint` on panels 4.19:1; `--rule` unlabelled; Real/Synthetic badges merge under deuteranopia (ΔE 0.023); Synthetic/AI under tritanopia; 7 raw colours outside tokens | **Pass** after fixes: `--faint` L 0.62; badge hues 235 / 350 / 85; `--rule` accepted as texture (dividers only) |
| Type hues (base and bright, all ten) on night panels, 3:1 | Pass (checked separately) | Pass |
| Data marks | **Fail:** "not interested" was a 28%-opacity dot (below 3:1, carries data) | **Pass:** solid small dot; outcome told by shape (filled, small, ring, dash) |
| Viewport tag (local files) | **Missing:** the first phone check was void | Added to both |
| No horizontal scroll at 375 px | Pass (after the tag) | Pass; option B scrolls sideways inside its own box |
| Console | No errors | No errors |
| Honesty badges | Present | Present |
| Five-second / retell test | **Fail (user):** chapter 3's chart carried too much at once | Written per option in the assessment table |

Still open on the story page: apply the token fixes (faint, badges, raw colours as tokens), the solid "not interested" mark,
and replace chapter 3's chart with the chosen option.

## Round 2: `ch3-story.html` (options E and D), audited before showing

| Check | Result |
|---|---|
| Palette (`palette-ch3-story.md`) | Pass; histogram bars at `--faint` (5.3:1), `--rule`/`--grid` texture for dividers and gridlines only |
| Viewport, 375 px | Pass after a fix: the sticky figure was unreadable on phones (text ≈ 6 px, step text bleeding through); phones now get a figure under each step, the two customers stacked |
| 1024 px | Pass after fixes: histogram title collided with the pins; year-view dots overlapped (moments now in date order, evenly spaced, dated) |
| Gate numbers | Fixed: they clipped off the right edge when a bar was full |
| Console | No errors |
| Honesty | Copy corrected before showing: step 8 first said "the same picture"; the data says rank correlation 0.42 (the layers agree in part) |
| Five-second / retell | In the assessment table |
| Known limit | The wide figures (histogram, year, 30 customers) scale down on phones; their text is small but legible. To be redrawn for phones in the build |

## Round 2b: financial literacy added to the persona background (step 4)

Palette pass (no new colours); 1024 and 375 px checked; the "inferred from" line clipped at the card edge on phones (wrap tightened); console clean.

## Round 2c: the persona panels come from the recorded cards (2026-11-30)

Found by the user: chapter 3 left out parts of what each persona is told (literacy, then habits, payday, credit history), and showed caution and staff notes for two customers whose card (v5) never had them. Root cause: the page was built from the data files, not from the persona card. Fix: `build_story.py` parses every recorded card into sections and fails on any line it cannot classify; the page renders every section, word for word, with its source badge; the instructions shared by all personas show once, folded. Checked at 1024 and 375 px; palette pass; console clean.

## Round 3: story preview with E as chapter 3 and D as chapter 4 (2026-11-30)

Chapter 3 is now option E (the forest's favourite, persona cards word for word); chapter 4 is option D (where the message
loses people) followed by the rivers (PR-001 §7: chapter 4 = rivers + rejection map; the rejection map is added once it
has run). The old chapter-3 chart and the "In their words" quotes block are gone (D's quotes replace them).

| Check | Result |
|---|---|
| Palette (`palette-story.md`, `pairs-story.json`) | **Pass** (exit 0). Token fixes applied: `--faint` L 0.62 (4.93:1 on panels); badge hues 235 / 350 / 85 (Real/Synthetic ΔE 0.112 under deuteranopia, Synthetic/AI 0.181 under tritanopia); the 7 raw colours are now tokens (`--veil*`, `--rule-soft`, `--track`); no raw colours left |
| Accepted textures | `--rule` (dividers, axis baselines, phone outline, D's dashed "lost" box), `--rule-soft` (section dividers), `--grid` (gridlines), `--track` (empty river track). Reasons in the pairs file |
| Data marks | "Not interested" is a solid small dot in the type's base hue (was a 28% dot). River "opened" bar now has a 1.5 px base-hue outline (≥ 3:1); its translucent fill is texture and the number is printed. Gallery: the 100-figure arrays keep translucent "didn't say yes" figures as texture: the bright figures carry the count and the exact number is printed under each array |
| Viewport tag | Present |
| No horizontal scroll | **Pass** at 375, 768 and 1440 px (`scrollWidth === innerWidth`, no element past the right edge) |
| Screenshots | Headless Chromium (the browser pane was waiting for approval) on a self-contained copy with the data inlined: every chapter 3 step at 1440 px, steps and chapter 4 at 375 px, the year view at 768 px. Looked at full size |
| Console | No errors |
| Found and fixed while auditing | (1) Without WebGL the galaxy's error fell into the data loader's catch and the page said "The data could not load": the galaxy now fails on its own, with "The 3D view can't start on this device. Pick a group from the list." (2) Step 9 said "thirty customers" but `story.json` now holds pilots v6 and v7 (60 customers who got the SMS; rank correlation 0.26, not 0.42): the count is now computed and the heading no longer gives a number. (3) The two named dots' labels sat on other dots: night halo added. (4) Chapter 4 quoted a "not interested" thought that reads as interested, one "€100/month" misreading (which the note says is never quoted) and one "I don't trust SMS links" for a message that says it never sends links: quotes now pass a screen (no monthly misreading, no links where there are none, "not interested" must give a reason against); counts still include every answer |
| Honesty badges | Real / Synthetic / Inferred / Instructions on every card section; "AI · Recorded" on the answers in chapters 3 and 4; Synthetic on the rivers |
| Reduced motion | The step figures' fade is off under `prefers-reduced-motion`; the galaxy shows its end state (unchanged) |
| Five-second / retell | Chapter 3: "a story about two customers: the model's favourite keeps saying no". Chapter 4: "most people understood the SMS; money stopped them, in their own words" |
| Known limits | The wide figures (histogram, year view, all customers) scale down on phones: small but legible, to be redrawn for phones in the build. The quote screen is a keyword screen, not a proof |

## Round 4: decision A (200 futures) added to chapter 5 (2026-11-30)

The fan chart from the lab-notebook direction (user: "really like the graph… you can use it") as decision A, before
decision B. Restyled to the night system: labels `--star`, ticks `--faint`, gridlines `--grid`, one dot per future in the
chosen type's base hue, trails at 8% of that hue (texture), white median tick per channel, the leading channel and its
ellipse in `--accent`. Uses the shared type selection; runs when the chart comes into view and on every type change.
Badged Synthetic and "Not yet validated" (checks B-013e pending), said again in the caption.

| Check | Result |
|---|---|
| Palette | Pass (exit 0); no raw colours. Dots: base hue on `--panel` ≥ 3:1 (as the type hues, checked separately). Trails accepted as texture: 200 overlapping strokes; the dots, medians and printed medians carry the data |
| No horizontal scroll | Pass at 1440, 1024 and 375 px |
| Console | No errors (apart from headless Chromium's missing WebGL for the galaxy) |
| Reduced motion | Pass: the futures land in place at once, verdict and caption shown |
| 375 px | Fixed while auditing: axis labels touched (ticks every 4 points on narrow screens); the accent ellipse scales with the plot |
| Harness note | Headless virtual time stalls on the spring animation; screenshots used a `requestAnimationFrame` shim in the audit copy only |

## Round 5: rejection map in chapter 4; phone fix for the wide chapter-3 figures (2026-12-01)

| Check | Result |
|---|---|
| Palette | Pass (exit 0); no new colours. Theme bars in `--star` (data, ≥ 3:1); lever arrows in `--faint` (the accent stays for decisions) |
| 1,024 and 375 px | Pass: on phones each theme's bar and lever wrap under its label; no horizontal page scroll |
| Phone limit (rounds 2–3) | Fixed: the histogram, year view and all-customers figures keep a 600 px minimum inside their own sideways-scrolling frame on phones (text ≈ 10 px instead of ≈ 6 px), with a "swipe" hint; the page itself never scrolls sideways |
| Honesty | Badged AI · Recorded; the note gives the pool (all refusals of the message in pilots v4–v7 and R1, wider than the gate chart's v6–v7), the hand check (35 of 40), and "what the persona said, not a measured cause; levers are ideas to test" |
| Console | No errors (headless WebGL aside) |

## Round 6: the 2010 result in chapter 6; "who vs why / how / when" framing (2026-12-02)

Chapter 6 rewritten from the pre-written pass/miss text to the E8 result. Numbers are quoted from
`reports/e8/result_2010.json` (via `build_story.py` → `story.json`, key `e8`) and the diagnostic table from
`reports/e8/README.md`. The timing split is computed from the frozen `reports/e8/decisions_2010_run.jsonl.gz` (12,348
answers: gate pass 28.0% after payday vs 13.1% before; +16.3 pts within the same customer, 3,078 customers). Chapter 3's
last step, decision B's note and the chapter 7 closing now carry the same framing: the forest says who; the personas say
why, how and when; the two are not folded into one probability.

| Check | Result |
|---|---|
| Palette | Pass (exit 0); no new colours. Predicted dots and ranges `--star` / `--dust`; the real-rate line `--real`; timing bars `--dust` with `--night` labels (8.4:1) |
| No horizontal scroll | Pass at 1,024 and 375 px (`scrollWidth === innerWidth`, no element past the right edge) |
| Screenshots | Headless Chromium, chapters 6 and 7 at 1,024 and 375 px, looked at full size. Fixed while auditing: the result rows reused the rivers' `.track` class and drew a full-width track (renamed); the 0% and 60% axis labels clipped or crowded the "real 52.1%" label (0% left-aligned, 60% dropped) |
| Console | No errors (headless WebGL aside) |
| Honesty badges | Real on the 2010 outcome and the forest; "Real outcomes" + "After opening · not pre-registered" on the diagnostic table; AI · Recorded on the personas; Synthetic + AI + "Not validated on real data" on the payday split, with a note that the real data has no payday |
| Wording | No winner beyond the locked rules (forest and forest + types tie; both measurably closer than the other two); never "the AI lost"; the +16-point payday figure is labelled synthetic |
| Five-second / retell | "They opened 2010 once: the forest's number held up; the AI personas aren't a probability, they tell you why people say no and when to ask" |
