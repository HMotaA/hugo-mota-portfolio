# UI audit of the site

## 2026-12-29: plainer words below the first screen (branch feat/gtm-m10-site-plain)

| Check | Result | Command | What was seen |
|---|---|---|---|
| Every state against the reports | PASS | `full_sweep.mjs` with `truth.py` | 2,760 checks at 4 widths, light and dark |
| Layout at 375 and 1280, reflow at 320 | PASS | `layout_check.mjs` | 0 problems |
| axe, keyboard, targets | PASS | `a11y_check.mjs` | 0 problems |
| Unit and browser tests | PASS | `vitest`, `playwright` | 255 and 123 passed, 1 skipped |

**Second cold read,** by a new AI agent with no knowledge of the study, in the same role; it is not a person. It read 25 frames at 375 px, light only: the dark frames are identical.

- **Better:** it said in its own words what the last map step shows, and that no coloured place is sure. "Part 4", "bake-off" and "calibration" did not stop it.
- **Still stopped at:** the last map step, because the map looks like a finding that the text then withdraws; and the paragraph on women and men.
- **Still not found:** the author near the top, what Hugo did, why and for whom the study exists, contact.
- **Reworded after it:** the end of the map step, the line on household size, the missed bars, the check with neighbours, and the gain from uneven reporting.

**Third read,** by another new agent, of seven screens only: the map step, women and men, and the five passages above. The desk's lead and the line on household size were clear. It read twice, and these were reworded again, with nobody reading them since: Alta Verapaz counted as one difference, the correction for many tests, the check with neighbours, and which earlier emigration and which finding the prediction text means.

- **Left for others:** the paragraph on women and men ("do not clearly", and which of 0.23 and 0.25 to keep), and the sentence "These are municipal patterns", which stands under a table about households but is required there.
- **Left:** Spanish field names in two questions (`feat/gtm-m10-site-next` has plain words for them), "standard deviations", "upper bound".

## 2026-12-28: the whole site, before Hugo judges it (branch feat/gtm-m10-site-audit)

Run on the built site, light only by design; "dark" below means the reader's system asks for dark. The first screen was not changed: it waits in `feat/gtm-m10-site-next`.

| Check | Result | Command | What was seen |
|---|---|---|---|
| Palette, anti-defaults | PASS | `palette_check.py`, `anti_default_check.py` | no raw colour, 0 warnings |
| Token drift | PASS | `token_drift.mjs` | 0 off-token colours; `h1` at 28 px on phones, as before |
| Layout, reflow at 320, text spacing | PASS | `layout_check.mjs` | 0 problems; 57% of the board above the fold, 51% with a reader's own spacing |
| Every state against the reports | PASS | `full_sweep.mjs` with `truth.py` | 2,760 checks: 375, 768, 1280 and 1440 px, light and dark; 5 of 5 planted faults caught |
| Every state, content rules | PASS | `interaction_sweep.mjs` | 14 controls, 64 states at each width |
| Poster frame, cold loads, no WebGL | PASS | `poster_check.mjs`, `states_check.mjs` | 0 problems |
| axe on every state | PASS | axe at 4 widths, light and dark | 128 runs, 0 violations |
| `a11y_check.mjs` | PASS | `a11y_check.mjs` | 0 problems, 42 Tab stops; before the rows stopped fading: contrast failures on the last board rows |
| Lighthouse, median of 3 | PASS | `npm run lighthouse` | 100, 100, 96; largest paint 753 ms, layout shift 0.000 |
| Unit and browser tests | PASS | `vitest`, `playwright` | 253 and 123 passed, 1 skipped |

**How the numbers were recomputed.** `truth.py` reads the report files with DuckDB, not the site's code or its data files. It covers the board, every line
and bar of the map, the class of each municipality, all tables, the figures of seven desk answers, and the findings' main figures. The figures typed into sentences are tied by `tests/test_site_words.py`.

