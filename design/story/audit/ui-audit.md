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
