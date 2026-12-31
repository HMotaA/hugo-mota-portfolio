# UI plan: Guatemala emigration site (M8), direction "Salidas"

> **Wording changed on 2026-12-24** (final review, F6 and F11). Where this plan says "someone abroad in 2018", the site now
> says "someone who left in 2008 to 2018 and was still abroad", which is what the data counts. "The two kinds of
> municipality" is now "No stable types of municipality".

Cost to undo: costly. It changes the chapter order and the theme rule in `docs/plans/SITE.md`, adds a boundary download and a new published aggregate; no gate would show a wrong chapter order.

| Change | Now | After | Touches |
|---|---|---|---|
| Art direction | Three directions (ledger, atlas, brief), all rejected by Hugo on 2026-12-19 as too generic | "Salidas": a departures board, then a scroll map whose lines leave each department, a manifest, an information desk | `docs/ui-plan.md`, `site/design/directions.md` (one line: rejected) |
| Theme | Light and dark both designed (SITE.md, ui-design §3) | Light only, by Hugo's decision (2026-12-19), recorded as a dated exception to ui-design §3 and workspace §10; `color-scheme: light`; the board is a dark object on a light page | SITE.md "Design" paragraph and §6 gates: palette_check and ui-audit run the light scheme only |
| Chapter order | First screen with three findings, then 9 chapters (SITE.md §1) | Board, scroll map (the gap map as its last step), manifest, desk, then the other findings and method as short sections | SITE.md §0 and §1 |
| Where the lines go | Not designed | To the year of leaving, 2008 to 2018: the census does not record where emigrants went (D2) | New aggregate `reports/emigrantes/emigrantes_departamento_anio.csv`, one coder brief, one suppression family |
| Boundaries | None in the repo; the municipal download waits for Hugo's yes | Municipal boundaries downloaded once, departments dissolved from them (D1) | `data/geo/`, `site/public/data/` TopoJSON |
| Board columns | Not designed | Department, share of households, households with someone abroad in 2018, status against the national rate (D3), all from published municipalities only | The site export reads `reports/gap_map.csv`; a new "board + gap map" family in `config/suppression_families.json` |

Decided by Hugo on 2026-12-19, all as recommended: the storyline sentence above, D1 boundaries, D2 where the lines go, D3 the board's third column and the "near" rule, D4 manifest rows as groups, D5 where the other findings go. Each has a recommendation under "Decisions".

What does not change: every number still comes from `make site-data` through `src/suppress.py`; the ecological sentence stays on every group view; no person or household row reaches the site; the study's results, rules and pre-registered numbers are untouched; the 4 test departments are named as such wherever they appear.

## Storyline (one idea, every section serves it)

**Emigration is uneven across Guatemala. No model built on 2002 conditions predicted where people left in 2008 to 2018 detectably better than each department's earlier emigration, itself a weak guide.**

Chosen by Hugo on 2026-12-30, after seeing both texts. It replaces the rewording below.

Rewording proposed on 2026-12-26. The sentence approved on 2026-12-19 said "nothing in the 2002 census", which was wrong: earlier emigration also comes from that census.

The tension is the reader's question, "could a census have seen this coming?"; the turn is that no model built on 2002 conditions beat the past pattern detectably, and the gap map shows where even the predictions missed. Each section answers one question and hands the next one on:

| Section | Question it answers | What it shows | Question it hands on |
|---|---|---|---|
| Departures board | Where do people leave from? | 22 departments ranked by the share of households with someone abroad in 2018: Huehuetenango 11.28%, Sacatepéquez 0.73%, national 4.03% | Is this new, or an old pattern? |
| Scroll map, steps 1 to 4 | Where and when? | The same departments filled on one ramp; lines from each department to the year people left; 73% of those still abroad in 2018 (18 development departments) left in 2013 to 2018 | Could the 2002 census have predicted it? |
| Scroll map, step 5: the gap map | Could it have been predicted? | In development, no model beat earlier emigration alone detectably (results-prediction); the map shows the municipalities with more or less emigration than predicted | Who were the people who left? |
| Manifest | Who left? | Groups by sex, age at leaving and period; the household-size warning, the measure that reverses when emigrants are counted back | How can I check these numbers? |
| Information desk | Can I check it myself? | 12 recorded, hand-checked answers with their sources, and the bars the run missed | What else holds, and what can't the study say? |
| Short findings, then limits and method | How sure, and what not? | Each other finding with its number and interval; what the study cannot say; how the census was rebuilt | (the end: the reader leaves with the one sentence above) |

