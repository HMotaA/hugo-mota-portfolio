# Brief B-109: copy fixes from the cold read (exact-code brief, four one-line edits)

## Goal
Edit `site/src/board/DepartureBoard.tsx`, `site/src/findings/FindingsList.tsx`, `site/src/findings/words.ts` and
`site/src/limits/Limits.tsx` exactly as below. The tests in `site/tests/board.test.tsx`, `site/tests/departures.test.tsx`,
`site/tests/findings-lines.test.tsx`, `site/tests/findings-list.test.tsx` and `site/tests/limits.test.tsx` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/board/DepartureBoard.tsx`
- `site/src/findings/FindingsList.tsx`
- `site/src/findings/words.ts`
- `site/src/limits/Limits.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, after a cold reader of the page (2026-12-20) flagged wording that says more than its numbers: "predicts as well
as any model" and "cut the error" for a gain whose interval includes zero; "the readers help" with no number behind
it; "rates by trait" that the page does not show; "every share is a lower bound" applied to shares it does not
cover; "test departments" never defined; and a national base that did not say it counts published municipalities
only. Each fix changes words only, never a number.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
```

Reference ran: `npm --prefix site run check` (192 of 192 tests, build) and `npm --prefix site run e2e` (29 of 29, 1 skipped by
design: the phone-only desk test at 1440 px), 2026-12-20.

## Known pitfalls
- Each change is inside an existing string or template literal: change only the words shown, keep the `${...}` parts as they are.
- Copy every line exactly; keep each file's final newline.

## How to work
- Edit with small targeted edits, never rewriting a file. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit the four files named in the goal.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/board.test.tsx tests/departures.test.tsx tests/findings-lines.test.tsx tests/findings-list.test.tsx tests/limits.test.tsx`