**Seen by eye:** the five map steps at 375 and 1280 px, the findings and the desk and "Who left" at 375 and 1280 px. On phones the names of step 3 and the counts of step 4 are not drawn on the map: the text gives the names, and the table gives the counts.

**Changed:** the board's rows no longer fade while they turn in, so their letters keep their contrast. The sentence on the municipal types and the served data file no longer count departments: that gap is fragile. The coverage of Part 4's intervals now has its worst case, 43%.

**Kept:** the site says, as the README does, that part of the urban finding rests on one of the 18 departments, and that boosting passes the rule without one of them. A first version of this branch had taken both sentences out; that made the site vaguer than the README on a limit, so they are back, with a test. No department is named.

**Cold read, listed and not acted on.** An AI agent with no knowledge of the study played a recruiter with two minutes, on 24 still frames at 375 px. It is not a person. With the system set to dark the frames are identical.

- **Understood:** where people left from, and that nothing in the 2002 census predicted it detectably better. It took the page for a research institute's report.
- **Stopped at:** the last map step, "model missed its calibration limits"; it would have stopped again at the table of associations.
- **Not found:** who made it (only the footer says so), what he did and what the AI models did, why the study exists and for whom, how to contact him.
- **Not understood:** "no fresh test", "Holm, 12 coefficients", "With a spatial term, twice", "Part 4 model", "(o09_no_calificados)", "linear mean (e)".
- **Worked:** the opening sentence, the ranked board, the map's key, the limits stated openly, the questions that should be refused.

`feat/gtm-m10-site-next` has a byline at the top and plainer words for the field names. The rest is open.

**Not run:** a screen reader, and five people who have not seen the site.

## UI audit, M8 site (T-814), 2026-12-20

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

## 2026-12-28: the first screen with B, C and D (branch feat/gtm-m10-first-screen, waiting for Hugo)

Run on the built site with the three commits, and on the site without them to tell new problems from old ones.

| Check | Result | What was seen |
|---|---|---|
| Palette, anti-defaults | PASS | no raw colour, 0 warnings |
| Token drift | PASS, light only | 0 off-token colours; `h1` at 28 px on phones, as before |
| Layout at 1280 and 375, reflow at 320 | PASS | 0 problems |
| Layout with a reader's own text spacing (1.4.12) | FAIL, accepted by the agent | no text lost and no sideways scroll, but 40% of the board above the fold (rule: 50%); passed before B and C |
| Every state | PASS | 14 controls, 64 states at each width; two planted faults (a field name, a changed number) caught |
| Poster frame, screen states, cold loads | PASS | 0 problems |
| axe | PASS on the settled page | 104 runs: 375, 768, 1280 and 1440 px, light and dark, every ticket and the figures table open |
| `a11y_check.mjs` | FAIL, not new | 8 contrast findings on the board (10 without the changes), read while its rows still flip |
| Lighthouse, median of 3 | PASS | 100, 100, 96; largest paint 755 ms (756 without the changes) |
| Layout shift, 22 widths, fast and slow network | PASS | 0.000 (0.028 at most without the changes) |

**Caused by the changes and fixed:** stacked, B and C left 36% of the board above the fold at 1280x720, so on wide screens the
lines sit side by side. The byline made the page jump at 375 px when the fonts arrived (0.17), so the text face is now preloaded.

**After an independent review, the same day** (the table above is the first version; these checks ran again on the fixed build):

| Check | Result | What was seen |
|---|---|---|
| Board rows wholly visible at first, sentence too | PASS | 390x664: 4 (first version 0, before B and C 4); 390x844: 9 (3, 9); 1280x720: 9 (8, 9) |
| Layout at 1280 and 375, reflow at 320 | PASS | 0 problems |
| Layout with a reader's own text spacing | FAIL, accepted by the agent | 46% of the board above the fold (rule: 50%); 40% in the first version |
| Every state, with content rules | PASS | 14 controls, 64 states |
| axe on the settled page | PASS | 104 runs, 0 violations |
| Layout shift, 16 widths | PASS | 0.000 |

