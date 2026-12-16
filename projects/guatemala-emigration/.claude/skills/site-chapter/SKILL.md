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
