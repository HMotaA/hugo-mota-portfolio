# Brief B-092: chapter 7's sources table stacks on a phone (exact-code brief; M7 part A2, review finding 7)

## Goal
On a 375 px phone, chapter 7's table "The numbers, and where they come from" squeezed each cell to one word a line and
cut the file paths. Under 640 px each row now stacks: the label on top, then "Value:", "Layer:" and "Source:" lines,
with long paths allowed to break. Wider screens keep the table as it is.

Apply exactly the diff below. The unit tests in `site/tests/built-table.test.tsx` and `site/tests/chapter7.test.tsx`
must pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/chapters/Built.tsx` and `site/src/styles.css`, only to apply the edits. **Do not open any other file.**
  Don't `cd`.
- Do not read `docs/`, `briefs/`, `reports/`, `site/tests/` or `site/e2e/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Built.tsx b/site/src/chapters/Built.tsx
index 41eb25a..42afcbe 100644
--- a/site/src/chapters/Built.tsx
+++ b/site/src/chapters/Built.tsx
@@ -47,9 +47,9 @@ export default function Built() {
               {card.facts.map((fact) => (
                 <tr key={fact.label}>
                   <th scope="row">{fact.label}</th>
-                  <td className="val">{fact.display}</td>
-                  <td>{MARK[fact.layer]}</td>
-                  <td>
+                  <td className="val" data-label="Value">{fact.display}</td>
+                  <td data-label="Layer">{MARK[fact.layer]}</td>
+                  <td data-label="Source">
                     <code>{fact.file}</code>
                   </td>
                 </tr>
diff --git a/site/src/styles.css b/site/src/styles.css
index 8f1913d..6d75b34 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -156,6 +156,13 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
 .facts .val { font: 500 14px var(--font-data); white-space: nowrap }
 .facts td { white-space: nowrap; color: var(--dust) }
 .facts code { font: 12px var(--font-data) }
+@media (max-width: 640px) {
+  .facts thead { display: none }
+  .facts tr { display: grid; gap: 2px; padding: 10px 0; border-bottom: 1px solid var(--rule) }
+  .facts th, .facts td { border: 0; padding: 0; white-space: normal }
+  .facts td::before { content: attr(data-label) ": "; color: var(--dust) }
+  .facts code { overflow-wrap: anywhere }
+}
 .steps, .limits { max-width: 72ch; padding-left: 1.3em; display: grid; gap: 8px; margin: 0 }
 .next { font-family: var(--font-display); font-size: 1.1rem; max-width: 60ch; margin: 36px 0 0 }
 .next a { color: var(--accent) }
```

## Rules
- Only these two files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Make one edit at a time (not several edits to the same file at once).
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test -- tests/built-table.test.tsx tests/chapter7.test.tsx && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
