# Brief B-044: the ?bench speed check (spec brief)

## Goal
M4 asks how long a reseed (200 futures of every cell) takes on a phone, where there is no console. With `?bench` in
the URL, chapter 5 times 10 reseeds after 2 warm-ups and shows the median. The tests in `site/tests/bench.test.tsx`
must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/bench.test.tsx`
- `site/src/chapters/Try.tsx` (you add one import and one line)
- **Do not open any other file.** You also use `runEngine(doc, seed)` from `site/src/engine/run.ts` and the type
  `EngineDoc` from `site/src/data/schema-types.ts`. Don't `cd`. Don't run `npm install`.

## 1. New file `site/src/engine/bench.ts` (write exactly these exports, with no extra conditions)
Start with this comment:
```ts
/** The ?bench measurement (M4 done-when 5): how long a reseed of every future takes on this device, as the median of
 * warm runs. Each run uses a new seed, so every run draws anew. */
```
```ts
export interface BenchResult {
  median: number;   // milliseconds, the median of times
  times: number[];  // milliseconds per timed run, in order
}

/** The median of values (the mean of the middle two for an even count); 0 for none. */
export function median(values: readonly number[]): number
//   sort a COPY ascending; empty -> 0; odd length -> the middle value; even -> mean of the two middle values

/** Times `runs` reseeds after `warm` untimed ones (seeds 1, 2, 3, … in order). */
export function benchReseed(doc: EngineDoc, runs = 10, warm = 2, now: () => number = () => performance.now()): BenchResult
//   for k in 0..warm-1: runEngine(doc, 1 + k)
//   for k in 0..runs-1: t0 = now(); runEngine(doc, 1 + warm + k); times.push(now() - t0)
//   (exactly two now() calls per timed run, in that order: the test's clock depends on it)
//   return { median: median(times), times }
```

## 2. New file `site/src/chapters/BenchNote.tsx`
Start with this comment:
```ts
/** With ?bench in the URL, chapter 5 times 10 reseeds on this device and shows the median, for phones, which have no
 * console. It starts half a second after the engine loads, so the page draws first. Nothing shows without ?bench. */
```
```ts
export const BENCH_DELAY_MS = 500;
export function BenchNote({ doc }: { doc: EngineDoc | null })
//   [params] = useSearchParams(); on = params.has("bench"); [result, setResult] = useState<BenchResult | null>(null)
//   useEffect: if !on or !doc, do nothing; otherwise timer = setTimeout(() => setResult(benchReseed(doc)), BENCH_DELAY_MS)
//              and return a cleanup that calls clearTimeout(timer). Dependencies [on, doc].
//   if !on: return null
//   otherwise render <p className="note bench" role="status"> with, while result is null, the text
//     "Timing 10 reseeds…"
//   and once there is a result:
//     `Reseed of 200 futures: median ${result.median.toFixed(0)} ms over ${result.times.length} runs, after 2 warm-ups.`
```

## 3. `site/src/chapters/Try.tsx`: two small edits
- Add `import { BenchNote } from "./BenchNote";` with the other imports from `"./…"`.
- Add `<BenchNote doc={doc} />` as the last child of `<div className="wrap">`, right after the closing `) : null}`
  of the `{fan && doc ? (` block. Change nothing else.

## How to work
- Create new files with the write tool and change `Try.tsx` with small edits; run commands from the current folder.
- If a check fails, fix your own code with small targeted edits; never rewrite a file whole.

## Rules
- Only these three files. No new dependencies. No `console`, no non-null assertions, no `Math.random`.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
