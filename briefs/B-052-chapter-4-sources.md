# Brief B-052: chapter 4 says where its rates come from (exact-code brief; from the third story audit)

## Goal
A cold reader met "200 possible futures" on chapter 4 before chapter 5 explains it, and couldn't tell that the
channels' results follow the simulator's rules rather than real campaigns. Apply exactly the diff below. The tests in
`site/tests/chapters45.test.tsx` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/Why.tsx`, only to apply the edit. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Why.tsx b/site/src/chapters/Why.tsx
index cd38d4b..53fec86 100644
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -43,10 +43,11 @@ export default function Why() {
         {rows ? <RiversChart rows={rows} type={type} /> : null}
         {rows ? (
           <p className="note">
-            Averages over the engine's 200 possible futures. Yes on a call-back counts people who never opened the
-            message but said yes when the bank called. These rates come from a simulated history of a different offer,
-            so they don't match the real yes-rates in chapter 2: compare the channels with each other. What the AI
-            personas say about this offer, and why some refuse, comes with chapter 3.
+            Averages over 200 possible futures (chapter 5 shows them one by one). Yes on a call-back counts people who
+            never opened the message but said yes when the bank called. These rates come from a simulated history of a
+            different offer, and how each channel does follows the simulator's stated rules (chapter 7), not real
+            campaigns, so they don't match the real yes-rates in chapter 2: compare the channels with each other. What
+            the AI personas say about this offer, and why some refuse, comes with chapter 3.
           </p>
         ) : null}
         {rows ? <NextChapter from={4} /> : null}
```

## Rules
- Only this file; one edit.
- **After your edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
