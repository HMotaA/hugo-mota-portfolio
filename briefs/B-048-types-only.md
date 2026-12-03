# Brief B-048: chapters 4 and 5 load the types, not the galaxy (spec brief; from the Lighthouse audit)

## Goal
Chapters 4 and 5 need only the ten types' names and yes-rates, but they load the whole site data, including the
327 KB galaxy. Add a loader for `types.json` alone and use it on both pages. The tests in
`site/tests/types-data.test.tsx` and `site/tests/chapters45.test.tsx` must pass, and all other tests keep passing.
**Do not edit any test.**

## Files to read (only these)
- `site/tests/types-data.test.tsx`
- `site/src/data/engineData.ts` (the pattern to copy exactly) and the two pages `site/src/chapters/Why.tsx`,
  `site/src/chapters/Try.tsx` (you change three lines in each)
- **Do not open any other file.** You also use, from `site/src/data/load.ts`: `checkContract(name, doc)`,
  `defaultFetch`, `type FetchJson`; and from `site/src/data/schema-types.ts`: `TypesDoc` (`doc.types` is the array of
  ten types). Don't `cd`. Don't run `npm install`.

## 1. New file `site/src/data/typesData.ts`
Start with this comment:
```ts
/** Loads only types.json (the ten persona types), for chapters that need the types' names and yes-rates but not the
 * galaxy: chapters 4 and 5 no longer download galaxy.json. Once per page visit. */
```
Copy the structure of `engineData.ts`, with these names and no extra checks:
```ts
/** Fetches types.json from base (default /data/v1) and checks its contract. */
export async function loadTypes(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<TypesDoc>
//   doc = await fetchJson(`${base}/types.json`); checkContract("types", doc); return doc as TypesDoc
export function typesData(): Promise<TypesDoc>      // shared load, as engineData()
export function resetTypesData(): void              // as resetEngineData()
export interface TypesDataState { data: TypesDoc | null; error: string | null }
export function useTypesData(): TypesDataState      // as useEngineData(), with typesData()
```

## 2. In both `Why.tsx` and `Try.tsx`, exactly these three changes
- `import { useSiteData } from "../data/useSiteData";` becomes `import { useTypesData } from "../data/typesData";`
- `const site = useSiteData();` becomes `const site = useTypesData();`
- `const types = site.data?.types.types ?? [];` becomes `const types = site.data?.types ?? [];`

Change nothing else.

## How to work
- Create the new file with the write tool; make the page changes with small edits. Run commands from the current folder.
- If a check fails, fix your own code with small targeted edits; never rewrite a file whole.

## Rules
- Only these three files. No new dependencies. No `console`, no non-null assertions, no `as` casts other than the
  `doc as TypesDoc` shown.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