The same marks travel through every section, so it reads as one product: a department keeps its ramp colour from the board's status tile to the map and its callout; the accent marks only what moves next (the flipping row, the line in flight, the lit manifest row, the open ticket); and the board's national rate stays pinned as the reference line on the map legend. The ecological sentence, "These are municipal patterns, not facts about any person or household.", closes the board, the map and the manifest.

Workflow (`ui-design`):

- [x] 1 UI plan written from templates/ui-plan.md; plan_check.py exits 0
- [x] 2 Directions as mockups: three rejected (`site/design/directions.md`); "Salidas" from Hugo's chat prototype
- [x] 3 Hugo picked "Salidas" (2026-12-19, main chat) and approved the storyline and D1 to D5 as recommended (2026-12-19, this session)
- [ ] 4 Project DESIGN.md (`site/design/DESIGN.md`): design_check.py, palette_check.py, @google/design.md lint
- [ ] 5 Tokens exported; poster frame and storyboard drawn
- [ ] 6 Build from tokens only; the scroll map first
- [ ] 7 ui-audit and story-audit pass

## Plan

Audience: a hiring manager or a policy reader in Central America opening a portfolio link with about five minutes to spare
Job in 30 seconds: read off the board which departments have the highest share of households with someone abroad, against the national 4.03% of households, a lower bound
Job in 2 minutes: has scrolled the map from the departments filling in to the lines leaving them and the gap map, and read the manifest with its household-size warning
Flow:
1. Watch the departures board settle into 22 rows, one per department, and read the top and bottom rows
2. Scroll into the map as the departments fill with their share of households and lines leave each department
3. Reach the last map step, where municipalities show more or less emigration than their 2002 conditions predicted
4. Read the manifest of who left, by sex, age at leaving and period, with the household-size warning under it
5. Pick a ticket at the information desk and read a recorded, hand-checked answer with its sources
Directions considered:
- The ledger: the study as a rebuilt printed census, findings set as a ruled table, ultramarine stamp accent
- The atlas: the map is the first screen, findings as annotations on it, survey-magenta accent
- The brief: an editorial research brief, big numbers with their intervals, the map as a figure, deep teal accent
- Salidas: a departures board for 22 departments, a scroll map whose lines leave each department, a manifest of groups, an information desk
Direction chosen: Salidas, picked by Hugo on 2026-12-19
Signature moment: the reader scrolls and lines leave each department in turn, weighted by its emigrants, and land on the year people left, showing that four western departments hold 49% of the households with someone abroad and that, per year, more than twice as many of those still abroad in 2018 left in 2013 to 2018 as in 2008 to 2012
Poster frame: site/design/poster-salidas.png
Five-second answer: a study of Guatemalan emigration shown as a departures board, where Huehuetenango has the highest share at 11.28% of households and Sacatepéquez the lowest at 0.73%
Memorability sentence: the departures board where about one Huehuetenango household in nine had someone abroad, and the map lines leaving the western highlands

## Screens

### First screen: the departures board

| State | What shows |
|---|---|
| Default | A dark board on the light page: 22 rows sorted by share, columns Department, Households (%), With someone abroad in 2018, Status; letters flip and settle once, top row first; under the board the national rate, the line "a lower bound: households that left whole are not counted" and the ecological sentence |
| Loading | The board at its final size with blank tiles and a "Loading departures" line under it |
| Empty | The board frame with one row "No departures loaded" and a link to the results documents on GitHub |
| Error | One plain sentence that the board data did not load and a Retry button; the rest of the page still loads |
| Long text | The longest department name, Quetzaltenango (14 characters), fits the name column at 375 px without truncation |
| No WebGL | n/a: the board is HTML and CSS, the map is SVG |
| Reduced motion | The board shows its final letters at once, with no flipping |
| Phone | At 375 px the board keeps Department, Households (%) and Status; the count moves into each row's detail on tap |

