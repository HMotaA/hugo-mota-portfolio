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
  rule-soft: "#353d4d80"    # rule at 50%: section dividers only (texture)
  track: "#353d4d73"        # rule at 45%: empty tracks behind bars (texture)
  veil: "#090d18eb"         # night at 92%: the chapter bar's backdrop (texture)
  veil-mid: "#090d18d1"     # night at 82%: overlays on the galaxy (texture)
  veil-soft: "#090d188c"    # night at 55%: soft fades (texture)
  veil-0: "#090d1800"       # night at 0%: the clear end of a fade (texture)
  primary: "#f8ca65"        # = accent (the linter's key colour)
  accent: "#f8ca65"         # oklch(0.86 0.13 85): the one accent; decisions, focus, current chapter
  real: "#a3acb8"           # = dust: badges are neutral since 2026-12-02 (mark ● tells Real)
  synthetic: "#a3acb8"      # = dust: neutral badge (mark ◇ and dashed outline tell Synthetic)
  ai: "#a3acb8"             # = dust: neutral badge (mark ✦ and dotted outline tell AI)
  type-1: "#dea3a9"          # Older manual workers: oklch(0.773 0.071 11.8), Pastel A
  type-2: "#cceb9e"          # Young manual workers: oklch(0.900 0.106 126.3), Pastel A
  type-3: "#87d4c5"          # Service workers: oklch(0.815 0.079 180.9), Pastel A
  type-4: "#cab9e6"          # Technicians: oklch(0.815 0.064 302.4), Pastel A
  type-5: "#ffbca4"          # Missing-data group: oklch(0.856 0.089 40.1), Pastel A
  type-6: "#fdcbe9"          # Married graduates: oklch(0.894 0.068 341.8), Pastel A
  type-7: "#94a6f0"          # Young single graduates: oklch(0.740 0.110 273.5), Pastel A
  type-8: "#5ebacc"          # Young singles: oklch(0.740 0.091 212.1), Pastel A
  type-9: "#a5e5ff"          # Retirees: oklch(0.900 0.104 246.5), Pastel A
  type-10: "#72bf89"         # Previous responders: oklch(0.740 0.110 152.4), Pastel A
  type-1-dim: "#7b595c"      # oklch(0.50 0.045 11.8): type 1, did not say yes
  type-2-dim: "#5d684c"      # oklch(0.50 0.045 126.3): type 2, did not say yes
  type-3-dim: "#466c65"      # oklch(0.50 0.045 180.9): type 3, did not say yes
  type-4-dim: "#685d79"      # oklch(0.50 0.045 302.4): type 4, did not say yes
  type-5-dim: "#7a5b50"      # oklch(0.50 0.045 40.1): type 5, did not say yes
  type-6-dim: "#76596b"      # oklch(0.50 0.045 341.8): type 6, did not say yes
  type-7-dim: "#5b627d"      # oklch(0.50 0.045 273.5): type 7, did not say yes
  type-8-dim: "#446a72"      # oklch(0.50 0.045 212.1): type 8, did not say yes
  type-9-dim: "#4e667c"      # oklch(0.50 0.045 246.5): type 9, did not say yes
  type-10-dim: "#506b57"     # oklch(0.50 0.045 152.4): type 10, did not say yes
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
    backgroundColor: "{colors.panel}"
    textColor: "{colors.star}"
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
- **One accent**, `accent` gold, used scarcely (F3, M7 A2, 2026-12-19): on every page only the current-chapter pill
  and the focus ring, plus **one element per chapter**: the hand-off link to the next chapter on chapters 1, 2, 3, 4
  and 6; the decision on chapter 5 (the leading channel's label and ellipse on the fan, so its hand-off link is a
  plain underlined `star` link); the closing link back to chapter 6 on chapter 7. Everything else is neutral:
  eyebrows are `dust` with the numeral in `star`; a selected type, card or galaxy label is marked in `star`; the run
  button is `star` (gold only on hover); the slider is `star`; a caveat is a `panel` box with a 1 px `rule` border and
  the word "Caveat" above it, never a gold border. Never a section background, never a data category (chapter 6's
  "algorithm with the types" series is a `star` triangle). `e2e/accent.spec.ts` lists every gold element per page.
- **Texture tokens** (`rule`, `grid`, the translucent `veil*`, `rule-soft`, `track` in the page CSS) are below 3:1 by
  design and may only draw dividers, gridlines, outlines and empty tracks: never a mark that carries data alone.
