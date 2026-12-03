# Brief B-038: engine data loading and lazy chapters 4, 5 and 7 (spec brief)

## Goal
Load `engine.json` only for chapters 4 and 5, and load the code of chapters 4, 5 and 7 lazily, so the home page's first
load does not grow. The tests in `site/tests/engine-data.test.tsx` and `site/tests/app.test.tsx` must pass, and all
other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/engine-data.test.tsx` and `site/tests/app.test.tsx`
- `site/src/App.tsx`, `site/src/data/useSiteData.ts` (the pattern to copy), `site/src/app/chapters.ts`
- **Do not open any other file.** What else you use (all already written):
  - `site/src/data/load.ts`: `checkContract(name, doc)`, `type FetchJson = (url: string) => Promise<unknown>`, and a
    private `const defaultFetch: FetchJson`.
  - `site/src/data/schema-types.ts`: `EngineDoc`; `doc.cells.R | B | S` each have `shape: number[]` and the arrays
    `alpha`, `beta`, `n_w`.
  - `site/src/app/ChapterPlaceholder.tsx`: `ChapterPlaceholder({ chapter }: { chapter: Chapter })`.
  - Don't `cd`. Don't run `npm install`.

## Changes (write exactly these, with no extra conditions)

### 1. `site/src/data/load.ts`: one edit
Export the default fetch, with a doc comment. Replace the line `const defaultFetch: FetchJson = async (url) => {` with:
```ts
/** fetch() returning the parsed JSON; throws on an HTTP error. */
export const defaultFetch: FetchJson = async (url) => {
```
Change nothing else in this file.

### 2. `site/src/app/chapters.ts`: add at the end
```ts
/** The chapter numbered n (1-7); throws for any other number. */
export function chapterNumber(n: number): Chapter
//   find the chapter in CHAPTERS whose n equals n; if none: throw new Error(`No chapter ${n}`); else return it
```

### 3. New file `site/src/data/engineData.ts`
Start with this comment:
```ts
/** Loads the engine data (engine.json) for chapters 4 and 5 only, once per page visit. Kept apart from loadSiteData so
 * the home page never fetches it. */
```
Exports:
```ts
/** Fetches engine.json from base (default /data/v1), checks its contract and that every table array fills its shape. */
export async function loadEngineData(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<EngineDoc>
//   doc = await fetchJson(`${base}/engine.json`); checkContract("engine", doc)
//   for name in R, B, S (in this order): expected = product of cells[name].shape
//     for field in alpha, beta, n_w (in this order): if the array's length !== expected, throw
//       new Error(`engine.json: cells.${name}.${field} holds ${length} values, expected ${expected}`)
//   return the document (the same object, cast to EngineDoc)

export function engineData(): Promise<EngineDoc>       // shared load, as siteData() in useSiteData.ts
export function resetEngineData(): void                 // as resetSiteData()
export interface EngineDataState { data: EngineDoc | null; error: string | null }
export function useEngineData(): EngineDataState        // as useSiteData(), with engineData()
```
Copy `useSiteData.ts`'s structure for the last four (module-level `pending`, `??=`, the `live` flag, the error
message); only the names and types change.

### 4. Three new files, exactly this (one per lazy chapter)
`site/src/chapters/Why.tsx`:
```tsx
/** Chapter 4, "Why they say yes or no": loaded lazily, so its code stays out of the first load. A placeholder until B-042. */
import { ChapterPlaceholder } from "../app/ChapterPlaceholder";
import { chapterNumber } from "../app/chapters";

export default function Why() {
  return <ChapterPlaceholder chapter={chapterNumber(4)} />;
}
```
`site/src/chapters/Try.tsx`: the same with `5`, `"Try it"`, `B-042` and the function name `Try`.
`site/src/chapters/Built.tsx`: the same with `7`, `"How it's built"`, `B-043` and the function name `Built`.

### 5. `site/src/App.tsx`
- Extend the top comment with: ` Chapters 4, 5 and 7 load lazily, so their code (and the engine) stays out of the first
  load.`
- Import `lazy`, `Suspense` and `type ComponentType` from `"react"`.
- Add a module-level map from path to lazy page:
  ```ts
  const LAZY: Record<string, ComponentType> = {
    "/why": lazy(() => import("./chapters/Why")),
    "/try": lazy(() => import("./chapters/Try")),
    "/built": lazy(() => import("./chapters/Built")),
  };
  ```
- Add and export this component, exactly:
  ```tsx
  /** Shown while a lazy chapter's code loads. */
  export function ChapterLoading() {
    return (
      <section className="ch">
        <div className="wrap">
          <p className="chip" role="status">
            Loading the chapter…
          </p>
        </div>
      </section>
    );
  }
  ```
- In the routes for chapters after 2: `const Page = LAZY[chapter.path]`. If `Page` is undefined the element stays
  `<ChapterPlaceholder chapter={chapter} />`; otherwise it is `<Suspense fallback={<ChapterLoading />}><Page /></Suspense>`.
  Keep the routes for `/`, `/types` and `*`, and `App`, unchanged.

## How to work
- Create new files with the write tool and change existing ones with small edits; run commands from the current folder.
- If a check fails, fix your own code with small targeted edits; never rewrite a file whole.

## Rules
- Only change the files named above: 4 new, 3 edited. No new dependencies. No `console`, no non-null assertions.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
