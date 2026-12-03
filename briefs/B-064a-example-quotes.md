# Brief B-064a: chapter 6's examples keep their curly quotes (exact-code brief; fixes B-064)

## Goal
B-064 changed the curly quotes around each persona's words on chapter 6 (“ and ”) to straight ones ("). Put them back
exactly as below: copy the two characters from this brief, don't retype them. The tests in
`site/tests/chapter6.test.tsx` must pass. **Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/Trust.tsx`, only to apply the edit. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Trust.tsx b/site/src/chapters/Trust.tsx
index e3a7ee5..6d92808 100644
--- a/site/src/chapters/Trust.tsx
+++ b/site/src/chapters/Trust.tsx
@@ -146,7 +146,7 @@ export default function Trust() {
                     The algorithm: {pct(e.forest_p)} chance · really: {e.cell === "likely-no" ? "said no" : "said yes"} ·
                     the persona: {STOPPED[e.stopped_at]}
                   </p>
-                  <blockquote>"{e.thought}"</blockquote>
+                  <blockquote>“{e.thought}”</blockquote>
                 </li>
               ))}
             </ul>
```

## Rules
- Only this file; one line.
- **After your edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`,
  `npm --prefix site exec vitest run tests/chapter6.test.tsx tests/trust-view.test.ts`. Other test files wait for brief
  B-065 and may fail until then: don't open them or try to fix them.
