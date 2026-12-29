# Brief B-099: every chapter number in the bar names its chapter (exact-code brief; M7 part A2, the bar at every width)

## Goal
Since B-097 the chapter bar shows the other chapters as numbers only. After this brief each bar link's accessible name
is the whole chapter name ("Chapter 5: What would my offer do?"), and a number shows its chapter's name on hover and on
keyboard focus, as a label centred under the bar (so it is never cut at the screen's edge).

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
@@ -44,6 +44,7 @@ export function Shell() {
                 ref={isCurrent ? currentLink : undefined}
                 to={{ pathname: chapter.path, search: withType("", selected) }}
                 aria-current={isCurrent ? "page" : undefined}
+                aria-label={`Chapter ${chapter.n}: ${chapter.title}`}
               >
                 <b>{chapter.n}</b>
                 <span className="t">{chapter.title}</span>
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -286,6 +286,9 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
    keep theirs for screen readers), so the bar fits without a hidden scroll; on a phone the current name wraps */
 nav.chapters a:not([aria-current="page"]) .t { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap }
 nav.chapters a:not([aria-current="page"]) b { margin-right: 0 }
+/* a number shows its chapter's name on hover and on keyboard focus: a label under the bar, centred, so it is never cut */
+nav.chapters a:not([aria-current="page"]) { position: static }
+nav.chapters a:not([aria-current="page"]):is(:hover, :focus-visible) .t { top: 100%; left: 50%; transform: translateX(-50%); width: max-content; max-width: calc(100vw - 32px); height: auto; overflow: visible; clip-path: none; white-space: normal; margin-top: 4px; padding: 4px 10px; border: 1px solid var(--rule); border-radius: 8px; background: var(--panel); color: var(--star); z-index: 6 }
 @media (max-width: 640px) {
   nav.chapters .brand { display: none }
   nav.chapters .wrap { height: auto; min-height: 48px; padding-block: 4px; gap: 0 }
```

## Rules
- Only these two files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Make one edit at a time (not several edits to the same file at once).
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
