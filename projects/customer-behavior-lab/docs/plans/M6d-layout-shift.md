# M6d plan: chapter 5 stops jumping while it loads (v1)

| | |
|---|---|
| Status | **Draft, for the owner's approval** |
| Date | 2026-12-04 |
| Source | CI's Lighthouse gate failed on `main` after the M6c merge (desktop `/try`: performance 89, 97 and 89 against a bar of 90; cumulative layout shift 0.231). **Pre-existing:** the live site before M6c measures the same shift (0.10–0.14 in a browser on the Mac). M6c didn't cause it; the slower CI machine makes it bigger |
| Branch | `m6d` in `hugo-mota-portfolio`, one PR into `main` |

## 1. What's wrong

When chapter 5's engine data finishes loading, two things move:
- the offer note and the "Run again" button shift down about 23 px;
- the "Whom to contact" section jumps.

A reader starting to read sees the page move. Google treats a layout shift over 0.1 as "needs improvement", and CI's Lighthouse bar fails it two times in three.

## 2. The fix (judge investigates first, then one exact-code brief, B-074)

1. **Investigate:** record which element changes size, and why, with a per-element trace (as in this plan's source
   measurement).
2. **Fix by reserving space:** while the data loads, the chart, verdict and contact areas keep the height they'll
   have when loaded (a sized placeholder), so nothing below them moves. No content change.

## 3. Tests first (judge)

- **End-to-end:** on `/try` at 1350×940, the total layout shift measured in the browser stays under **0.02**, on
  five loads in a row.
- The interaction sweep and all 14 gates must still pass. Lighthouse's desktop `/try` must pass on three CI runs in a
  row.

## 4. Decisions for the owner

| # | Decision | Recommendation |
|---|---|---|
| M6d-1 | Approve the fix | Yes |
| M6d-2 | While M6d is built: re-run only the failed CI job, so the M6c fix (already merged and correct) goes live, or hold the deploy until M6d lands | Re-run once. The shift is already live today, and M6c doesn't make it worse. If the re-run fails, hold until M6d |
