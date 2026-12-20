---
name: site-chapter
description: Use for any M8 task that adds or changes a site chapter, component, chart, map or site data export (site/**, src/site_export.py).
---

# Site chapter

1. Read `docs/plans/SITE.md` (tokens, badges, chapter row, component spec) and Customer Behavior Lab's
   `design/DESIGN.md`.
2. Data first: the chapter's JSON comes from `make site-data` and validates against `contracts/site_table` or
   `replay`. No number typed in a component.
3. One component per brief (coder); you write its Vitest and Playwright tests first, including: renders from
   fixture JSON; keyboard focus order; text summary present; table toggle; reduced-motion state; ecological sentence
   present in every state that shows a group; suppressed cells patterned with the label.
4. After the coder: `npm run check`, e2e at 375/768/1,024/1,440 px, axe 0 violations, palette_check for new colour
   pairs, `claim_check.py` on chapter text.
5. Screenshot each width into `site/audit/shots/` and look at them yourself before the PR.
6. **Never round a number twice.** A value the exporter already rounded (three significant digits in the site JSON)
   is shown as stored, through `storedPct` or `signed` in `site/src/findings/words.ts`, never through `toFixed` or
   another rounding. Only a rate the component computes from two counts is rounded, once (`pct`). Never derive a shown
   number from other rounded numbers: export it. The test pins the displayed string against the stored value (M8:
   an interval bound stored as −0.135 was shown as −0.14, and an odds-ratio bound computed from a rounded log
   interval showed 3.03 for 3.05).
7. **Every e2e test waits for its data before it measures.** Before counting, sizing or checking anything that
   appears only after a JSON loads (the map button, a table, the findings), wait for one element that proves the
   data arrived: `await expect(<that element>).toBeVisible()`. Then count. A count taken before the load passes
   or fails by timing (M8: the target test counted 12 of 13 controls; this race happened 3 times). Run a new e2e
   spec 3 times before the PR; it must pass all 3.
