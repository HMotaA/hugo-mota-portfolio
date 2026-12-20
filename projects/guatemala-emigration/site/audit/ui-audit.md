# UI audit, M8 site (T-814), 2026-12-20

Commit audited: the B-108 fixes (`fix(gtm-m8): skip link, section row, plain buttons, link targets`). Built site
served by `node scripts/serve-dist.mjs` on port 4199. Light only, by Hugo's decision of 2026-12-19
(`docs/ui-plan.md`): every dark-scheme row below is out of scope and not a pass.

- [x] 1  Palette          `palette_check.py site/src/tokens.css site/audit/pairs.json`: PASS, 134 rows (67 pairs, light
                          and dark), no raw colour in any of the 7 stylesheets. Pairs added for this audit: accent,
                          warning and the two diverging data hues on surface; ink-muted on surface-3; ink on surface-2.
                          Not added: ink-muted row dividers on the dark board (2.08:1), decorative under WCAG 1.4.11.
- [x] 2  Token drift      `token_drift.mjs`, light laptop and phone: 0 off-token colours after B-108 (before: the
                          browser's default button colours on Retry and the figures button). Warning kept: `h3` at the
                          browser's 18.7 px, not a type token (13 headings). Dark rows: out of scope.
                          **Rerun 2026-12-20 after B-110:** 0 off-token colours; the `h3` warning is gone (h2 and h3 now
                          take the heading and lede tokens). One warning, accepted: on phones `h1` renders at 28 px, the
                          floor of its fluid size `clamp(1.75rem, 4vw, display)`, between the 24 px heading token and the
                          44 px display token; at 24 px the title would match the section headings.
- [x] 3  Layout           `layout_check.mjs` at 375 and 1280: PASS, 0 problems. Findings table wraps to 343 px at 375.
- [x] 4  Dynamic states   `interaction_sweep.mjs / --content audit/content_check.mjs` (2026-12-20): PASS, 13 controls
                          (12 desk tickets, the figures-table button), 40 states each at 1280 and 375 px, 0 problems.
                          The content rules are judge-written from `data/tablero.json` and `data/mesa.json` alone: each
                          share recomputed from its counts, the board's order, shares, counts and Near/Above/Below from
                          the 1-point rule, the figures table against the data, one desk answer open at a time and it is
                          the recorded answer with both badges, and the ecological sentence three times. Planted (a
                          share, a desk answer, the status rule, a figures count, a missing row): 5 of 5 caught. The
                          ecological-sentence rule was not planted (it would need a changed build).
- [x] 5  Poster frame     `poster_check.mjs / --signature "table.board"` (2026-12-20): PASS, 75 text boxes at 1280 and
                          46 at 375, 0 illegible, 0 cut off. Contact sheet read by the judge: rows settle top-down within
                          about 750 ms and hold; nothing swaps or rewinds; mid-flip rows are dim for under a second.
                          Seen in the poster: no web font is loaded, so the board falls back to Courier and the headings
                          to the system face (see "Open" below). Dark renders: out of scope.
- [x] 6  Charts           No Plotly charts; the map and board are tested in Vitest and e2e.
- [x] 7  Accessibility    `a11y_check.mjs`: PASS after B-108. axe at 1280 and 375: 28 rules pass, 0 violated; 12
                          desk disclosures opened and checked; 39 Tab stops, the first is the skip link; 0 targets
                          under 24 px (before: 13); reduced motion: 0 endless animations; forced colours looked at by
                          eye (focus ring, map fills and board show). Lighthouse, phone profile, median of 3:
                          performance 100, accessibility 100, best practices 96, LCP 1,127 ms, CLS 0.000, TBT 3 ms
                          (`lighthouse_check.py` PASS). Manual screen-reader pass: still owed.
                          **Rerun 2026-12-20 with `npm run lighthouse`** (new `site/scripts/lighthouse.mjs`, 3 mobile
                          runs): median performance 100, accessibility 100, best practices 96, LCP 1,123 ms, CLS 0.000,
                          TBT 4 ms; `lighthouse_check.py --min-runs 3` PASS.
- [x] 8  Screen states    `states_check.mjs`: no WebGL, 0 canvases. Loading, empty and error states of every
                          section: Vitest.
- [x] 9  Where am I       `states_check.mjs` (2026-12-20, after B-110): PASS at `/`, `/index.html` and `/?x=1`; the footer
                          trail (Portfolio / Guatemala emigration) marks this study `aria-current="page"`. No
                          scroll-tied current-section mark: the section row is not sticky, so a mark there would not be
                          seen while reading; decided by the judge, recorded in BUILD-LOG.
- [x] 10 By eye           `anti_default_check.py src`: PASS, 31 files. Screenshots at 1440 and 375 of the findings
                          and limits sections looked at; two layout fixes made before their briefs (BUILD-LOG).
- [ ] 11 First screen     NOT RUN: needs five people who have not seen the project (Hugo).
- [ ] 12 Report           `report_check.py` not run: item 11 (five people) and the screen-reader pass are open.

## Open

- **Fonts: fixed 2026-12-20 (B-111).** Epilogue, Inter and IBM Plex Mono load from the site (3 WOFF2 files,
  94 KB, latin subsets; every character in the page's code and data is in each file). After the change: sweep,
  poster frame, layout at 375 and 1280, and token drift pass; Lighthouse CLS 0.000, so no metric-matched fallback
  was needed.
- **Reflow at 320 px (WCAG 1.4.10): fixed 2026-12-20 (B-112).** The board was 6 px too wide at 320 px, before and
  after the fonts (item 3 had been run at 375 only). `layout_check.mjs --phone-width 320` now passes, and
  `site/e2e/reflow.spec.ts` checks 320 px on every gate run.

## Story

`claim_check.py` on the full page text (1,743 words): PASS, 0 failures, 6 warnings, each checked against its
document ("a finer split fits better but does not reproduce": `docs/results-part3-municipios.md` lines 15–33;
"predicts as well as any model": none of the 5 beat (b), `docs/results-prediction.md`). Run without
`--dataset-year`: the page quotes two censuses (2002 report, 2018 microdata), and the year rule takes only one.
Cold reader (2026-12-20): one fresh subagent read only the page text. Its findings on wording that went past the
numbers were fixed by B-109 (seven sentences, `briefs/LOG.md`); its base "contradiction" (3,213,140 against
3,275,931 households) was two different bases, now named on the board. Left for Hugo: the "largest group" over age
bands of unequal width, and the jargon in the findings (Holm, spatial term, "(e)", bake-off). `claim_check.py` after
B-109: PASS, 0 failures, 6 warnings.
