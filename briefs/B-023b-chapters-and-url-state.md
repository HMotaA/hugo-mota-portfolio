# Brief B-023b: the seven chapters and the chosen type in the URL (spec brief, TypeScript)

## Goal
Create two files, `site/src/app/chapters.ts` and `site/src/app/selectedType.ts`, with the exports below. The tests in
`site/tests/app-state.test.tsx` must pass. **Do not edit any test.**

## Files to read (only these)
- `site/tests/app-state.test.tsx`
- **Do not open any other file.** Don't `cd`. Don't run `npm install`.

## Context
The site is one story in seven chapters, each at its own path so a link opened cold works. A persona type chosen in
one chapter stays chosen in the next: it lives in the URL as `?type=1` to `?type=10`. Routing uses `react-router`
(version 8, already installed: `useSearchParams` works as in version 6/7).

## `site/src/app/chapters.ts` (copy the data exactly)
```ts
/** The seven chapters of the story (PR-001 v4.7), in reading order. Each has its own path so a cold link works. */
export interface Chapter {
  /** 1-7, the reading order. */
  n: number;
  path: string;
  title: string;
  /** The question the chapter answers (shown on its placeholder until it is built). */
  question: string;
  /** When the chapter's content arrives; null once it is built. */
  arrives: string | null;
}

export const CHAPTERS: readonly Chapter[] = [
  { n: 1, path: "/", title: "Meet them", question: "Who are the bank's customers?", arrives: null },
  { n: 2, path: "/types", title: "Ten kinds of people", question: "Who says yes?", arrives: null },
  { n: 3, path: "/persona", title: "What the numbers can't see", question: "Why does a 30% customer still say no?", arrives: "M5" },
  { n: 4, path: "/why", title: "Why they say yes or no", question: "Where does the offer lose people?", arrives: "M4" },
  { n: 5, path: "/try", title: "Try it", question: "What would my offer do?", arrives: "M4–M5" },
  { n: 6, path: "/trust", title: "Can we trust it?", question: "Does it hold up?", arrives: "M6" },
  { n: 7, path: "/built", title: "How it's built", question: "What's real, what's synthetic?", arrives: "v0.1" },
];
```
Plus one function:
```ts
/** The chapter at a pathname; a trailing slash is ignored ("/types/" is "/types"). Undefined for any other path. */
export function chapterByPath(pathname: string): Chapter | undefined
//   path = pathname.length > 1 ? (pathname.replace(/\/+$/, "") || "/") : pathname
//   return CHAPTERS.find((chapter) => chapter.path === path)
//   (No lower-casing: "/Types" is not a chapter. An empty string is not a chapter.)
```

## `site/src/app/selectedType.ts`
```ts
/** The chosen persona type lives in the URL (?type=1 to ?type=10), so a chapter opened from a cold link keeps it. */
import { useCallback } from "react";
import { useSearchParams } from "react-router";

/** 1-10 for "1".."10" exactly (no signs, spaces, decimals or leading zeros); null for anything else or no value. */
export function parseTypeParam(value: string | null): number | null
//   if value === null or !/^(?:[1-9]|10)$/.test(value): return null;  return Number(value)

/** The search string with ?type set to type (or removed when null), other parameters kept in order. */
export function withType(search: string, type: number | null): string
//   params = new URLSearchParams(search); null -> params.delete("type"); else params.set("type", String(type))
//   text = params.toString(); return text ? `?${text}` : ""

/** [the chosen type or null, a setter that writes it to the URL as a new history entry]. */
export function useSelectedType(): [number | null, (type: number | null) => void]
//   const [params, setParams] = useSearchParams();
//   const selected = parseTypeParam(params.get("type"));
//   const select = useCallback(
//     (type: number | null) => setParams((current) => new URLSearchParams(withType(current.toString(), type))),
//     [setParams],
//   );
//   return [selected, select];
```

## Known pitfalls
- Use `Number(value)` only after the regular expression has accepted the text (`Number(" 3")` is 3).
- `URLSearchParams.set` keeps an existing parameter's position; that is what the tests expect.

## How to work
- Create both files with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create these two files. No new dependencies. No colour literals, no `console` calls.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
