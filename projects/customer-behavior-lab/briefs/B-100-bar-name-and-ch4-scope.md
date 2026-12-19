# Brief B-100: one hidden name per bar link, and chapter 4's lede says the headline covers all types (exact-code brief; M7 part A2)

## Goal
B-099 gave each bar link an `aria-label` that doesn't contain the words the link shows, so axe fails every page
(label-content-name-mismatch, WCAG 2.5.3). After this brief each link's name comes from one visually hidden line,
"Chapter n: name", and the number and name it shows are hidden from screen readers. Chapter 4's lede also opens with
a sentence (from `story.json`) saying the headline covers all 10 types and the bars show one.

Apply exactly the diff below. The unit tests (`site/tests/`) must all pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/app/Shell.tsx`, `site/src/styles.css` and `site/src/chapters/Why.tsx`, only to apply the edits.
  **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `design/`, `reports/`, `site/tests/`, `site/e2e/` or `site/src/content/`:
  everything you need is in this brief (`site/src/content/story.json` already has the new sentence).
- Edit files only with the edit tool. If the edit tool is refused, stop and report it; never write a file from the
  shell.

## Apply exactly this diff; change nothing else
```diff
--- a/site/src/app/Shell.tsx
+++ b/site/src/app/Shell.tsx
@@ -44,10 +44,10 @@
                 ref={isCurrent ? currentLink : undefined}
                 to={{ pathname: chapter.path, search: withType("", selected) }}
                 aria-current={isCurrent ? "page" : undefined}
-                aria-label={`Chapter ${chapter.n}: ${chapter.title}`}
               >
-                <b>{chapter.n}</b>
-                <span className="t">{chapter.title}</span>
+                <span className="vh">{`Chapter ${chapter.n}: ${chapter.title}`}</span>
+                <b aria-hidden="true">{chapter.n}</b>
+                <span className="t" aria-hidden="true">{chapter.title}</span>
               </Link>
             );
           })}
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -286,6 +286,9 @@
    keep theirs for screen readers), so the bar fits without a hidden scroll; on a phone the current name wraps */
 nav.chapters a:not([aria-current="page"]) .t { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap }
 nav.chapters a:not([aria-current="page"]) b { margin-right: 0 }
+/* each link's name is one hidden line, "Chapter n: name"; the number and name it shows are hidden from screen readers,
+   so the name is never split and no aria-label can disagree with what the link shows (WCAG 2.5.3) */
+nav.chapters .vh { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap }
 /* a number shows its chapter's name on hover and on keyboard focus: a label under the bar, centred, so it is never cut */
 nav.chapters a:not([aria-current="page"]) { position: static }
 nav.chapters a:not([aria-current="page"]):is(:hover, :focus-visible) .t { top: 100%; left: 50%; transform: translateX(-50%); width: max-content; max-width: calc(100vw - 32px); height: auto; overflow: visible; clip-path: none; white-space: normal; margin-top: 4px; padding: 4px 10px; border: 1px solid var(--rule); border-radius: 8px; background: var(--panel); color: var(--star); z-index: 6 }
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -42,7 +42,7 @@
           {story.headlines["4"]} <span className="chip syn">◇ Synthetic</span>
         </h1>
         <p className="lede">
-          <b>{name}</b>
+          {story.headlineScope["4"]} <b>{name}</b>
           {selected === null && known ? " (the type that says yes most often; pick another below)" : ""}: out of 100 contacted on
           each channel with {describeOffer(offer)}, how many open the message and how many say
           yes: the bars below. The message history is simulated, so these numbers show the method, not real behaviour.
```

## Reference
Reference ran: `npx playwright test` 165 of 165 (bar part; the chapter 4 line is covered by the gate's full e2e) and `npm --prefix site run test` 463 of 463, twice shuffled.

## Rules
- Only these three files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Make one edit at a time (not several edits to the same file at once).
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
