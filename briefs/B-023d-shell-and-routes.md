# Brief B-023d: the page frame and the seven routes (spec brief for the shell, exact code for the rest)

## Goal
1. Create `site/src/app/Shell.tsx` from the spec below.
2. Create `site/src/app/ChapterPlaceholder.tsx` exactly as given.
3. Replace `site/src/App.tsx` exactly as given.

The tests in `site/tests/app.test.tsx` and all other tests must pass. **Do not edit any test.**

## Files to read (only these)
- `site/tests/app.test.tsx`
- `site/src/app/chapters.ts` and `site/src/app/selectedType.ts` (read only: `CHAPTERS`, `chapterByPath`,
  `useSelectedType`, `withType`)
- **Do not open any other file.** Don't `cd`. Don't run `npm install`.

## Context
Every chapter sits inside one frame: a "Skip to content" link, the chapter bar (brand name, then one link per chapter,
the current one marked) and the main landmark. The chosen persona type (`?type=`) travels with every chapter link.
Routing is `react-router` 8 (`NavLink`, `Outlet`, `useLocation`, `Routes`, `Route`, `BrowserRouter`, as in version 6/7).
`NavLink` sets `aria-current="page"` on the active link by itself; the styles already target that attribute.

## 1. `site/src/app/Shell.tsx` (spec; write exactly this, with no extra elements or conditions)
```tsx
/** The frame around every chapter: skip link, chapter bar (the chosen type travels with every link), main landmark. */
import { useEffect } from "react";
import { NavLink, Outlet, useLocation } from "react-router";
import { CHAPTERS, chapterByPath } from "./chapters";
import { useSelectedType, withType } from "./selectedType";

export const SITE_NAME = "Customer Behavior Lab";

/** "<chapter title> · Customer Behavior Lab", or "Page not found · ..." off the seven paths. */
export function pageTitle(pathname: string): string
//   `${chapterByPath(pathname)?.title ?? "Page not found"} · ${SITE_NAME}`   (a middle dot, U+00B7, between spaces)

export function Shell()
//   const { pathname } = useLocation();  const [selected] = useSelectedType();
//   useEffect(() => { document.title = pageTitle(pathname); }, [pathname]);
//   Render, in this order (a fragment):
//     <a className="skip" href="#main">Skip to content</a>
//     <nav className="chapters" aria-label="Chapters"><div className="wrap">
//       <span className="brand">{SITE_NAME}</span>
//       for each chapter in CHAPTERS:
//         <NavLink key={chapter.n} to={{ pathname: chapter.path, search: withType("", selected) }} end>
//           <b>{chapter.n}</b>{chapter.title}
//         </NavLink>
//     </div></nav>
//     <main id="main" tabIndex={-1}><Outlet /></main>
```
`end` matters: without it the "/" link would be marked current on every page.

## 2. `site/src/app/ChapterPlaceholder.tsx` (copy exactly)
```tsx
/** What a chapter shows until its content is built, and the page for any unknown path. */
import { Link } from "react-router";
import type { Chapter } from "./chapters";

export function ChapterPlaceholder({ chapter }: { chapter: Chapter }) {
  return (
    <section className="ch" aria-labelledby={`chapter-${chapter.n}`}>
      <div className="wrap">
        <p className="eyebrow">Chapter {chapter.n} of 7</p>
        <h1 id={`chapter-${chapter.n}`}>{chapter.title}</h1>
        <p className="lede">{chapter.question}</p>
        <p className="chip">Coming in {chapter.arrives ?? "M3"}</p>
      </div>
    </section>
  );
}

export function NotFound() {
  return (
    <section className="ch" aria-labelledby="not-found">
      <div className="wrap">
        <h1 id="not-found">Page not found</h1>
        <p className="lede">
          This page isn't part of the story. <Link to="/">Start at chapter 1</Link>.
        </p>
      </div>
    </section>
  );
}
```

## 3. `site/src/App.tsx` (replace the whole file with exactly this)
```tsx
/** The app root: the seven chapter routes inside the shell, and a not-found page for every other path. */
import { BrowserRouter, Route, Routes } from "react-router";
import { ChapterPlaceholder, NotFound } from "./app/ChapterPlaceholder";
import { CHAPTERS } from "./app/chapters";
import { Shell } from "./app/Shell";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Shell />}>
        {CHAPTERS.map((chapter) => (
          <Route key={chapter.n} path={chapter.path} element={<ChapterPlaceholder chapter={chapter} />} />
        ))}
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
```

## How to work
- Write the three files with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix only `Shell.tsx` with small targeted edits; never change the given files.

## Rules
- Only these three files. No new dependencies. No colour literals, no `console` calls, no inline styles.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`.
