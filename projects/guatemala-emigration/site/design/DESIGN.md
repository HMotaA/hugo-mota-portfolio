---
name: Guatemala emigration (Salidas)
version: 0.1.0
description: Salidas, a departures board for Guatemala's emigration, light only. Overrides the studio base (skills/design-system/DESIGN.md).
colors:
  accent: "#b85207"               # oklch(0.56 0.15 48); role: boarding orange, the moving light on the lines, the lit manifest row, focus; never: body text, a selected chip, a fill behind text
  accent-dark: "#c46628"          # oklch(0.61 0.14 50); kept for the base check only, the site ships no dark theme
  on-accent: "{colors.surface}"   # text on an accent fill: 4.7:1
  on-accent-dark: "{colors.surface}"
  data-seq-1: "#6e82b4"           # oklch(0.61 0.08 268); role: department fill, lowest band of the share of households with an emigrant
  data-seq-1-dark: "#6b799f"      # oklch(0.58 0.06 268)
  data-seq-2: "#5664ac"           # oklch(0.525 0.115 274); role: department fill, second band
  data-seq-2-dark: "#818fc4"      # oklch(0.66 0.08 272)
  data-seq-3: "#43459d"           # oklch(0.44 0.14 278); role: department fill, middle band
  data-seq-3-dark: "#9ba6e4"      # oklch(0.74 0.09 276)
  data-seq-4: "#332d7d"           # oklch(0.355 0.13 281); role: department fill, fourth band
  data-seq-4-dark: "#b8bff8"      # oklch(0.82 0.08 279)
  data-seq-5: "#221b55"           # oklch(0.27 0.10 283); role: department fill, highest band
  data-seq-5-dark: "#d8dbff"      # oklch(0.90 0.05 282)
  data-div-1: "#0c6468"           # oklch(0.46 0.075 200); role: gap map, fewer emigrant households than the 2002 model expected
  data-div-1-dark: "#86cccf"      # oklch(0.80 0.07 200)
  data-div-2: "#7e848a"           # oklch(0.61 0.012 255); role: gap map, no clear gap
  data-div-2-dark: "#7b8187"      # oklch(0.60 0.012 255)
  data-div-3: "#731e3a"           # oklch(0.38 0.12 5); role: gap map, more emigrant households than expected
  data-div-3-dark: "#cd9392"      # oklch(0.72 0.07 20)
typography: {}
components:
  departures-board:
    role: display
    backgroundColor: "{colors.ink}"
    textColor: "{colors.surface}"
  board-row-lit:
    role: display
    textColor: "{colors.surface}"
    borderColor: "{colors.accent}"
  map-department:
    role: display
    borderColor: "{colors.surface}"
  map-line-light:
    role: display
    backgroundColor: "{colors.accent}"
---

# Guatemala emigration (Salidas): DESIGN.md (overrides)

This file lives at `site/design/DESIGN.md` (BUILD-ORDER T-803), not at the project root, because the project root
holds the study and `site/design/` is a protected path the coder cannot write.

## Overview

Salidas reads the 2018 census as a departures board: each department is a row that flaps to its share of households
with someone abroad, then the scroll map fills each department on one ink-blue ramp and draws lines leaving it. The
accent is boarding orange, the colour of the light that runs along a departure line and of the one manifest row being
read; it marks movement and "this one now", which is why it is warm against an all-blue map. The signature moment is
the board: on first load the 22 rows flap from blank to their rate, highest first, and Huehuetenango settles at the
top; with reduced motion the rows appear already set.

The page is light only (Hugo, 2026-12-19): `<html data-theme="light">` and `color-scheme: light` keep the light tokens
on a dark-mode system. The departures board keeps the base `ink` and `surface` pair, off-white letters on near-black,
like a real flap board. The display face stays the base Epilogue, so the site reads as part of the same portfolio.

## Colors

| Token | OKLCH (light / dark) | Role | Never use for |
|---|---|---|---|
| accent | 0.56 0.15 48 / 0.61 0.14 50 | The light on a departure line, the lit manifest row's marker, the focus ring | Body text (4.0:1 on surface-3, under 4.5:1), a selected chip, any map fill |
| data-seq-1 to 5 | 0.61 → 0.27, hue 268 → 283 / 0.58 → 0.90 | Department fill by share of households with an emigrant, lowest band to highest | The gap map, a line, anything that is not that share |
| data-div-1 | 0.46 0.075 200 / 0.80 0.07 200 | Gap map: fewer emigrant households than the 2002 model expected | Success or "good": fewer is not better |
| data-div-2 | 0.61 0.012 255 / 0.60 0.012 255 | Gap map: no clear gap | Suppressed municipalities (those get the hatch) |
| data-div-3 | 0.38 0.12 5 / 0.72 0.07 20 | Gap map: more emigrant households than expected | The share ramp, or "bad": it is plum, apart from `danger`. Until 2026-12-26 it was an indigo (0.46 0.13 282) that read as the 3% to 5% band; it now sits at least 0.08 OKLab from every band, from `data-div-1` and from the accent, also for colour-blind readers (`audit/pairs.json`, `distinct`) |

Every data colour passes 3:1 on every base surface, so a department is visible without its stroke; it still carries a
1 px `surface` stroke (a page-coloured gap, which reads on every band, where an ink line vanishes on the
darkest), the legend shows each band with its range in "% of households", and the exact rate shows on hover,
tap, keyboard focus and in the data table. Neighbouring ramp steps sit 0.086 to 0.092 OKLab apart and change in
lightness, so the ramp reads in greyscale and for colour-blind readers.

## Components

- `departures-board` (display): the first screen. Near-black panel, off-white flap letters in the base `data` type.
  States: default (set rows), loading (blank flaps, no numbers), reduced motion (rows set at once), phone (rate and
  name only, the bar hidden), long text (a long department name wraps to two lines, never cut), error (the board's table without
  flaps).
- `board-row-lit` (display): the row the reader is on. A 2 px accent rule on its left edge; the letters stay
  `surface`, never orange.
- `map-department` (display): one department polygon, filled from `data-seq-*`, 1 px `surface` stroke.
- `map-line-light` (display): the moving light on a line leaving a department. Hidden under reduced motion; the line
  itself stays, in `ink`.
- `map-flights` (display): the lines, each in `ink` at 15%. Over the sea, lines that cross add up. Over the land they are
  one layer at 15% however many cross, so a fill keeps its band of the key; only over the department they leave do its
  own lines add up, so their start shows (2026-12-30, `tests/map-ink.test.tsx`).

## Known Gaps

- **Dark values exist only for the base check.** The base requires a dark value for every colour; the site never
  shows them. A dark theme would need its own design pass, not these values.
- **Five bands, not the seven the UI plan named.** The base requires every data colour to pass 3:1 on every surface;
  seven steps under that ceiling sat only 0.055 to 0.061 OKLab apart. Five give 0.086 to 0.092. The plan's text is
  amended in `docs/ui-plan.md` (Colour).
- **Dots on `data-div-1`** (2026-12-26): the gap map's "less" is teal with dots of `surface`, on the map and in its key, because
  in greyscale the two marked classes sit only 1.54:1 apart. Dots, not lines: the diagonal hatch means "suppressed" and
  nothing else.
- **Suppression hatch** is a pattern drawn in `ink` at low opacity in the map component, not a colour token; ui-audit
  checks it on the built map (T-814).
- **The design.md linter** (`npx @google/design.md lint`) is NOT RUN: it is not in the approved install list.