### Scroll map: from departments to the year people left

| State | What shows |
|---|---|
| Default | Pinned map stage; step 1 fills the 22 departments on the sequential ramp with a legend in "% of households"; step 2 draws lines sideways to a rail of years 2008 to 2018 beside the map (never north, so they do not read as destinations), weighted by emigrants, with an "undeclared year" bin and 2018 captioned as part of a year; step 3 names the top departments; step 4 grows each year by its count; step 5 switches to the gap map of 331 municipalities; every legend states its unit and base (households for the fill, people for the lines) |
| Loading | The country outline at its final size with a "Loading the map" line under the legend |
| Empty | A sentence that the map data is missing and a link to the data table, never a blank map |
| Error | One plain sentence that the map data did not load and a Retry button; the data table toggle stays available |
| Long text | The longest callout, "Huehuetenango, 11.28% of households", fits on one line at 375 px in the callout box |
| No WebGL | n/a: the map and its lines are SVG; the moving light is a CSS dash offset |
| Reduced motion | Each step shows its end state at once: filled departments, drawn lines, no moving light, no growth animation |
| Phone | The stage takes the full width with the step text scrolling over its lower third; callouts move into the step text |

### Manifest: who left

| State | What shows |
|---|---|
| Default | Rows of groups, never people: sex and age at leaving, with emigrants by period; rows light one at a time; the household-size warning directly under it |
| Loading | Ten empty rows at the final height with a "Loading the manifest" line |
| Empty | A sentence that the data is missing from this build, with a link to the repository (changed 2026-12-30: this state shows only when the file is missing, so "no group meets the publication rule" was false) |
| Error | One plain sentence that the manifest did not load and a Retry button |
| Long text | The longest row, "Women, 45 and over at leaving, 2013 to 2018", wraps to two lines at 375 px with each count kept with its unit |
| No WebGL | n/a: the manifest is an HTML table |
| Reduced motion | All rows lit at once; no boarding sweep |
| Phone | One group per row in two lines, the counts right-aligned |

### Information desk: ask the study

| State | What shows |
|---|---|
| Default | 12 ticket cards with the recorded questions; opening one shows the answer, its sources, the badges AI-inferred and Recorded, and the line that the run missed 4 of its 7 bars |
| Loading | 12 ticket outlines at their final size |
| Empty | A sentence that no recorded answer is published, with a link to the agent results document |
| Error | One plain sentence that the answers did not load and a Retry button |
| Long text | The longest recorded question wraps to three lines on its ticket at 375 px |
| No WebGL | n/a: the tickets are plain HTML cards |
| Reduced motion | Tickets open without the slide transition |
| Phone | Tickets stack in one column; an open answer takes the full width under its ticket |

## Data: what each section reads, and what exists today

