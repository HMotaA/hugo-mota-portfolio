# Brief B-097: the chapter bar shows the current chapter's name on a phone (exact-code brief; M7 part A2, review finding 8)

## Goal
On a phone the chapter bar showed only "1 2 3 4 5 6 7": no chapter name. With the owner's chapter names (questions of
up to 39 characters), the bar now works the same at every width: every chapter shows its number, only the current
chapter shows its name. Under 640 px the current name wraps onto two or three lines, each number is a 24 px tap
target, and the bar grows to fit. This brief changes one block of `styles.css`.

Apply exactly the diff below. The unit tests (`site/tests/`) must all pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/styles.css`, only to apply the edit. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `design/`, `reports/`, `site/tests/` or `site/e2e/`: everything you need is in
  this brief.
- Edit files only with the edit tool. If the edit tool is refused, stop and report it; never write a file from the
  shell.

## Apply exactly this diff; change nothing else
```diff
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -282,16 +282,15 @@
 .themes { margin: 8px 0 12px; padding-left: 20px; display: grid; gap: 6px }
 .calls { margin: 0 0 10px }
 
-/* the chapter bar on narrower screens: every chapter keeps its number, only the current one shows its title (the
-   others keep theirs for screen readers), so the bar fits without a hidden scroll */
-@media (max-width: 1279px) {
-  nav.chapters a:not([aria-current="page"]) .t { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap }
-  nav.chapters a:not([aria-current="page"]) b { margin-right: 0 }
-}
+/* the chapter bar at every width: every chapter keeps its number and only the current one shows its name (the others
+   keep theirs for screen readers), so the bar fits without a hidden scroll; on a phone the current name wraps */
+nav.chapters a:not([aria-current="page"]) .t { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap }
+nav.chapters a:not([aria-current="page"]) b { margin-right: 0 }
 @media (max-width: 640px) {
   nav.chapters .brand { display: none }
-  nav.chapters a[aria-current="page"] .t { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap }
-  nav.chapters a[aria-current="page"] b { margin-right: 0 }
+  nav.chapters .wrap { height: auto; min-height: 48px; padding-block: 4px; gap: 0 }
+  nav.chapters a { min-width: 24px; padding: 6px 4px; text-align: center }
+  nav.chapters a[aria-current="page"] { white-space: normal; min-width: 0; flex: 0 1 auto; line-height: 1.25; padding: 4px 6px; border-radius: 12px; text-align: left; display: flex; align-items: baseline }
 }
 
 /* who made it: under every chapter, kept below the first screen so a chapter loading its data doesn't push it */
```

## Rules
- Only this file; exactly the lines in the diff. The block is one contiguous change: replace the old comment and the
  two media blocks with the new comment, the two top-level rules and the new media block, as one edit.
- Every file ends with a newline.
- **After your edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
