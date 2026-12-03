# Brief B-042a: the seed in the URL and the type picker (spec brief)

## Goal
Chapters 4 and 5 need two small shared pieces: the run's seed kept in the URL (`?seed=`) with a "Run again" step, and a
type picker. The tests in `site/tests/seed-picker.test.tsx` must pass, and all other tests keep passing.
**Do not edit any test.**

## Files to read (only these)
- `site/tests/seed-picker.test.tsx`
- `site/src/app/selectedType.ts` (the pattern to follow for the URL state)
- **Do not open any other file.** You also use `TypesDoc` from `site/src/data/schema-types.ts`: `TypesDoc["types"]`
  is an array of `{ type_id: number; name: string; size: number; yes_rate: number; customers: … }`.
  Don't `cd`. Don't run `npm install`.

## 1. New file `site/src/app/seed.ts` (write exactly these exports, with no extra conditions)
Start with this comment:
```ts
/** The run's seed lives in the URL (?seed=), so a shared link or a reload shows the same 200 futures. "Run again"
 * moves to the next seed of a fixed sequence, so the page never needs Math.random. */
```
```ts
export const MAX_SEED = 4294967295;

/** 0..MAX_SEED for a plain decimal (no signs, spaces, decimals or leading zeros); null for anything else. */
export function parseSeedParam(value: string | null): number | null
//   null if value is null or does not match /^(?:0|[1-9]\d{0,9})$/; otherwise Number(value) if <= MAX_SEED, else null

/** The next seed: one step of a 32-bit linear congruential generator (Numerical Recipes constants). */
export function nextSeed(seed: number): number
//   (Math.imul(seed, 1664525) + 1013904223) >>> 0

/** [the seed in the URL, or fallback; a function that writes the next seed to the URL as a new history entry]. */
export function useSeed(fallback: number): [number, () => void]
//   [params, setParams] = useSearchParams(); seed = parseSeedParam(params.get("seed")) ?? fallback
//   runAgain = useCallback(() => setParams((current) => a copy of current with "seed" set to String(nextSeed(seed))),
//                          [seed, setParams])
//   (copy with new URLSearchParams(current), then .set: the other parameters keep their order)
```

## 2. New file `site/src/chapters/TypePicker.tsx`
Start with this comment:
```ts
/** Chooses the persona type for chapters 4 and 5. The choice is the same ?type= every chapter uses; without one, the
 * page shows the type with the highest real yes-rate. */
```
```ts
export type TypeSummary = Pick<TypesDoc["types"][number], "type_id" | "name" | "yes_rate">;

/** The chosen type, or the one with the highest yes-rate (the lowest type_id on a tie). */
export function shownType(selected: number | null, types: readonly TypeSummary[]): number
//   selected if not null; otherwise the type_id with the highest yes_rate (lowest type_id on a tie); 1 if types is empty

export function TypePicker({ types, value, onChange }:
  { types: readonly TypeSummary[]; value: number; onChange: (type: number) => void })
```
`TypePicker` renders exactly this structure:
```tsx
<label className="picker">
  <span className="eyebrow">Type</span>
  <select value={value} onChange={(event) => onChange(Number(event.target.value))}>
    {/* one <option key={t.type_id} value={t.type_id}>{t.type_id} · {t.name}</option> per type, sorted by type_id
        (sort a copy: never sort the types prop in place) */}
  </select>
</label>
```

## How to work
- Create the files with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own code with small targeted edits; never rewrite a file whole.

## Rules
- Only create these two files. No new dependencies. No `Math.random`, no `console`, no non-null assertions.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
