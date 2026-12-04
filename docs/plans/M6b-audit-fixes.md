# M6b plan: three fixes found by the new guards (v1)

| | |
|---|---|
| Status | **Draft, for the owner's approval** |
| Date | 2026-12-03 |
| Source | Studio mistake review (`studio/docs/mistake-review-2026-12-03.md`, studio PR #2): `repo_hazards.py`, `layout_check.mjs` and `claim_check.py` run on this repo's `main` (`17bb0c5`) |
| Branch and review | Branch `m6b` from `main` (`17bb0c5`); one pull request into `main`; preview at `m6b.customer-behavior-lab.pages.dev` |

## 1. What's wrong (measured on the built site, 2026-12-03)

1. **Chapter 5's verdict sentence is shown as a tiny pill (live since B-064).** `styles.css` defines `.verdict` twice:
   - line 138: chapter 5's verdict sentence (`Try.tsx:71`, `<p className="verdict">`);
   - line 202: chapter 6's Pass/Miss/Result badge (`Trust.tsx:18`).

   The later rule wins. Chapter 5's sentence ("App push leads for Previous responders: …") renders at 11 px,
   uppercase, inline-block, with a pill border. It's the same kind of clash as `.fig` in M6.
2. **Chapter 6's chart labels are too small on phones.** At 375 px the charts keep a minimum width (`560px`, and
   `400px` for the calibration chart), but their 12-unit labels still render at 10.5 px and 10.7 px. That's under the
   11 px floor in `ui-audit`. The smallest label is "What really happened".
3. **The M6 ui-audit summary overclaims.** `site/audit/ui-audit-m6.md`'s one-minute test says the personas "disagree
   with it as often when it's right as when it's wrong". The page itself says 78% vs 71% ("slightly more often").

## 2. The fixes

| # | Change | Who | Files |
|---|---|---|---|
| F1 | Rename chapter 6's badge class `verdict` to `rbadge`, keeping its `pass`/`miss`/`result` variants. Chapter 5 keeps `.verdict` | coder (B-072, exact-code) | `site/src/chapters/Trust.tsx`, `site/src/styles.css` (lines 202–203) |
| F2 | Phone chart widths: `.tfig .chart` from 560 to **600 px** (labels 11.25 px); `.tfig .chart.calib` from 400 to **420 px** (11.2 px). The charts already scroll inside their frame, so the page still doesn't scroll sideways | coder (same brief, 2 lines) | `site/src/styles.css` (the `@media (max-width: 600px)` block) |
| F3 | The one-minute summary restated with the numbers: "…and they doubted 78% of its correct "likely" calls and 71% of its wrong ones, so their doubts point to where to look, not to who is wrong." | judge (audit doc, not production code) | `site/audit/ui-audit-m6.md` |

**Alternative to F2 (not recommended):** raise the chart text to 13 units on phones only. Labels would grow, but the
desktop and phone charts would no longer match. F2 leaves the design unchanged and costs only a little more scrolling
inside the frame.

## 3. Tests first (judge, committed with B-072, so a red test can't land alone)

- `site/tests/styles.test.ts` (new): no selector is the whole selector of two top-level rules in `styles.css`. This is
  the `repo_hazards` rule as a unit test, so CI catches the next clash without the studio repo. It fails on `main`
  today (`.verdict`).
- `site/tests/chapter6.test.tsx`: the badges carry `rbadge pass|miss|result`; the whole sentence of each rule line is
  pinned as before.
- `site/e2e/site.spec.ts`: at 375 px, `/try`'s verdict sentence is not uppercase and not under 14 px, and every
  visible text on `/trust`, SVG included, renders at 11 px or more. This is `layout_check`'s rule in the e2e suite.
  At 1280×720, `/try`'s `canvas.fan` starts above the fold.

## 4. Order and gates

1. Judge: the tests above plus B-072 (exact code), then **`dry_run_brief.py` must exit 0** on the brief.
2. Coder: B-072 (Qwen3.6-35B-A3B). It needs a model loaded: per your request the models are being unloaded now, so
   this run reloads the 35B (about 20 GB) when you approve.
3. Judge: `compare_reference.py` (identical to the reference), `repo_hazards.py` (clean), `layout_check.mjs` (all 7
   chapters pass at 11 px), `claim_check.py` on `story.json` and `site/audit/`, Lighthouse on `/try` and `/trust`,
   ui-audit with screenshots of chapter 5's verdict and chapter 6's charts at 375 and 1,280 px. Then F3, the
   CHANGELOG and the LOG.
4. `gate.sh` (this repo gets a `.gates` file listing the CI steps, and the pre-push hook), push, confirm CI, open
   the PR. No merge until you say so.

## 5. Decisions for the owner

| # | Decision | Recommendation |
|---|---|---|
| M6b-1 | Approve fixes F1–F3 as above | Yes |
| M6b-2 | Phone charts: wider frame (F2) or larger text on phones | F2, the wider frame |
| M6b-3 | Add `.gates` and the pre-push hook to this repo in the same PR | Yes. It is the guard against F-014, F-015 and F-017 |