| Section | Reads | Exists today | Notes |
|---|---|---|---|
| Board | `reports/gap_map.csv` (`y`, `n` per municipality), summed by department over the 314 published municipalities only | Yes | 17 municipalities are suppressed (`y` blank); counting their households in the base would lower every rate, and true department totals would reveal them by subtraction. Recomputed for this plan: 129,614 of 3,213,140 households, 4.03%; highest Huehuetenango 11.28%, lowest Sacatepéquez 0.73%; all 22 departments. Final values come from `make site-data`, and the new family's complementary check must pass |
| Board "main destination" | Nothing | No, and it cannot | The 2018 emigration file holds location and household keys, sex (`PEI3`), age at leaving (`PEI4`) and year of leaving (`PEI5`); it has no destination and no relationship to the household (read from its column names only) |
| Map fill | Same as the board | Yes | Department shapes need D1 |
| Map lines and year rail | Emigrants by department and year of leaving | No | New aggregate, persons, each cell at least 10 emigrants under `src/suppress.py`, all 22 departments, in one suppression family with `emigrantes_departamento.csv`, whose period totals would otherwise give back a hidden year by subtraction; a year means "left that year and still abroad in 2018", so early years are undercounted by design, and the rail says so. 10,609 emigrants (6.6%, 18 development departments) have no declared year and go to their own bin |
| Gap map step | `reports/gap_map.csv` | Yes | 331 municipalities at the 90% interval: 15 more, 18 less, 298 no clear gap (the 95% counts cover the development departments only, D-43); the 17 suppressed are hatched; needs municipal shapes (D1) |
| Manifest | `reports/emigrantes/emigrantes_sexo_edad.csv` (sex by age band by period) | Yes | 10 groups; covers the 18 development departments only (the 4 test departments are left out, as in every `reports/emigrantes/` table); the manifest title says so |
| Household-size warning | `docs/results-part4.md`, household size | Yes | From Part 4 (persons, 2008 to 2017), not from the manifest's table: odds ratio 7.34 for 5 to 6 people against 1 to 2 with the add-back, 0.43 (0.42 to 0.44) without it (T-710); both shown side by side, never read as a cause |
| Desk | `agent/recorded/index.json` and its 12 answer files | Yes | From the one sealed run of 2026-12-19 |

## Colour (light only)

One sequential ramp for the department fill: one hue from pale to deep ink blue, seven steps, OKLCH lightness 0.965 to 0.34 at hue 250 to 270. Neighbouring steps sit 0.094 to 0.113 OKLab apart, and the ramp changes in lightness, so it reads in greyscale, in print and for colour-blind viewers. The pale steps fall under 3:1 against the page, so every department carries a 1 px ink stroke, the legend shows each step with its range in "% of households", and the exact rate shows on hover, tap and keyboard focus and in the data table. Colour is never the only cue.

