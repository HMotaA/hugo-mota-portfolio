# UI plan: Guatemala emigration site (M8)

Workflow (`ui-design`):

- [x] 1 UI plan written from templates/ui-plan.md; plan_check.py run (it fails only "Direction chosen" until stop S5b)
- [x] 2 Three art directions as small mockups, each with its palette (`site/design/directions.md`, `site/design/mockups/`)
- [ ] 3 Hugo picks one direction from the mockups; the plan records it (stop S5b)
- [ ] 4 Project DESIGN.md (`site/design/DESIGN.md`): design_check.py, palette_check.py, @google/design.md lint
- [ ] 5 Tokens exported; poster frame and storyboard drawn
- [ ] 6 Build from tokens only; the gap map first
- [ ] 7 ui-audit and story-audit pass

## Plan

Audience: a hiring manager or a policy reader in Central America opening a portfolio link with about five minutes to spare
Job in 30 seconds: know what the study asked, its three findings with their numbers and grades, and that they are municipal patterns
Job in 2 minutes: has opened the gap map, found a municipality or a flagged region, and read why its colour means more or less emigration than predicted
Flow:
1. Read the headline claim and the three findings with their numbers, intervals and grades on the first screen
2. Open the gap map from the small map on the first screen
3. Find a municipality by name or move across the map with the arrow keys and read its gap with its interval
4. Open "Limits and method" to see what the study cannot say and how each number was checked
Directions considered:
- The ledger: the study as a rebuilt printed census, findings set as a ruled table, ultramarine stamp accent
- The atlas: the map is the first screen, findings as annotations on it, survey-magenta accent
- The brief: an editorial research brief, big numbers with their intervals, the map as a figure, deep teal accent
Direction chosen: pending, Hugo picks one at stop S5b
Signature moment: the reader moves across the gap map with the keyboard or pointer, and each municipality shows its observed share, its prediction and the gap with its interval, proving that the census conditions leave some places unexplained
Poster frame: site/design/poster.png
Five-second answer: a study of Guatemalan emigration that finds nothing beat earlier emigration as a predictor, with a map of the places that differ
Memorability sentence: the map where most of Alta Verapaz had less emigration, and the western highlands more, than their 2002 conditions predicted

## Screens

### First screen

| State | What shows |
|---|---|
| Default | Headline claim, three findings each with number, interval and grade, the ecological sentence, a small static gap map linking to chapter 5 |
| Loading | Skeletons at the final size for the three findings and the country outline for the small map |
| Empty | A sentence that the findings file is missing, with a link to the results documents on GitHub |
| Error | One plain sentence that the data did not load and a Retry button; the byline and chapter links still work |
| Long text | The longest finding title (about 60 characters) wraps to two lines at 375 px; numbers never break from their units |
| No WebGL | n/a: the site draws SVG only, no canvas or WebGL |
| Reduced motion | Same layout with no entrance animation; the small map shows its final colours |
| Phone | One column at 375 px: headline, findings stacked, the small map full width below them |

### Chapter 5: the gap map

| State | What shows |
|---|---|
| Default | Diverging map, 331 municipalities on 2002 boundaries; legend with more, less, no clear gap and the hatched suppressed item; the ecological sentence |
| Loading | The country outline at the final size with a "Loading the map" line under the legend |
| Empty | A sentence that no municipality matches the search, with a button to clear it |
| Error | One plain sentence that the map data did not load and a Retry button; the data table toggle stays available |
| Long text | The longest municipality name (San Juan Sacatepéquez class, about 30 characters) fits the detail panel on two lines |
| No WebGL | n/a: the map is SVG |
| Reduced motion | No zoom or fade; focus moves at once and the detail panel appears without a transition |
| Phone | Map full width with no horizontal scroll, legend below, detail panel as a bottom sheet over the map |
