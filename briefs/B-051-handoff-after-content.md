# Brief B-051: the hand-off waits for the chapter's content (exact-code brief; from the CI Lighthouse gate)

## Goal
CI's Lighthouse gate failed on `/types` and `/try`: the hand-off block rendered before the page's data and was then
pushed down when the content arrived (layout shift 0.27–0.39). Show it only once the content is there. The tests in
`site/tests/chapters45.test.tsx` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- The four pages, only to apply the edits: `site/src/chapters/MeetThem.tsx`, `TenKinds.tsx`, `Why.tsx`, `Try.tsx`.
  **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/MeetThem.tsx b/site/src/chapters/MeetThem.tsx
index 027e0ba..2271cf8 100644
--- a/site/src/chapters/MeetThem.tsx
+++ b/site/src/chapters/MeetThem.tsx
@@ -46,7 +46,7 @@ export function MeetThem() {
         </p>
         {!webgl ? <p className="note">This browser can't show the 3D view; the list below has the same ten types.</p> : null}
         {data ? <TypeList types={data.types.types} selected={selected} onSelect={select} /> : null}
-        <NextChapter from={1} />
+        {data ? <NextChapter from={1} /> : null}
       </div>
     </section>
   );
diff --git a/site/src/chapters/TenKinds.tsx b/site/src/chapters/TenKinds.tsx
index c701079..a801f39 100644
--- a/site/src/chapters/TenKinds.tsx
+++ b/site/src/chapters/TenKinds.tsx
@@ -81,7 +81,7 @@ export function TenKinds() {
           </details>
         ) : null}
         {data ? <p className="note">{data.types.sampling.rule}</p> : null}
-        <NextChapter from={2} />
+        {data ? <NextChapter from={2} /> : null}
       </div>
     </section>
   );
diff --git a/site/src/chapters/Try.tsx b/site/src/chapters/Try.tsx
index c2d1a43..9ec6913 100644
--- a/site/src/chapters/Try.tsx
+++ b/site/src/chapters/Try.tsx
@@ -101,7 +101,7 @@ export default function Try() {
           </>
         ) : null}
         <BenchNote doc={doc} />
-        <NextChapter from={5} />
+        {fan ? <NextChapter from={5} /> : null}
       </div>
     </section>
   );
diff --git a/site/src/chapters/Why.tsx b/site/src/chapters/Why.tsx
index 2e0f35c..cd38d4b 100644
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -49,7 +49,7 @@ export default function Why() {
             personas say about this offer, and why some refuse, comes with chapter 3.
           </p>
         ) : null}
-        <NextChapter from={4} />
+        {rows ? <NextChapter from={4} /> : null}
       </div>
     </section>
   );
```

## Rules
- Only these four files; one small edit each.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
