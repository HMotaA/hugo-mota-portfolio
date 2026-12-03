# Brief B-044a: median without casts (exact-code brief)

## Goal
Remove the two `as number` casts from `median` in `site/src/engine/bench.ts`; behaviour stays the same. All tests keep
passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/engine/bench.ts`. **Do not open any other file.** Don't `cd`.

## Change
Replace these three lines in `median`:
```ts
  const lo = sorted[mid - 1] as number;
  const hi = sorted[mid] as number;
  return sorted.length % 2 === 1 ? hi : (lo + hi) / 2;
```
with exactly these two:
```ts
  const hi = sorted[mid] ?? 0;
  return sorted.length % 2 === 1 ? hi : ((sorted[mid - 1] ?? 0) + hi) / 2;
```
Change nothing else.

## Rules
- Only this file; one small edit. No `as` casts, no non-null assertions.
- **After your edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
