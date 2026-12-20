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
- [x] 3  Layout           `layout_check.mjs` at 375 and 1280: PASS, 0 problems. Findings table wraps to 343 px at 375.
- [ ] 4  Dynamic states   NOT RUN as `interaction_sweep.mjs` (no content-rules file for this site yet). Covered instead
                          by the Vitest state tests and e2e: map steps, desk tickets, figures table, Retry on every
                          section.
- [ ] 5  Poster frame     NOT RUN this round.
- [x] 6  Charts           No Plotly charts; the map and board are tested in Vitest and e2e.
- [x] 7  Accessibility    `a11y_check.mjs`: PASS after B-108. axe at 1280 and 375: 28 rules pass, 0 violated; 12
                          desk disclosures opened and checked; 39 Tab stops, the first is the skip link; 0 targets
                          under 24 px (before: 13); reduced motion: 0 endless animations; forced colours looked at by
                          eye (focus ring, map fills and board show). Lighthouse, phone profile, median of 3:
                          performance 100, accessibility 100, best practices 96, LCP 1,127 ms, CLS 0.000, TBT 3 ms
                          (`lighthouse_check.py` PASS). Manual screen-reader pass: still owed.
- [x] 8  Screen states    `states_check.mjs`: no WebGL, 0 canvases. Loading, empty and error states of every
                          section: Vitest.
- [ ] 9  Where am I       FAIL by the script, accepted: no link carries `aria-current="page"`. The site is one page
                          with in-page anchors, the title names it on every cold load, and the byline is in the
                          footer. A scroll-tied current-section mark is a design change, left to Hugo.
- [x] 10 By eye           `anti_default_check.py src`: PASS, 31 files. Screenshots at 1440 and 375 of the findings
                          and limits sections looked at; two layout fixes made before their briefs (BUILD-LOG).
- [ ] 11 First screen     NOT RUN: needs five people who have not seen the project (Hugo).
- [ ] 12 Report           `report_check.py` not run: items 4, 5, 9 and 11 are open.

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