At 320x568 no row shows at first, but the opening sentence does. Lighthouse was not run again.

**Older, not fixed:** 17 links under the 44 px target (all above 24); no mark for the current section; the assistant's source for
one answer still shows a section id. **Not run:** a screen reader, and five people who have not seen the site.

## 2026-12-28: the older problems (branch feat/gtm-m10-site-access, waiting for Hugo)

The section above lists these as "older, not fixed". Rerun on the built site after the fixes, beside the site before them.

| Problem | Before | After |
|---|---|---|
| Contrast while the board's rows flip (`a11y_check.mjs`) | 13 findings in this run (8 in the run above: it depends on when axe reads) | 0; the rows turn without fading, and a browser test stops the flip at five moments |
| Links and buttons under 44 px at 375 px | 17 | 0; a browser test measures all 39 at 320, 375, 768 and 1280 px, and that none overlap |
| Section id in a source line | 1 answer | 0; the section's name, checked against the document's heading |
| Current section in the links, also on a cold load | no mark | marked at 375, 768, 1280 and 1440 px, before and after the data arrives |

| Check | Result | What was seen |
|---|---|---|
| Palette, anti-defaults | PASS | no raw colour, 0 warnings |
| Token drift | PASS, light only | 0 off-token colours; `h1` at 28 px on phones, as before |
| Layout at 1280 and 375, reflow at 320 | PASS | 0 problems; 51% of the board above the fold (52% before, rule 50%) |
| Layout with a reader's own text spacing (1.4.12) | FAIL, as before | 40% of the board above the fold, the same as before these changes; no sideways scroll |
| Every state | PASS | the new section-id rule fails the site before the fix |
| Poster frame, screen states, cold loads | PASS | 0 problems |
| `a11y_check.mjs` | PASS | 0 problems, 0 targets under 44 px, reduced motion 0 endless animations |
| axe | PASS | 128 runs: 375, 768, 1280 and 1440 px, light and dark system setting, every ticket and the figures table open |
| Lighthouse, median of 3 | PASS | 100, 100, 96; largest paint 754 ms; layout shift 0.000 |

**The current section:** the decision of 2026-12-20 (item 9) was no mark, because the links scrolled away. They now stay at the top on screens at
least 821 px wide and 45 em (720 px) tall; sections, the map and focused controls stop under them. On phones, tablets and short windows
the pinned map needs that height, so the links still scroll away and the mark is seen only at the top of the page. It is `aria-current="location"`:
`page` stays on the footer trail.
**Dark:** left out on purpose by Hugo on 2026-12-19 (`docs/ui-plan.md`, row Theme; `site/design/DESIGN.md`, "The page is light only"). Not changed.
**Seen, not fixed:** a cold load of a section's address jumps to it once the sections above have loaded, which counts as a layout shift
of up to 0.96. The site before these changes does the same.
**An audit error:** the first rerun measured a blank page, because the test server kept an old `index.html`; its results were thrown away and every check
was run again. **Not run:** a screen reader, five people who have not seen the site, and Safari or Firefox.

## 2026-12-28: both branches joined (feat/gtm-m10-first-screen merged into feat/gtm-m10-site-access, waiting for Hugo)

The 44 px links took one row of the board from the first screen on phones. The room came back from gaps, not from text size or content: no gap
on either side of the links, whose targets already hold 12 px, and the board's caption on the heading line height (1.2).

