---
name: Customer Behavior Lab
version: 0.1.0
description: Night-first design system for the Customer Behavior Lab story site (M2). Tokens are the ones the audited story preview uses.
colors:
  night: "#090d18"          # oklch(0.16 0.025 268): page background
  night-2: "#101524"        # oklch(0.2 0.03 268): the galaxy stage's glow
  panel: "#111725"          # oklch(0.205 0.03 268): raised surfaces (cards, figures, inputs)
  star: "#eaeff5"           # oklch(0.95 0.01 250): primary text, data bars, median ticks
  dust: "#a3acb8"           # oklch(0.74 0.02 255): secondary text
  faint: "#7e8796"          # oklch(0.62 0.025 260): tertiary text, axis labels, histogram bars
  rule: "#353d4d"           # oklch(0.36 0.03 265): dividers and outlines only (texture)
  grid: "#222937"           # oklch(0.28 0.028 266): gridlines only (texture)
  primary: "#f8ca65"        # = accent (the linter's key colour)
  accent: "#f8ca65"         # oklch(0.86 0.13 85): the one accent; decisions, focus, current chapter
  real: "#7ac8f5"           # oklch(0.8 0.1 235): the Real badge text
  synthetic: "#e96cad"      # oklch(0.7 0.17 350): the Synthetic badge text
  ai: "#f8ca65"             # = accent: the AI badge text
  type-1: "#f68486"         # Older manual workers, hue 20
  type-2: "#91bb54"         # Young manual workers, hue 128
  type-3: "#00c4cd"         # Service workers, hue 200
  type-4: "#c391ee"         # Technicians, hue 308
  type-5: "#ed914a"         # Missing-data group, hue 56
  type-6: "#cba729"         # Married graduates, hue 92
  type-7: "#e885c0"         # Young single graduates, hue 344
  type-8: "#3bb7f7"         # Young singles, hue 236
  type-9: "#8ca4ff"         # Retirees, hue 272
  type-10: "#3bc693"        # Previous responders, hue 164
typography:
  display:
    fontFamily: Epilogue
    fontWeight: 800
    letterSpacing: -0.035em
    fontSize: 2.8rem          # max of clamp(1.7rem, 4vw, 2.8rem)
    lineHeight: 1.02
  display-hero:
    fontFamily: Epilogue
    fontWeight: 800
    letterSpacing: -0.035em
    fontSize: 3.8rem          # max of clamp(2rem, 5.4vw, 3.8rem)
    lineHeight: 0.98
  body:
    fontFamily: Inter
    fontWeight: 400
    fontSize: 1rem
    lineHeight: 1.55
  lede:
    fontFamily: Inter
    fontWeight: 400
    fontSize: 1.15rem         # max of clamp(1rem, 1.7vw, 1.15rem)
    lineHeight: 1.55
  data:
    fontFamily: IBM Plex Mono
    fontWeight: 500
    fontSize: 12px
    letterSpacing: 0.08em
spacing:
  base: 4px
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 48px
  chapter: 72px
  gutter: 16px
rounded:
  mark: 2px
  bar: 4px
  track: 6px
  card: 14px
  phone: 18px
  pill: 999px
elevation:
  "0": night
  "1": panel
  "2": panel + 1px rule outline
components:
  badge-real:
    textColor: "{colors.real}"
    typography: "{typography.data}"
    rounded: "{rounded.pill}"
  badge-synthetic:
    textColor: "{colors.synthetic}"
    typography: "{typography.data}"
    rounded: "{rounded.pill}"
  badge-ai:
    textColor: "{colors.ai}"
    typography: "{typography.data}"
    rounded: "{rounded.pill}"
  pill-button:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.star}"
    typography: "{typography.body}"
    rounded: "{rounded.pill}"
    height: 40px
  pill-button-pressed:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.night}"
    rounded: "{rounded.pill}"
  run-button:
    backgroundColor: "{colors.star}"
    textColor: "{colors.night}"
    rounded: "{rounded.pill}"
    height: 40px
  chapter-nav-current:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.night}"
    typography: "{typography.data}"
    rounded: "{rounded.pill}"
  figure-panel:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.star}"
    rounded: "{rounded.card}"
    padding: 12px
---

# Customer Behavior Lab: DESIGN.md

## Overview

One night stage, read top to bottom in seven chapters. Each chapter answers the question the last one raised:
who are the customers (the galaxy), who says yes (100 people per type), why a likely customer still says no (the AI
persona layer), where the message loses people, what the bank would decide, can we trust it, and how it's built.
The site is **night-first and single-theme** (light mode deferred, PR-001 v4.6). The ten persona-type hues are the
data identity everywhere: a type has the same colour, and the same numeral, on every screen.

## Colors

- **Neutrals** are cool (hue 250–268) and tinted, never pure black or white. Surfaces climb in two steps:
  `night` → `panel`. Text climbs in three: `faint` (5.3:1 on night, 4.9:1 on panel) → `dust` → `star`.
