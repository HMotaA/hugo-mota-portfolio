# Brief B-098: chapters 4, 5 and 7 state their answer in the heading (exact-code brief; M7 part A2, option A of the headings)

## Goal
Each chapter's name is now its question (the bar, the eyebrow, the page title). Its large heading (h1) states the
chapter's answer as a claim. Chapters 3 and 6 already read their h1 from `story.json`; this brief makes chapters 4, 5
and 7 do the same, from the new `headlines` block in `story.json` (the judge has written it). No words are written in
the components.

Apply exactly the diff below. The unit tests (`site/tests/`) must all pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/chapters/Why.tsx`, `site/src/chapters/Try.tsx` and `site/src/chapters/Built.tsx`, only to apply the
  edits. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `design/`, `reports/`, `site/tests/`, `site/e2e/` or `site/src/content/`:
  everything you need is in this brief.
- Edit files only with the edit tool. If the edit tool is refused, stop and report it; never write a file from the
  shell.

## Apply exactly this diff; change nothing else
```diff
--- a/site/src/chapters/Built.tsx
+++ b/site/src/chapters/Built.tsx
@@ -5,6 +5,7 @@
 import { chapterNumber } from "../app/chapters";
 import { useSelectedType, withType } from "../app/selectedType";
 import card from "../content/model-card.json";
+import story from "../content/story.json";
 import E6Section from "./E6";
 
 const MARK: Record<string, string> = Object.fromEntries(card.layers.map((layer) => [layer.source, `${layer.mark} ${layer.name}`]));
@@ -17,7 +18,7 @@
         <p className="eyebrow">
           7 · <span className="q">{chapterNumber(7).title}</span>
         </p>
-        <h1 id="chapter-7">How it's built</h1>
+        <h1 id="chapter-7">{story.headlines["7"]}</h1>
         <p className="lede">{card.lede}</p>
         <ul className="layers">
           {card.layers.map((layer) => (
--- a/site/src/chapters/Try.tsx
+++ b/site/src/chapters/Try.tsx
@@ -42,7 +42,7 @@
           5 · <span className="q">{chapterNumber(5).title}</span>
         </p>
         <h1 id="chapter-5">
-          How to reach this type: 200 possible futures <span className="chip syn">◇ Synthetic</span>
+          {story.headlines["5"]} <span className="chip syn">◇ Synthetic</span>
         </h1>
         <p className="lede">
           One offer ({describeOffer(offer)}), four channels, and 200 possible futures drawn from the simulated message
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -2,6 +2,7 @@
  * channel, how many open the message and how many say yes (the rivers), averaged over the engine's 200 futures.
  * Loaded lazily with the engine data. */
 import { useMemo } from "react";
+import story from "../content/story.json";
 import { chapterNumber } from "../app/chapters";
 import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
@@ -38,7 +39,7 @@
           4 · <span className="q">{chapterNumber(4).title}</span>
         </p>
         <h1 id="chapter-4">
-          Who opens the message, and who says yes <span className="chip syn">◇ Synthetic</span>
+          {story.headlines["4"]} <span className="chip syn">◇ Synthetic</span>
         </h1>
         <p className="lede">
           <b>{name}</b>
```

## Rules
- Only these three files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Make one edit at a time (not several edits to the same file at once).
- `Try.tsx` already imports `story`; add the import only to `Why.tsx` and `Built.tsx`, where the diff puts it.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