| Check | Result | What was seen |
|---|---|---|
| Board rows wholly visible at first, sentence too | PASS | 375x667 and 390x664: 4, the fourth with 2 px to spare at 390x664; 390x844: 9; 1280x720: 9 |
| Targets | PASS | all 40 links and buttons outside a sentence are 44 px and none overlap, at 320, 375, 768 and 1280 px |
| Palette, anti-defaults, token drift (light) | PASS | no raw colour, 0 off-token colours; `h1` at 28 px on phones, as before |
| Layout at 1280 and 375, reflow at 320 | PASS | 55% of the board above the fold |
| Layout with a reader's own text spacing (1.4.12) | FAIL, not fixed | 43% of the board above the fold (rule: 50%); 46% on the first-screen branch alone; no sideways scroll |
| Every state, poster frame, screen states, cold loads | PASS | 0 problems |
| `a11y_check.mjs`; axe at 375, 768, 1280 and 1440 px | PASS | 0 problems; 128 runs, 0 violations |
| Lighthouse, median of 3 | PASS | 100, 100, 96; largest paint 752 ms; layout shift 0.000 |

**Fixed after this run:** the answer that names its document section in words had no "Reworded" mark; it has one, and a browser test holds every
ticket's text against the record. The unit and browser suites ran again, the other checks above did not. **Not run:** a screen
reader, five people who have not seen the site, and Safari or Firefox.

## 2026-12-28: on the next version of the study (branch feat/gtm-m10-site-next, waiting for Hugo)

The commits of both branches, moved onto `feat/gtm-m10-next` with its corrected figures and sentences. Run again on this build: 279 unit tests, 175 browser
tests (1 skipped), axe at 375, 768, 1280 and 1440 px (128 runs, 0 violations), and the rows on the first screen (4, 4, 9 and 9, as above). Looked at by
the agent at 390x664 and 1280x720. **Not run again:** Lighthouse, layout with text spacing, poster frame and the sweep of every state.

## 2026-12-29: brought up to the plainer words (branch feat/gtm-m10-site-next-6, waiting for Hugo)

`feat/gtm-m10-site-next` with `feat/gtm-m10-site-plain` merged into it: the design of the first, the wording of the second. On the built site: 281 unit and
175 browser tests, layout at 1280, 375 and 320 px, `a11y_check.mjs`, axe on every state at 4 widths, and the full sweep against the recomputed figures all pass.

**Open, and not new:** opening the page straight at `#desk` often shifts the layout once, within the first second (0.73 to 0.97 at most widths). `feat/gtm-m10-site-next` before the merge
does the same, so its earlier audit missed it: the shift depends on when the data arrives. A normal load shifts 0.000. Not fixed here.

Not run: Lighthouse, a cold read of the joined page, a screen reader.

## 2026-12-29: a link to a section, and the note on women and men

The open point above is closed for a followed or typed link. The page used to show its top and then jump to the section; it now opens on the section, before
anything is painted, and holds it there while the data loads. Chromium counted part of the old shift because the page scrolled and grew in the same frame, but
the jump was also there to see. Measured at 8 widths from 320 to 1440 px, for each section, with the data on time and with the board 0.4 s late:
at `/#desk` at most 0.059, at any section at most 0.064. What is left is a line at a section's edge making room for data.
Until the section is in place, what comes after it, below the screen, is hidden; any scroll, key or touch ends that at once.

**Open:** a reload waits for the data, as before, and can still shift. In a browser that does not keep the view when content above grows, scrolling during the
first second can still move the text; Safari and Firefox were not tried.

## 2026-12-29: ready to go online (branch feat/gtm-m10-site-launch)

On the built site: 298 unit and 197 browser tests (1 skipped), the full sweep against the recomputed figures (2,760 checks), the sweep of every control with
the content rules, layout, `a11y_check.mjs` and `check-live.mjs` pass. Lighthouse, median of 3 before the last wording changes: 100, 100, 96. A visit at 375 and
1280 px, light and dark, plain, with reduced motion, with WebGL off and on a slow network (400 ms, 50 kB/s): every section link, direct section links, and Back; 376 checks, 0 problems.
Not run: Safari and Firefox (their engines are not on this Mac), a screen reader, a real phone.
