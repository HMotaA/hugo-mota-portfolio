# Brief B-053: chapter 1 says "31,294 customers", and "customer types" everywhere (exact-code brief; owner's decision)

## Goal
The owner decided chapter 1's heading reads "31,294 customers", without "real". Four visible or accessible labels
still say "persona type", which the story's glossary reserves for the AI layer; they become "customer type". Apply
exactly the diff below. The tests in `site/tests/chapter1.test.tsx`, `site/tests/chapter2.test.tsx`,
`site/tests/typelist.test.tsx` and `site/tests/app.test.tsx` must pass, and all other tests keep passing.
**Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/MeetThem.tsx`, `site/src/chapters/GalaxyCanvas.tsx`, `site/src/chapters/TenKinds.tsx`,
  `site/src/chapters/TypeList.tsx`, only to apply the edits. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/GalaxyCanvas.tsx b/site/src/chapters/GalaxyCanvas.tsx
index 23ef774..713a515 100644
--- a/site/src/chapters/GalaxyCanvas.tsx
+++ b/site/src/chapters/GalaxyCanvas.tsx
@@ -87,7 +87,7 @@ export function GalaxyCanvas({ galaxy, names, selected, onSelect, reducedMotion
       <canvas
         ref={canvas}
         role="img"
-        aria-label="31,294 real bank customers as points, gathered into ten persona types. Height shows how likely each type is to say yes."
+        aria-label="31,294 bank customers as points, gathered into ten customer types. Height shows how likely each type is to say yes."
       />
       <div className="labels">
         {names.map((name, i) => (
diff --git a/site/src/chapters/MeetThem.tsx b/site/src/chapters/MeetThem.tsx
index 2271cf8..ce2fa6d 100644
--- a/site/src/chapters/MeetThem.tsx
+++ b/site/src/chapters/MeetThem.tsx
@@ -10,7 +10,7 @@ import { inHundred, TypeList } from "./TypeList";
 /** The sentence under the galaxy: all types, or the chosen one's size and yes-rate. */
 export function readout(types: { type_id: number; name: string; size: number; yes_rate: number }[], selected: number | null): string {
   const t = types.find((x) => x.type_id === selected);
-  if (!t) return "Ten persona types from real data. Pick one to light it up.";
+  if (!t) return "Ten customer types from real data. Pick one to light it up.";
   return `${t.name}: ${t.size.toLocaleString("en")} customers; ${inHundred(t.yes_rate)} in 100 said yes.`;
 }
 
@@ -32,7 +32,7 @@ export function MeetThem() {
             <p className="eyebrow">
               1 · <span className="q">Who are the bank's customers?</span>
             </p>
-            <h1 id="chapter-1">31,294 real customers. Ten kinds of people.</h1>
+            <h1 id="chapter-1">31,294 customers. Ten kinds of people.</h1>
             <p className="lede">
               Each point in this galaxy is one customer of a Portuguese bank, 2008–09. The higher a type floats, the more
               likely its people were to say yes to a savings offer. The bright ones did. <span className="chip">● Real</span>
diff --git a/site/src/chapters/TenKinds.tsx b/site/src/chapters/TenKinds.tsx
index a801f39..6fe495f 100644
--- a/site/src/chapters/TenKinds.tsx
+++ b/site/src/chapters/TenKinds.tsx
@@ -58,7 +58,7 @@ export function TenKinds() {
           <details className="astable">
             <summary>Show as a table</summary>
             <table>
-              <caption>The ten persona types, real customers of 2008–09</caption>
+              <caption>The ten customer types, real customers of 2008–09</caption>
               <thead>
                 <tr>
                   <th scope="col">Type</th>
diff --git a/site/src/chapters/TypeList.tsx b/site/src/chapters/TypeList.tsx
index 39fb763..61f4ca8 100644
--- a/site/src/chapters/TypeList.tsx
+++ b/site/src/chapters/TypeList.tsx
@@ -15,7 +15,7 @@ interface Props {
 
 export function TypeList({ types, selected, onSelect }: Props) {
   return (
-    <ul className="typelist" aria-label="The ten persona types">
+    <ul className="typelist" aria-label="The ten customer types">
       {types.map((t) => (
         <li key={t.type_id}>
           <button
```

## Rules
- Only these four files; five changed lines.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
