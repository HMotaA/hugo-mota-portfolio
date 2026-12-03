# Brief B-060a: chapter 4's note keeps its "What" (exact-code brief; fixes B-060)

## Goal
B-060 left chapter 4's note reading "...each other. AI personas said to this offer, and why some refused, is in
chapter 3." The word "What" was dropped. Apply exactly the diff below. The tests in
`site/tests/chapters45.test.tsx` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/Why.tsx`, only to apply the edit. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Why.tsx b/site/src/chapters/Why.tsx
index ef87c03..3008a74 100644
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -47,7 +47,7 @@ export default function Why() {
             Averages over 200 possible futures (chapter 5 shows them one by one). Yes on a call-back counts people who
             never opened the message but said yes when the bank called. These rates come from a simulated history of a
             different offer, and how each channel does follows the simulator's stated rules (chapter 7), not real
-            campaigns, so they don't match the real yes-rates in chapter 2: compare the channels with each other.
+            campaigns, so they don't match the real yes-rates in chapter 2: compare the channels with each other. What
             AI personas said to this offer, and why some refused, is in chapter 3.
           </p>
         ) : null}
```

## Rules
- Only this file; one edit.
- **After your edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
