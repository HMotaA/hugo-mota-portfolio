# Ready: the site's opening sentence (question 5)

**Replaced on 2026-12-30.** Hugo chose another text: "Emigration is uneven across Guatemala. No model built on 2002 conditions predicted where people left in 2008 to 2018 detectably better than each department's earlier emigration, itself a weak guide." What follows is the earlier proposal, kept as a record.

Cost to undo: cheap. One revert restores it; `site/tests/app.test.tsx` checks the exact text.

**New sentence:** "Emigration leaves Guatemala from a few places, and no model built on 2002 conditions predicted where people
left in 2008 to 2018 detectably better than each department's earlier emigration."

**What changes:** the line under the title (`site/src/App.tsx`), its test, and the storyline in `docs/ui-plan.md`. The README
already says the same. The page has no description or social text to change. No number changes.

**What stays:** old briefs and the three rejected mockups keep the old sentence as records; `site/design/directions.md` says it is wrong.

**What "yes" does:** this change is merged into the published branch with its own pull
request. The site itself is not put online by this.

**How to undo:** `git revert` the branch's commit.

**What the sentence leaves out** (all in `docs/results-prediction.md`; the site's findings page gives each point in short):
- The 4 test departments question it, but weakly: there, boosting missed by 0.79 points less, over the bar. Chance alone passes that bar in 30% to 63% of
  groups of 4 (`docs/checks/committee/`), so it names no winner.
- It is fragile: without one of the 18 departments, boosting gains 0.73 points (0.1 to 1.2) and passes the rule (exploratory).
- A municipality's own record of 2002–2007 does better, alone or with 2002 conditions. It comes from the 2018 census, so those are not models of 2002
  conditions alone (exploratory).

**Checked on 2026-12-26, before the site changed again:**
- Typecheck, lint, 232 unit tests and the build pass; in the browser tests, 72 pass and 1 is skipped.
- At 390 px the sentence takes 5 lines, at 1280 px 3 lines, with no sideways scroll or cut text.
- The site is light only (Hugo, 2026-12-19), so a phone in dark mode shows the same light page; both were captured.

**Checked again on 2026-12-28,** on the corrected version: typecheck, lint, 252 unit tests and the build pass. The browser tests were not run again.