The one accent is "boarding orange", candidate `oklch(0.60 0.17 45)` (#cf5604): 0.114 OKLab from danger, 0.126 from warning and 0.282 from the Customer Behavior Lab gold. It marks the moving light on the lines, the lit manifest row and focus. Its 4.05:1 contrast on the page is too low for small text, so it never carries body text. The board uses off-white letters on near-black, like a real flap board.

The gap map step keeps SITE.md's encoding: a diverging ramp centred at 0 for "more" and "less", a flat neutral fill with the legend item "no clear gap", and the diagonal hatch, used for nothing else, for the 17 suppressed municipalities ("too few households to publish"). Final values are checked in step 4 with `palette_check.py`.

**Amendment 2026-12-19 (T-803, before any component is built).** The studio base requires every data colour to pass
3:1 on every surface, which the pale steps above did not. The ramp is now **five** bands, OKLCH lightness 0.61 to 0.27
at hue 268 to 283, 0.086 to 0.092 OKLab apart, all at least 3:1 on every surface; seven steps under that ceiling would
sit only 0.055 to 0.061 apart. Departments carry a 1 px `surface` (page-coloured) stroke instead of ink, because ink
disappears on the darkest band. The accent moves to `oklch(0.56 0.15 48)` (#b85207) so off-white text on it passes
4.5:1 (4.73:1); it is 0.081 OKLab from danger and warning and 0.313 from the Customer Behavior Lab gold. Gap map:
`data-div-1` teal for "less", `data-div-2` neutral for "no clear gap", `data-div-3` indigo for "more". Values and
checks: `site/design/DESIGN.md`.

## Motion and phone

The board flips once on load. The lines draw as the reader scrolls, never on a timer. Under `prefers-reduced-motion` every animation is replaced by its end state. The page works from 375 px up, with no horizontal scroll and a 44 px target on every department, ticket and control.

## Decisions (Hugo)

- **D1 Boundaries.** Recommended: download `geoBoundaries-GTM-ADM2.geojson` from geoboundaries.org once (5,048,077 bytes, CC BY 3.0 IGO, 342 municipalities), match it to the 331 municipalities on 2002 boundaries, and dissolve the departments from it. One licence, shared edges between the two maps, and the gap map step works. Alternative: the department file only, `geoBoundaries-GTM-ADM1_simplified.geojson` (318,629 bytes, ODbL 1.0, from OpenStreetMap, 22 units): smaller, but under a share-alike licence, and the gap map step would have no shapes.
- **D2 Where the lines go.** The census never asked where emigrants went, so lines cannot land on US cities without another source. Recommended: lines land on a rail of single years 2008 to 2018 (year of leaving) beside the map, weighted by emigrants, published in one suppression family with the existing period table. It is census data: in the 18 development departments, 40,074 of those still abroad in 2018 left in 2008 to 2012 (about 8,000 a year) and 110,204 in 2013 to 2018 (about 18,400 a year). If the family check suppresses too many single years, the rail falls back to the two published periods. Alternatives: one gate labelled "abroad, destination not recorded"; or an outside source such as the US Census Bureau's American Community Survey (Guatemalan-born people by state), which covers another population and other years and needs a download. Not recommended.
- **D3 Board columns.** Recommended: Department, Households (%), With someone abroad in 2018 (households), Status, from the 314 published municipalities. "Near" means within 1 percentage point of the national 4.03%, which gives 8 above, 6 near and 8 below (recomputed; rechecked on the final export).
- **D4 Manifest rows.** Each row is a group, never a person: one emigrant per row would put microdata on the site, and the data has no relationship to the household. Recommended: the 10 groups of sex by age at leaving, with counts by period. The "people who stayed" column is dropped: household size is the misleading measure the warning under the manifest describes.
- **D5 The other findings.** Recommended: the gap map becomes the last step of the scroll map; the two kinds of municipality, what holds, Part 4's curve, remittances and the rebuilt 2002 census become short sections after the desk, each with its number and interval, before "Limits and method".

## Stress test

- **Pre-mortem.** A reader sees lines leaving Guatemala, assumes they point to destinations, and retells a claim the study never made. Guard: the rail is titled "Year they left" and the step text says the census does not record destinations. Second risk: the board reads as a ranking of places to fear. Guard: the ecological sentence sits under the board, and the status words are plain ("above, near or below the national rate").
- **Assumptions.** All 22 departments are in `gap_map.csv`: verified (22 groups; 3,213,140 households in published municipalities). The board's words match the data: it counts households with someone still abroad in 2018, a lower bound, never a flow of departures. The emigration file has no destination column: verified from its header. The `reports/emigrantes/` tables cover 18 departments: verified (their period totals agree, 40,074 and 110,204). Departments dissolve cleanly from current municipal shapes: not verified until D1; check against the 2002 municipality list once. The flap animation stays within the 200 ms interaction budget: not verified; measure in step 6.
- **Strongest counter-argument.** The airport metaphor implies travel by plane and by choice, while much of this emigration was overland and irregular. Answer: "Salidas" is also the word on Guatemalan bus terminals, and the copy says "left the country", never "flew".
- **Edge users.** Screen-reader users get the board as a table with a caption. Keyboard users reach the map as one tab stop with arrow keys between departments. Colour-blind readers get lightness, strokes and values.
- **Kill criterion.** If by 2027-01-15 fewer than 4 of 5 cold viewers can say which department leads and what the board measures, the flipping and the lines are cut back to a static board and map.

## Cold review

2026-12-19, a fresh Claude subagent (general-purpose), on the first draft.

- Blocker: board rates counted the 17 suppressed municipalities' households with no emigrant households (national 3.96% instead of 4.03%), and true department totals would reveal them. Fixed: published municipalities only, a suppression family, numbers recomputed.
- Blocker: single years beside the published period totals could give back a hidden year. Fixed: one suppression family, with the two periods as fallback.
- Major: "most emigrants" unsupported; lines running north read as destinations; flow words ("gone", "now boarding") overclaim a lower bound; the gap map's colours missing; the light-only exception unrecorded; the undeclared-year bin and partial 2018 missing. All fixed above.
- Minor: the Part 4 odds ratio beside an 18-department table; the 90% level of the gap counts; units per legend; "most households". All fixed above.
- Declined: none. A second round was not run; the fixes are wording, scope and two suppression families, which the gates check at build time.
