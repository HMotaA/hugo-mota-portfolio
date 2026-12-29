# Art directions for the Guatemala emigration site (T-803a, stop S5b)

Three directions on the studio's shared base (`studio/skills/design-system/DESIGN.md`): base neutrals, semantic
colours, type, spacing and badges stay; each direction sets only its accent, its data colours and its display face.
Each mockup shows the first screen and chapter 5, the gap map, in light and dark (the "Light / dark" button).

- Mockups: `site/design/mockups/ledger.html`, `atlas.html`, `brief.html` (self-contained; open in a browser).
- **What is real and what is not.** The map's colours are the published `reports/gap_map.csv` (17 suppressed
  municipalities hatched, 15 "more", 18 "less", 298 "no clear gap"). The finding numbers are copied from
  `docs/results-*.md` for the mockup only; the site generates every number. Municipalities are drawn as dots at their
  2002 centres (`data/derived/geo_2002.csv`) because the open-licence boundaries (T-801) are not downloaded yet.
  Fonts fall back to system faces in the mockups (no network); the build self-hosts them.
- The UX that all three share is in `docs/ui-plan.md` (audience, flow, states). The directions differ in the idea,
  the layout of the first screen, the accent and the display face, not in the content.

## 1. The ledger

**Idea.** The study began by rebuilding the 2002 census from its printed report, cell by cell. The site looks like
that report brought back to life: a double rule over the title, findings set as "Table 1" with numbered rows and
mono numbers, figure captions as in a statistical yearbook, and an ultramarine accent like a registry stamp. The
gap map draws municipalities as small square marks, as a printed dot map would.

**Display face:** Source Serif 4 (SIL OFL). **Why it fits:** it ties the look to the project's own first chapter (the
page replay of the scanned report) and to the honesty of a ruled table: every number has a row, a unit and a grade.

## 2. The atlas

**Idea.** The map is the product. The first screen is the gap map itself, full width, with the headline and the
legend in a panel on the Pacific side, and the three findings as annotations under it. A survey-magenta accent, the
colour cartographers use for routes and corrections.

**Display face:** Epilogue (the base face, SIL OFL). **Why it fits:** the signature moment is on screen from the
first second. **Cost:** SITE.md §0 puts the findings first and a *small* map below them; this direction inverts that
and needs a dated amendment to SITE.md if picked. On a phone the map and the panel stack, so the headline drops below
the fold unless the map is cropped.

## 3. The brief

**Idea.** A research brief for a policy reader: a large serif headline that states the claim, three big numbers each
with its interval and grade, and the map as a figure beside them, then a full chapter for the map. Deep teal accent,
quiet and institutional.

**Display face:** Newsreader (SIL OFL). **Why it fits:** the most readable for a policy reader in five minutes.
**Risk:** it is the closest of the three to a familiar editorial template, so it is the least memorable.

## Palettes (all checked)

Values computed in OKLCH and converted to sRGB; every colour is inside the sRGB gamut. "sem" is the OKLab distance
from the nearest semantic colour (base rule: at least 0.06); "CBL" the distance from Customer Behavior Lab's gold
accent (sibling rule: at least 0.10); "ring" the lowest contrast of the accent against the three surfaces (focus ring:
3:1). The gap map uses only the two ends of the diverging ramp plus the neutral "no clear gap"; the ends are compared
with the surfaces, with each other and with the accent (data rule: at least 0.08 from the accent).

### The ledger

| Token | Value | Checks |
|---|---|---|
| accent | `oklch(0.46 0.190 275)` #4042bf | sem 0.119, CBL 0.512, ring 6.11:1 |
| gap less / none / more (light) | `oklch(0.50 0.080 205)` #157079 · `oklch(0.90 0.010 255)` #dadee5 · `oklch(0.52 0.110 50)` #9a5328 | ends 4.64:1 and 4.60:1; apart 0.187; from accent 0.184 |
| share ramp (light) | #cbe2ee · #90bfd7 · #5b9cba · #2a7899 · #0a5470 | darkest 6.65:1 |
| accent-dark | `oklch(0.72 0.130 278)` #929bf5 | sem 0.087, CBL 0.294, ring 6.28:1 |
| gap less / none / more (dark) | `oklch(0.70 0.090 205)` #50afb9 · `oklch(0.33 0.010 255)` #32363b · `oklch(0.74 0.110 55)` #e09865 | ends 6.20:1 and 6.73:1; apart 0.197; from accent 0.136 |
| share ramp (dark) | #1e4252 · #2e657e · #4989a7 · #6eaecd · #a3d3eb | darkest 9.92:1 |

