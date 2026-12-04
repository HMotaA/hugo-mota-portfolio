# M6c plan: two fixes found by the interaction sweep (v1)

| | |
|---|---|
| Status | **Draft, for the owner's approval** |
| Date | 2026-12-04 |
| Source | ui-audit 2b, the first full interaction sweep (1,712 states, 7 chapters, 1280 and 375 px, content rules in `site/audit/content_check.mjs`) |
| Branch | `m6c` in `hugo-mota-portfolio`, one PR into `main` |

## 1. What's wrong

1. **Chapter 5 shows a label that contradicts its own number.** For type 5 (Missing-data group), the leading channel is
   within 1 point of the best in 159 of 200 futures (79.5%). The page rounds that to "80%" but labels it "Leaning";
   its own explanation says 80% or more is "Robust". The label is right (79.5% is under the bar, which was fixed before
   any result). The number misleads. The table under the chart has the same rounding. Found in every offer
   combination for type 5, at both widths.
2. **On phones, "Show as a table" makes the whole page scroll sideways** (the table is 403 px wide on a 375 px screen,
   with no scrolling frame of its own).

## 2. The fixes (one exact-code brief, B-073)

| # | Change | Files |
|---|---|---|
| F1 | Say the count, which is exact and needs no rounding: "within 1 point of the best in **159 of 200** futures (Leaning)". In the table: "159 of 200". Labels unchanged (they follow the pre-registered thresholds) | `site/src/chapters/fan.ts` (`verdictText`), `site/src/chapters/Try.tsx` (table cell) |
| F2 | Put the table in the scrolling frame the other tables already use (`.tablewrap`) | `site/src/chapters/Try.tsx` |

**Alternative to F1 (not recommended):** keep the percentage and show one decimal ("79.5%"). That's exact too, but
it's the only decimal on the page.

## 3. Tests first (judge)

- Unit: the verdict reads "in N of 200 futures"; for type 5 with the example offer it says "159 of 200" and "Leaning".
- Content rule: the label agrees with N/200 by the stated thresholds; every table row too.
- End-to-end: at 375 px, opening the table adds no sideways scroll.
- Then the full sweep must report 0 problems before review.

## 4. Decisions for the owner

| # | Decision | Recommendation |
|---|---|---|
| M6c-1 | F1 as a count ("159 of 200") or with one decimal ("79.5%") | The count |
| M6c-2 | Approve F2 | Yes |
