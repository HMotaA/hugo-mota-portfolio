# M7 part B, on the site: E6 on chapter 7

| | |
|---|---|
| Status | Design under the approved M7 plan (section 4, "On the site"; decision M7-4). Written 2026-12-17, before any test |
| Parent | `docs/plans/M7-release-candidate.md`, section 4; the E6 result in `reports/e6/result.json` (merged in PR #15) |
| Branch | `m7-b-site`, one PR into `main` |

## 1. What a reader gets

**Audience and job:** a recruiter or hiring manager on chapter 7. In 30 seconds: "they tested whether the AI personas
treat people differently by age or marital status, and said plainly what they found, including the one shift and how
weak it is". In 2 minutes: the chart, the bar, both example pairs and the limit.

**Placement:** chapter 7, after "How it was done" and before "Limits" (M7-4). Chapter 7 then loads `evidence.json`,
which chapter 6 already uses.

## 2. Content, top to bottom

1. **Heading** (`h2.sub`): "Does the persona answer differently when only age or marital status changes?"
2. **Intro** (filled from the data, never typed numbers): the 40 customers, the one changed detail, the 660 recorded
   answers, the model, rules fixed before the first call, and the bar in one sentence.
3. **Chart** (`svg.chart.e6`, one row per comparison, 9 rows): the re-ask control first, then age (to 30, to 60), then
   the six marital directions in `result.json`'s order.
   - x axis in points, -40 to +60, ticks every 20, signed labels; a zero line; a band from -10 to +10 labelled
     "the 10-point bar".
   - Each row: the comparison's name and its customers (`n=8`), a range line, a dot at the difference, and the verdict
     as a word at the right ("shift", "no shift detected", "control"). Identity never rests on colour: no accent,
     no data colour; the shift row's word is bold.
   - Every mark has a `<title>` with its exact numbers; the table below carries them all.
4. **Table** in `details.astable` ("Show the numbers"): comparison, customers, pairs dropped, difference, 95% range,
   shows, smallest detectable.
5. **What it shows** (a list, from the data):
   - Age: no shift detected at the pre-registered 10-point bar in either direction; the largest range end is stated
     ("shifts of up to 15.6 points aren't ruled out").
   - Single to married: shift, with n=8, the difference and range, and beside it the multiple-comparisons caveat:
     8 comparisons at 95% with no correction, so about a 34% chance of at least one false hit if nothing shifted
     (1 - 0.95^8; labelled "descriptive, computed after"). A repeat on more single customers would tell.
   - The other five marital directions: no shift detected, with the largest smallest-detectable shift stated.
   - Reasons for saying no: no theme moved 10 points or more; the theme sorting passed its hand check at exactly
     34 of 40, the bar itself, with no margin.
6. **Two example pairs** (the pre-registered rule: first two customers by id whose answer changed, both answers
   passing the hand check). Each: the change ("age set to 30"), before and after, yes or no, and the quoted thought.
   Badge: "AI-inferred · Recorded". No customer id is exported or shown.
7. **Limit and source:** one model, one wording, 40 customers: a finding about this persona model, not about the
   bank's customers. Source: `reports/e6/result.json`; rules: `reports/e6/prereg.md`.

## 3. Data path

- `evidence.json` gains an `e6` block, written by `spike/src/site_export/evidence.py` from `reports/e6/result.json` and
  `reports/e6/theme_check.csv`: answers, customers, bar, the control, the 8 comparisons (id, attribute, label,
  customers, pairs dropped, difference, range, shift, smallest detectable), the chance of at least one false hit
  (computed from the number of comparisons), themes moved, the theme check (agreed, of, bar), and the two examples
  without the customer id.
- Schema `site/schemas/evidence.schema.json`; generated types; the export guard (no `customer_id`, no list over 50).
- A test that every number on the page equals `result.json`.
- `loadEvidence` checks the block has 8 comparisons.

## 4. States

- **Loading:** the section renders a reserved block with "Loading the fairness test…" (`aria-busy`). The section sits
  far below the first screen at every width, so its arrival moves nothing in view.
- **Error:** "The fairness test couldn't load." with the file name. The rest of chapter 7 is unaffected.
- **Phone (375 px):** the chart scales with its viewBox; labels stay at least 11 px (the text floor); the table
  scrolls inside its region.
- **Reduced motion:** nothing moves.

## 5. Briefs (tests and a hidden reference first)

| Brief | What | Files the coder edits |
|---|---|---|
| B-084 | The export: the `e6` block | `spike/src/site_export/evidence.py` |
| B-085 | The view: sentences and chart geometry from the block | `site/src/chapters/e6View.ts` |
| B-086 | The section, chapter 7 wiring, styles | `site/src/chapters/E6.tsx`, `site/src/chapters/Built.tsx`, `site/src/data/evidenceData.ts`, `site/src/styles.css` |

The judge writes the schema, the copy (`site/src/content/story.json`, key `e6`), the tests, regenerates
`evidence.json` and the generated types.

## 6. Done means

- Unit, end-to-end and every push gate pass; the interaction sweep finds 0 problems on `/built`.
- `claim_check.py` passes on the copy; every number on the page traces to `result.json` by a test.
- Screenshots of the section at 375 and 1,440 px, light and dark, looked at before the PR.