- **Data colours are kept apart from brand colours.** The ten types use **Pastel A** (chosen by the user
  2026-12-02): soft colours whose lightness varies (0.74–0.90) as well as hue, so they stay apart for colour-blind
  readers (closest pair 0.042 in OKLab under the worst of three simulations, 3× the old palette) and none is yellow,
  so gold stays the only gold (nearest type 0.091). Each type has two steps: the listed pastel for "said yes /
  interested" and the type's own marks, and `type-N-dim` `oklch(0.50 0.045 h)` for "did not say yes" (galaxy points,
  empty figures). The dim step is 3.2:1 on `night` and 2.9:1 on `panel`, so it is never the only cue: a "did not say yes"
  mark also differs in shape or fill. Pastels pass 3:1 on `night` and `panel`; dark numerals (`night`) on a pastel pass 4.5:1.
- **Badges are neutral** (2026-12-02): `real`, `synthetic` and `ai` chips are `dust` text with a mark and an outline
  style (● Real, solid; ◇ Synthetic, dashed; ✦ AI, dotted), so no badge colour competes with a type.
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
- **Type identity:** hue + numeral 1–10 + the type's name as a direct label (B2: colour is never the only cue). The
  numeral sits in a round chip of the type's pastel, IBM Plex Mono 600 in `night`, tabular: 26–30 px in legends and
  labels, 18 px on gallery rows; the name always beside it.
- **Galaxy labels (M7 A2, F7):** each type's name sits next to its cluster: centred above it when that spot is free,
  else centred below, else slid along the row above or below (never more than 24 px past its point), else beside it. A
  name with no spot clear of the other labels and of the page text hides for that frame. Labels sit above the text veil
  on a `veil-mid` pill, so a name over a bright cluster keeps at least 4.5:1.
- **Pill buttons** for choices (`aria-pressed`; pressed is `panel` with `star` text and border, never the accent),
  the **run button** (star fill) for the signature action.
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
On a phone not every type name fits on the galaxy (at 375 px one hides at the opening view); there the type list
under the galaxy is the key: it names all ten types, and is also the galaxy's keyboard and no-3D twin.
The chapter bar shows every chapter's number and only the current chapter's name, at every width (the seven names
are questions of up to 39 characters; all seven don't fit in 1,320 px). Under 640 px the site name hides, each number
is a 24 px tap target, and the current name wraps (at most 64 px tall, 80 px at 320 px, where the longest name takes
three lines beside the menu button); it is never cut or scrolled away. Each number's name ("Chapter n: name") is one
visually hidden line, shown on hover and focus. A "Chapters" button at the bar's end ("All chapters", "All" under
1,024 px) opens the list of all seven numbered names: a real button with aria-expanded, Escape closes it, and the
current chapter is marked in bold on `veil-mid`, never with the accent (three cold readers couldn't find a chapter from
the numbers alone, 2026-12-19).

## Iteration Guide

1. A new screen need → add the token or component here first, then build.
2. Run `palette_check.py` and the browser checks (ui-audit) before showing anything.
3. Record every exception (texture tokens) with its reason in the pairs file.

## Known Gaps

- **Three recorded exceptions to the portfolio base** (`studio/skills/design-system/DESIGN.md`; F3, M7 A2,
  2026-12-19). This file still predates the base and holds the full system; where the two disagree, these three are
  kept on purpose, and every other rule follows the base:
  1. **The current-chapter pill is gold** (base: `nav-current` is `ink` on `surface-3`, never the accent). It is the
     one global accent: it shows where the reader is in a seven-chapter story (goal gradient), and the page budget
     still allows it (at most 2 gold kinds per page besides focus).
  2. **Source badges carry a mark** (● Real, ◇ Synthetic, ✦ AI) beside the word (base: a badge never uses a glyph, and
     says "AI-inferred"). The mark and the outline style give a second, non-colour cue; the word is always there.
     `claim_check.py` flags these glyphs as emoji-capable: an open question for the overflow PR (words only, or keep).
  3. **The chapter bar blurs what scrolls under it** (base `anti_default_check` treats blur as glass). The bar floats
     over the moving galaxy; the blur keeps its labels legible there. It is a legibility layer, not decoration.
- **The story preview v0.0 keeps the old palette** (saturated hues, coloured badges): it is frozen; Pastel A, neutral
  badges and numerals arrive with the production site (M3).
- **The dim step is a proposal** until it is seen on the galaxy (M3 brief B-024a).
- **Light mode** is deferred (PR-001 v4.6).
- `npx @google/design.md lint DESIGN.md`: **0 errors**, 31 warnings, all "orphaned token" (the ten type hues, their dim steps, the texture tokens and
  some neutrals are used by data marks and page CSS, which the linter's component model doesn't cover).
- The wide figures in chapter 3 (histogram, year view, all customers) scale down on phones; see the story audit.
