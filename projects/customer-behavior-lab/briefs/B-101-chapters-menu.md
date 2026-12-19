# Brief B-101: a "Chapters" button lists all seven chapter names, at every width (exact-code brief; M7 part A2, option b of the bar, decided by Claude on Hugo's delegation, 2026-12-19)

## Goal
Three cold readers couldn't find "What would my offer do?" from the bar's numbers. After this brief the bar ends with a
real button, "All chapters" ("All" under 1,024 px, with the hidden word still read), that opens a list of all seven
numbered names. Escape closes it and puts focus back on the button; following a link closes it. The current chapter is
marked in the list without the accent.

Apply exactly the diff below. The unit tests (`site/tests/`) must all pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/app/Shell.tsx` and `site/src/styles.css`, only to apply the edits. **Do not open any other file.**
  Don't `cd`.
- Do not read `docs/`, `briefs/`, `design/`, `reports/`, `site/tests/` or `site/e2e/`: everything you need is in
  this brief.
- Edit files only with the edit tool. If the edit tool is refused, stop and report it; never write a file from the
  shell.

## Apply exactly this diff; change nothing else
```diff
--- a/site/src/app/Shell.tsx
+++ b/site/src/app/Shell.tsx
@@ -1,7 +1,7 @@
 /** The frame around every chapter: skip link, chapter bar (the chosen type travels with every link), main landmark,
  * and a byline that names who made it. The current chapter is found with chapterByPath, so a cold link with a
  * trailing slash ("/types/", as the host serves it) still marks it, and the bar scrolls it into view. */
-import { useEffect, useRef } from "react";
+import { useEffect, useRef, useState } from "react";
 import { Link, Outlet, useLocation } from "react-router";
 import { CHAPTERS, chapterByPath } from "./chapters";
 import { FpsMeter } from "./FpsMeter";
@@ -21,6 +21,12 @@
   const [selected] = useSelectedType();
   const current = chapterByPath(pathname);
   const currentLink = useRef<HTMLAnchorElement>(null);
+  const menuButton = useRef<HTMLButtonElement>(null);
+  // the list is open only on the chapter it was opened on, so following any link closes it
+  const here = current?.n ?? 0;
+  const [openOn, setOpenOn] = useState<number | null>(null);
+  const menuOpen = openOn === here;
+  const setMenuOpen = (open: boolean) => setOpenOn(open ? here : null);
 
   useEffect(() => {
     document.title = pageTitle(pathname);
@@ -30,6 +36,17 @@
     currentLink.current?.scrollIntoView?.({ block: "nearest", inline: "center" });
   }, [current]);
 
+  useEffect(() => {
+    if (!menuOpen) return;
+    const onKey = (e: KeyboardEvent) => {
+      if (e.key !== "Escape") return;
+      setOpenOn(null);
+      menuButton.current?.focus();
+    };
+    document.addEventListener("keydown", onKey);
+    return () => document.removeEventListener("keydown", onKey);
+  }, [menuOpen]);
+
   return (
     <>
       <a className="skip" href="#main">Skip to content</a>
@@ -51,7 +68,32 @@
               </Link>
             );
           })}
+          <button
+            ref={menuButton}
+            type="button"
+            className="menu"
+            aria-expanded={menuOpen}
+            aria-controls="chapter-menu"
+            onClick={() => setMenuOpen(!menuOpen)}
+          >
+            {"All "}<span className="wide">chapters</span>
+          </button>
         </div>
+        {menuOpen ? (
+          <ol id="chapter-menu" className="chapter-menu">
+            {CHAPTERS.map((chapter) => (
+              <li key={chapter.n}>
+                <Link
+                  to={{ pathname: chapter.path, search: withType("", selected) }}
+                  aria-current={current?.n === chapter.n ? "page" : undefined}
+                  onClick={() => setMenuOpen(false)}
+                >
+                  {`${chapter.n}. ${chapter.title}`}
+                </Link>
+              </li>
+            ))}
+          </ol>
+        ) : null}
       </nav>
       <main id="main" tabIndex={-1}>
         <Outlet />
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -289,14 +289,27 @@
 /* each link's name is one hidden line, "Chapter n: name"; the number and name it shows are hidden from screen readers,
    so the name is never split and no aria-label can disagree with what the link shows (WCAG 2.5.3) */
 nav.chapters .vh { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap }
+/* "Chapters" opens the list of all seven names, so the bar never needs every name to fit (the numbers alone failed
+   three cold readers, 2026-12-19) */
+nav.chapters button.menu { margin-left: auto; flex: none; font: 500 12px var(--font-data); color: var(--star); background: none; border: 1px solid var(--rule); border-radius: 999px; padding: 6px 10px; min-height: 24px; cursor: pointer }
+nav.chapters button.menu[aria-expanded="true"] { background: var(--panel) }
+/* under 1,024 px the button reads "All" and keeps "All chapters" as its name (the hidden word is still read) */
+@media (max-width: 1023px) {
+  nav.chapters button.menu .wide { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap }
+}
+nav.chapters .chapter-menu { position: absolute; top: 100%; right: max(16px, calc((100vw - 1320px) / 2)); margin: 4px 0 0; padding: 6px; list-style: none; background: var(--panel); border: 1px solid var(--rule); border-radius: 12px; width: max-content; max-width: calc(100vw - 32px); z-index: 7 }
+nav.chapters .chapter-menu a { display: block; padding: 8px 12px; white-space: normal; text-align: left; border-radius: 8px; color: var(--star) }
+nav.chapters .chapter-menu a:hover { background: var(--veil-mid) }
+nav.chapters .chapter-menu a[aria-current="page"] { font-weight: 700; background: var(--veil-mid) }
 /* a number shows its chapter's name on hover and on keyboard focus: a label under the bar, centred, so it is never cut */
 nav.chapters a:not([aria-current="page"]) { position: static }
 nav.chapters a:not([aria-current="page"]):is(:hover, :focus-visible) .t { top: 100%; left: 50%; transform: translateX(-50%); width: max-content; max-width: calc(100vw - 32px); height: auto; overflow: visible; clip-path: none; white-space: normal; margin-top: 4px; padding: 4px 10px; border: 1px solid var(--rule); border-radius: 8px; background: var(--panel); color: var(--star); z-index: 6 }
 @media (max-width: 640px) {
   nav.chapters .brand { display: none }
+  nav.chapters button.menu { padding: 6px 8px }
   nav.chapters .wrap { height: auto; min-height: 48px; padding-block: 4px; gap: 0 }
   nav.chapters a { min-width: 24px; padding: 6px 4px; text-align: center }
-  nav.chapters a[aria-current="page"] { white-space: normal; min-width: 0; flex: 0 1 auto; line-height: 1.25; padding: 4px 6px; border-radius: 12px; text-align: left; display: flex; align-items: baseline }
+  nav.chapters a[aria-current="page"] { white-space: normal; min-width: 0; min-height: 24px; flex: 0 1 auto; line-height: 1.25; padding: 4px 6px; border-radius: 12px; text-align: left; display: flex; align-items: baseline }
 }
 
 /* who made it: under every chapter, kept below the first screen so a chapter loading its data doesn't push it */
```

## Reference
Reference ran: `npx playwright test` 173 of 173 and `npm --prefix site run test` 469 of 469, twice shuffled; ui-audit
`a11y_check` (axe 0 violations, 7 pages, 1280 and 375, light and dark, menu open) and `layout_check` at 320, 375 and 768.

## Rules
- Only these two files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Make one edit at a time (not several edits to the same file at once).
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