### The atlas

| Token | Value | Checks |
|---|---|---|
| accent | `oklch(0.52 0.200 350)` #b51c79 | sem 0.122, CBL 0.421, ring 4.95:1 |
| gap less / none / more (light) | `oklch(0.48 0.080 185)` #116c63 · `oklch(0.91 0.010 255)` #dde2e8 · `oklch(0.54 0.110 70)` #976213 | ends 5.02:1 and 4.16:1; apart 0.172; from accent 0.212 |
| share ramp (light) | #cde8e2 · #90c8bd · #56a59c · #2d817a · #0e5c58 | darkest 6.27:1 |
| accent-dark | `oklch(0.74 0.140 350)` #ec84b7 | sem 0.086, CBL 0.233, ring 6.49:1 |
| gap less / none / more (dark) | `oklch(0.72 0.090 185)` #5bb7ac · `oklch(0.33 0.010 255)` #32363b · `oklch(0.78 0.110 80)` #dcaf61 | ends 6.71:1 and 7.91:1; apart 0.170; from accent 0.182 |
| share ramp (dark) | #184640 · #256a63 · #3f9086 · #67b5a9 · #a0d8cc | darkest 10.03:1 |

### The brief

| Token | Value | Checks |
|---|---|---|
| accent | `oklch(0.48 0.075 200)` #176a6e | sem 0.072, CBL 0.419, ring 5.06:1 |
| gap less / none / more (light) | `oklch(0.48 0.120 265)` #3c5aa1 · `oklch(0.91 0.010 255)` #dde2e8 · `oklch(0.50 0.130 35)` #9f422b | ends 5.34:1 and 5.11:1; apart 0.227; from accent 0.111 |
| share ramp (light) | #e3def0 · #bcb5d8 · #948ebe · #6d6b9f · #474a7b | darkest 6.63:1 |
| accent-dark | `oklch(0.76 0.100 195)` #57c5c5 | sem 0.085, CBL 0.214, ring 7.76:1 |
| gap less / none / more (dark) | `oklch(0.72 0.100 265)` #86a4e4 · `oklch(0.33 0.010 255)` #32363b · `oklch(0.75 0.110 40)` #e99578 | ends 6.40:1 and 6.91:1; apart 0.196; from accent 0.121 |
| share ramp (dark) | #3a3956 · #5c5783 · #7f78ad · #a79ccc · #cfc4e7 | darkest 9.66:1 |

**Open for the DESIGN.md (whichever is picked).** Two base rules need a decision there, not here: (1) "every data
colour passes 3:1" cannot hold for the light steps of a choropleth ramp or the quiet "no clear gap" fill; the
proposal is that map fills carry a 0.5 px stroke, a legend item and their value on focus, and are listed as an
exception in the project DESIGN.md's Known Gaps. (2) The gap ends were not yet run through `palette_check.py`'s
colour-blind simulation; the hue pairs (teal against copper, teal against ochre, blue against brick) were chosen to
stay apart under deuteranopia, but that is a claim until the check runs at step 4.

## Recommendation

**The ledger.** It comes from what this project is (a census rebuilt from paper, every number with its row, unit and
grade), so it can't be mistaken for Customer Behavior Lab or a template; it keeps SITE.md's first-screen order
(findings first, map below) with no amendment; and its ultramarine accent is the furthest of the three from both the
semantic colours (0.119) and CBL's gold (0.512). The atlas is the most striking but inverts the first screen and
loses the headline on a phone; the brief is the most readable but the least memorable.

## Outcome (2026-12-19)

Hugo rejected all three directions as too generic and picked a new direction, "Salidas" (departures board, scroll map, manifest, information desk). Its plan is `docs/ui-plan.md`. These mockups stay as the record of the rejected options. Their headline, "Nothing in the 2002 census predicted...", is wrong: earlier emigration also comes from that census.