- **One accent**, `accent` gold, used scarcely: the decision (the chosen channel's label and ellipse, "Call"
  verdicts, the break-even line), focus rings, the current chapter, the "Interested" bar. Never a section
  background, never a data category.
- **Texture tokens** (`rule`, `grid`, the translucent `veil*`, `rule-soft`, `track` in the page CSS) are below 3:1 by
  design and may only draw dividers, gridlines, outlines and empty tracks: never a mark that carries data alone.
- **Data colours are kept apart from brand colours.** The ten type hues are drawn at two steps: base
  `oklch(0.74 0.14 h)` (the listed hex) and bright `oklch(0.93 0.09 h)` for "said yes / interested". Both pass 3:1 on
  `night` and `panel`.
- **Badge colours** (`real`, `synthetic`, `ai`) are text colours for outline chips only.
- **Checks:** `studio/skills/ui-audit/scripts/palette_check.py` with `story/audit/pairs-story.json`; every pair passes
  (report `story/audit/palette-story.md`).

## Typography

- **Display:** Epilogue 800, tight tracking (−0.035em), `text-wrap: balance`. Headlines are claims in plain words.
- **Body:** Inter 400/500/600, 1.55 line height; ledes in `dust`, emphasis in `star`.
- **Data:** IBM Plex Mono for numbers, axes, eyebrows, badges and chips; tabular numerals for anything that changes.
- Hierarchy comes from size and weight first; colour last.

## Layout

- Content column 1,080 px (`.wrap`), 16 px gutters, safe-area aware. Chapters are separated by 72 px and a
  `rule-soft` divider.
- Scrolly chapters: text steps left (40ch), one sticky figure right; under 820 px each step carries its own figure.
- Figures sit on `panel` with `card` radius when they need a frame (the fan chart); otherwise directly on night.

## Elevation & Depth

Two levels only: `night` (page) and `panel` (cards, figures, inputs). In the dark there are no shadows; depth is a
lighter surface step plus, where needed, a 1 px `rule` outline. The chapter bar floats on a 92% veil with blur.

## Shapes

Round where people touch (pills, 999 px), soft where content sits (cards 14 px), crisp where data is (bars 4 px,
marks 2 px). Outcome marks are told by **shape as well as tone**: interested = filled bright dot; not interested =
small solid dot; deal-breaker = ring; didn't understand = dash.

## Components

- **Badges, two axes, always text** (ui-design §6): source (Real · Synthetic · Inferred/AI-inferred · Illustrative ·
  User belief · Instructions) and mode (Recorded). Status chips (Not yet validated, Example input) use `dust`.
- **Type identity:** hue + numeral 1–10 + the type's name as a direct label (B2: colour is never the only cue).
- **Pill buttons** for choices (`aria-pressed`), the **run button** (star fill) for the signature action.
- **Persona card:** every section of the recorded card, word for word, each with its source badge; the instructions
  shared by all personas fold away once.
- **Fan chart (decision A):** 200 futures per channel as type-hue dots with 8% trails (texture), a `star` median tick
  per channel, the leading channel and its ellipse in `accent`, a one-line verdict with its label.

## Do's and Don'ts

- Do show every value with its source badge; say "not yet validated" where it isn't.
- Do keep a type's hue and numeral identical across chapters; a selection made in one chapter stays made.
- Do compare the AI layer descriptively. Don't call a winner on synthetic data.
- Don't use the accent for data, or a type hue for UI chrome.
- Don't use colour alone: every category has a word, numeral or shape too.
- Don't add gradients, glow or glass as decoration (the galaxy's additive light is data, not decoration).

## Responsive Behavior

375 / 768 / 1,024 / 1,440 px are checked for every change (ui-audit). Under 820 px the scrolly figure moves under
each step; under 640 px the galaxy stacks above its controls, row layouts wrap, and the fan chart's axis steps
widen. No horizontal page scroll at any width.

## Iteration Guide

1. A new screen need → add the token or component here first, then build.
2. Run `palette_check.py` and the browser checks (ui-audit) before showing anything.
3. Record every exception (texture tokens) with its reason in the pairs file.

## Known Gaps

- **No portfolio base `DESIGN.md` yet** (`studio/design/DESIGN.md`): this file holds the full system until the base
  exists; then it keeps only overrides.
- **Type numerals are specified but not drawn yet** in the story preview (B2). To add in M2.
- **Type 6 (Married graduates, hue 92) is close to the accent gold**, and **type 7 (hue 344) is close to the Synthetic
  badge pink**. Data colours and brand colours should be further apart: re-hue in M2 (with the user, since the hues
  are already seen) or move the accent.
- **Light mode** is deferred (PR-001 v4.6).
- `npx @google/design.md lint DESIGN.md`: **0 errors**, 15 warnings, all "orphaned token" (the ten type hues and
  some neutrals are used by data marks and page CSS, which the linter's component model doesn't cover).
- The wide figures in chapter 3 (histogram, year view, all customers) scale down on phones; see the story audit.
