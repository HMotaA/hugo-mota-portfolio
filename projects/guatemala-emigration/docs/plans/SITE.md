# SITE: UI/UX, chapters and charts

**Amendment 2026-12-19 (Hugo, stop S5b): direction "Salidas".** Where this file and `docs/ui-plan.md` differ, the UI
plan wins. In short: the site is **light only** (no dark theme; palette_check and ui-audit run the light scheme); the
first screen is a departures board of the 22 departments (§0's three-findings screen becomes the board); chapters run
board, scroll map (departments, lines to the year people left, the gap map as its last step), manifest of groups,
information desk ("Ask the study"), then the other findings (chapters 1, 3, 4, 6, 7 below) as short sections and
"Limits and method". One storyline, stated in the UI plan, runs through every section. Department shapes are
dissolved from the municipal boundaries (T-801, T-802). The rest of this file (units, global rules, states and
keyboard, suppression, copy rules, performance, gates) still holds.

**Stack:** copy `projects/customer-behavior-lab/site/` structure: React 19 + Vite + TypeScript, react-router,
Vitest, Playwright + axe, Lighthouse, ESLint; static build on Cloudflare Pages. Add d3-geo, d3-scale, d3-shape and
topojson-client (charts and map, SVG). No three.js here.

**Design: an art-direction stop before any visual work.** `ui-design` runs first: UX before visuals, then three art
directions on the studio's shared base (`studio/design/DESIGN.md`, the shared design system being written in
portfolio-studio: tokens, one badge table, chart rules, states). Hugo picks one at Stop S5b (T-803a). This site sets only its
overrides and its own accent, chosen for a census and a map (not Customer Behavior Lab's night and gold), so the two
projects don't read as one template. The chosen tokens go in `site/design/DESIGN.md` with OKLCH values and light and
dark themes. Data colours: a sequential single-hue ramp for rates and a diverging ramp centred at 0 for the gap map,
both from the chosen direction; colour never the only cue (values on focus; one pattern, for "suppressed" only; see
§3). Every new pair passes `palette_check.py`.

**Source badges** come from the shared badge table (source and mode as two axes, plain text marks that cannot render
as emoji, every badge with its word); this site defines no badge set of its own. By source: the INE scan and
published tables are Real; a reading, an explanation or an agent answer is AI-inferred. By mode: a stored run
replayed is Recorded. These are the names `ui-design` §6 gives today; the shared table decides them, not this file.
Hugo's hand-read cells are Real (read from the scan) with the caption "checked by hand", never the word "Gold",
which would clash with any gold accent.

**Unit, stated once and on every map legend.** "Emigration share" is the share of households counted in 2018 with at
least one member who left the country in 2008–2018, as a percentage of all households in that municipality (2002
boundaries). Legends say "% of households", never a bare "%".

**Global rules:** every number comes from `site/public/data/*.json` produced by `make site-data` (no typed numbers);
every chart has a text summary and a data table toggle; reduced motion swaps animation for the final state;
checked at 375, 768, 1,024 and 1,440 px; keyboard reachable; every group view shows the ecological sentence:
"These are municipal patterns, not facts about any person or household." (The "Not for screening people" sentence was
dropped by Hugo at stop S4, 2026-12-18.)

## 0. First screen

The reader is a hiring manager or a policy reader with five minutes. The first screen answers the question before any
method: one sentence on what the study found, three findings each with its number, interval and grade (from
`docs/results-*.md`, generated, never typed), and the ecological sentence. Below it, a small static gap map linking to
chapter 5. The census-reading story (chapter 1) is the "how", one click away, not the opening.

**One signature moment: the gap map (chapter 5).** It is the finding a reader remembers. The page replay in chapter
1 is a supporting demo of the AI reading, not a second signature: a short loop with a pause control, the final state
under reduced motion.

## 1. Chapters

| # | Chapter | Data | Signature element | Acceptance |
|---|---|---|---|---|
| 1 | Rebuilding the 2002 census | `replay/*.json`, `extraction_scoreboard.json`, `reader_scoreboard.json`, `desk_curve.json` | **Page replay**: a real page, cells turn verified as the desk accepts them; a flagged cell opens to show crop, each reader's answer (badge AI-inferred), the explanation, the column sum closing. **Threshold slider** over the recorded speed-accuracy curve | Replay from recorded JSON only; slider shows coverage, error with interval, seconds per 1,000; hard-set and representative numbers labelled as such |
| 2 | The question | study summary | Two-map pair: 2018 emigration share by municipality (2002 boundaries) and 1992–2002 earlier emigration **by department** (the 2002 report publishes it only at that level). At ≥ 768 px side by side; under 768 px stacked, one map at a time with a two-option toggle and one shared legend | Suppressed municipalities patterned, with reason on focus; the department map says it is department-level in its title; the 375 px test shows a whole map without horizontal scroll |
| 3 | No stable types of municipality (title changed 2026-12-24) | `types.json` | Small-multiple profiles of the two types; "unstable by the rule" badge | Grade shown beside the finding |
| 4 | What holds | `part2_themes.json`, `budget.json` | Dot-and-interval chart per theme under both models; "holds in X of 200 readings" line | Intervals and budget line per claim |
| 5 | The gap map | `gap_map.json` (from `reports/gap_map.csv`, T-P307) | **Signature.** Diverging map; only municipalities whose interval excludes 0 are coloured; those whose interval crosses 0 are a flat neutral fill with the legend item "no clear gap" (not hatched); suppressed ones are hatched | Ecological sentence in every state; legend has three distinct items |
| 6 | Who left, by age and year (Part 4) | `part4_curve.json`, `part4_tables.json` | Age-by-year probability curve with bands, 2008–2017 | Titles say "still abroad in 2018"; only published crossings; publication rule followed |
| 7 | The money home | `remittances.json` (2018 `PCH15` share by municipality, from T-P305; codes checked in T-P301) | Paired map: emigration share beside remittance-receiving share; link to Remittance Desk ("in progress" if not live) | Descriptive only; `PCH15` codes from the official dictionary, tested |
| 8 | Ask the study | `agent/recorded/*.json` | 12 recorded questions as chips; answer with claims, each linked to its source; scan citations show the printed cell crop with status | AI and Recorded badges on every answer; traps include one refusal shown on purpose |
| 9 | Limits and method | cards | What the study cannot say; links to data card, model card, coder note, prereg docs | All links resolve |

## 1b. States and keyboard

Every chapter specifies and tests four states: **loading** (a skeleton at the final size; maps show the country
outline), **empty** (says what is missing and why, never a blank map), **error** (one plain sentence and a retry; the
rest of the page works) and **reduced motion** (final states; the page replay shows the finished page). Playwright
route stubs (a delayed, an empty and a failing data file) drive the first three and a reduced-motion run the fourth;
`interaction_sweep` drives the controls in the loaded state.

**Maps are one tab stop, not 331.** Tab reaches the map once; arrow keys move between neighbouring municipalities
(roving focus), Enter opens the detail, Escape leaves. A "Find a municipality" search box beside each map jumps to
one by name, and the data table toggle is the full fallback. A Playwright test tabs through each map page and checks
that the map takes one tab stop.

## 2. Components (coder briefs, one each)
`PageReplay`, `CellInspector`, `ThresholdSlider`, `Scoreboard` (reader × set table with intervals), `ChoroplethMap`
(TopoJSON, keyboard focus per municipality, tooltip and table fallback), `DotInterval`, `HazardCurve`,
`AnswerCard` (claims ↔ citations, focus pairs), `SourceBadge`, `PassBoard`, `ResultNumber` (number + interval + n;
focus shows run id and prereg commit).

## 3. Chart specs (common)
Axes in faint, labels in dust, data in the chosen accent or the ramps; tabular numerals (Plex Mono); intervals as thin bars with
caps; no dual axes; zero baseline for shares; map projection Mercator fitted to Guatemala's bounds; map strokes 0.5
px panel colour. One pattern, one meaning: suppressed = diagonal hatch with legend item "too few households to
publish"; nothing else is hatched.

## 4. Copy rules
Plain words; association never cause; numbers with intervals; Spanish names with accents as in the data. Every text
file runs through `claim_check.py`.

The AI parts use plain names on the page; internal names stay in the method chapter's glossary. The "desk" is "the
reading pipeline"; "readers" are "the AI models that read each cell"; "escalate" is "send the cell to a person"; a
CRNN is "a small text-recognition model". A sentence that needs an internal name to make sense is rewritten.

## 5. Performance
Lighthouse ≥ 95 performance and 100 accessibility on mobile emulation; total transferred under 1.5 MB per chapter;
TopoJSON under 400 KB; crops as WebP.

## 6. Gates (T-814)
ui-audit; palette_check (both themes); interaction sweep (every control, content rules against the published tables);
the §1b state tests and the one-tab-stop map test; `token_drift.mjs --max-accent 1` with its accent warning treated as
a failure in CI (the script itself only warns); `chart_check.py` and `layout_check.mjs`;
axe 0 violations; Playwright at the four widths; reduced-motion snapshot; fresh-data check; **blind screenshot read:**
a Claude subagent sees only a screenshot of the gap map and must state what it shows and what it does not claim; the
answer is scored against a 4-point rubric written before (4/4 to pass).
