# Brief B-096: the seven chapter names, one string each (exact-code brief; M7 part A2, the owner's names of 2026-12-19)

## Goal
Each chapter had a title (the bar and the page title) and a separate question (the eyebrow). The owner approved one
name per chapter, a question, used everywhere. After this brief, `CHAPTERS` in `chapters.ts` holds the seven names
and no `question` field; every chapter's eyebrow reads its name from `chapterNumber(n).title`; chapter 7's link to
chapter 6 does the same; the static page titles in `postbuild.mjs` carry the same seven names. Each chapter's large
heading (h1) is unchanged.

Apply exactly the diff below. The unit tests (`site/tests/`) must all pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- The ten files named in the diff, only to apply the edits. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `design/`, `reports/`, `site/tests/` or `site/e2e/`: everything you need is in
  this brief.

## Apply exactly this diff; change nothing else
```diff
--- a/site/scripts/postbuild.mjs
+++ b/site/scripts/postbuild.mjs
@@ -4,8 +4,9 @@
 
 const SITE = "Customer Behavior Lab";
 const CHAPTERS = [
-  ["/", "Meet them"], ["/types", "Ten kinds of people"], ["/persona", "What the numbers can't see"],
-  ["/why", "Why they say yes or no"], ["/try", "Try it"], ["/trust", "Can we trust it?"], ["/built", "How it's built"],
+  ["/", "Who are the customers?"], ["/types", "Who says yes?"], ["/persona", "Why do they say no? AI personas answer"],
+  ["/why", "Which channel reaches them?"], ["/try", "What would my offer do?"], ["/trust", "Did the algorithm hold up a year later?"],
+  ["/built", "What's real, what's synthetic?"],
 ];
 const html = readFileSync("dist/index.html", "utf8");
 const titled = (title) => html.replace(/<title>[^<]*<\/title>/, `<title>${title.replace(/'/g, "&#39;")} · ${SITE}</title>`);
--- a/site/src/app/ChapterPlaceholder.tsx
+++ b/site/src/app/ChapterPlaceholder.tsx
@@ -13,7 +13,7 @@
     <section className="ch" aria-labelledby={`chapter-${chapter.n}`}>
       <div className="wrap">
         <p className="eyebrow">
-          {chapter.n} · <span className="q">{chapter.question}</span>
+          {chapter.n} · <span className="q">{chapter.title}</span>
         </p>
         <h1 id={`chapter-${chapter.n}`}>{chapter.title}</h1>
         {teaser.map((text) => (
--- a/site/src/app/chapters.ts
+++ b/site/src/app/chapters.ts
@@ -1,23 +1,24 @@
-/** The seven chapters of the story (PR-001 v4.7), in reading order. Each has its own path so a cold link works. */
+/** The seven chapters of the story (PR-001 v4.7), in reading order. Each has its own path so a cold link works. Each
+ * chapter's name is one question (approved by the owner, 2026-12-19): the same string in the chapter bar, the eyebrow,
+ * the hand-off links and the page title. */
 export interface Chapter {
   /** 1-7, the reading order. */
   n: number;
   path: string;
+  /** The chapter's name: the question it answers. */
   title: string;
-  /** The question the chapter answers (shown on its placeholder until it is built). */
-  question: string;
   /** When the chapter's content arrives; null once it is built. */
   arrives: string | null;
 }
 
 export const CHAPTERS: readonly Chapter[] = [
-  { n: 1, path: "/", title: "Meet them", question: "Who are the bank's customers?", arrives: null },
-  { n: 2, path: "/types", title: "Ten kinds of people", question: "Who says yes?", arrives: null },
-  { n: 3, path: "/persona", title: "What the numbers can't see", question: "Why would someone still say no?", arrives: null },
-  { n: 4, path: "/why", title: "Why they say yes or no", question: "Where does the offer lose people?", arrives: null },
-  { n: 5, path: "/try", title: "Try it", question: "What would my offer do?", arrives: null },
-  { n: 6, path: "/trust", title: "Can we trust it?", question: "Does it hold up?", arrives: null },
-  { n: 7, path: "/built", title: "How it's built", question: "What's real, what's synthetic?", arrives: null },
+  { n: 1, path: "/", title: "Who are the customers?", arrives: null },
+  { n: 2, path: "/types", title: "Who says yes?", arrives: null },
+  { n: 3, path: "/persona", title: "Why do they say no? AI personas answer", arrives: null },
+  { n: 4, path: "/why", title: "Which channel reaches them?", arrives: null },
+  { n: 5, path: "/try", title: "What would my offer do?", arrives: null },
+  { n: 6, path: "/trust", title: "Did the algorithm hold up a year later?", arrives: null },
+  { n: 7, path: "/built", title: "What's real, what's synthetic?", arrives: null },
 ];
 
 /** The chapter at a pathname; a trailing slash is ignored ("/types/" is "/types"). Undefined for any other path. */
--- a/site/src/chapters/Built.tsx
+++ b/site/src/chapters/Built.tsx
@@ -1,7 +1,8 @@
-/** Chapter 7, How it's built: the judge's data and model card (src/content/model-card.json). Three layers kept apart,
+/** Chapter 7, What's real, what's synthetic?: the judge's data and model card (src/content/model-card.json). Three layers kept apart,
  * every number with the file it comes from, how the work was done, and its limits. The 2010 result is left to
  * chapter 6, which frames it. Loaded lazily. */
 import { Link } from "react-router";
+import { chapterNumber } from "../app/chapters";
 import { useSelectedType, withType } from "../app/selectedType";
 import card from "../content/model-card.json";
 import E6Section from "./E6";
@@ -14,7 +15,7 @@
     <section className="ch" aria-labelledby="chapter-7">
       <div className="wrap">
         <p className="eyebrow">
-          7 · <span className="q">What's real, what's synthetic?</span>
+          7 · <span className="q">{chapterNumber(7).title}</span>
         </p>
         <h1 id="chapter-7">How it's built</h1>
         <p className="lede">{card.lede}</p>
@@ -71,7 +72,7 @@
           ))}
         </ul>
         <p className="next">
-          {card.next} <Link to={`/trust${withType("", selected)}`}>Chapter 6: Can we trust it?</Link>
+          {card.next} <Link to={`/trust${withType("", selected)}`}>Chapter 6: {chapterNumber(6).title}</Link>
         </p>
       </div>
     </section>
--- a/site/src/chapters/MeetThem.tsx
+++ b/site/src/chapters/MeetThem.tsx
@@ -1,6 +1,7 @@
-/** Chapter 1, Meet them: the galaxy of 31,294 real customers, with the type list as its keyboard and no-3D twin. */
+/** Chapter 1, Who are the customers?: the galaxy of 31,294 real customers, with the type list as its keyboard and no-3D twin. */
 import { useMemo, useState } from "react";
 import { Link } from "react-router";
+import { chapterNumber } from "../app/chapters";
 import { NextChapter } from "../app/NextChapter";
 import { useSelectedType, withType } from "../app/selectedType";
 import story from "../content/story.json";
@@ -32,7 +33,7 @@
         <div className="copy">
           <div className="inner">
             <p className="eyebrow">
-              1 · <span className="q">Who are the bank's customers?</span>
+              1 · <span className="q">{chapterNumber(1).title}</span>
             </p>
             <h1 id="chapter-1">31,294 customers. Ten kinds of people.</h1>
             <p className="lede">
--- a/site/src/chapters/Persona.tsx
+++ b/site/src/chapters/Persona.tsx
@@ -1,6 +1,7 @@
-/** Chapter 3, What the numbers can't see: for the chosen type, four real customers, the algorithm's estimate for each,
+/** Chapter 3, Why do they say no? AI personas answer: for the chosen type, four real customers, the algorithm's estimate for each,
  * and what their AI personas said to the bank's call in three moments, with the card each persona was given. The
  * answers were recorded before 2010 was opened; a failing one is shown as left out, never replaced. Loaded lazily. */
+import { chapterNumber } from "../app/chapters";
 import { NextChapter } from "../app/NextChapter";
 import story from "../content/story.json";
 import { useSelectedType } from "../app/selectedType";
@@ -105,7 +106,7 @@
     <section className="ch" aria-labelledby="chapter-3">
       <div className="wrap">
         <p className="eyebrow">
-          3 · <span className="q">Why would someone still say no?</span>
+          3 · <span className="q">{chapterNumber(3).title}</span>
         </p>
         <h1 id="chapter-3">
           {WORDS.h1}{" "}
--- a/site/src/chapters/TenKinds.tsx
+++ b/site/src/chapters/TenKinds.tsx
@@ -1,5 +1,6 @@
-/** Chapter 2, Ten kinds of people: each type as 100 real customers, a filled figure for each who said yes. Picking a
+/** Chapter 2, Who says yes?: each type as 100 real customers, a filled figure for each who said yes. Picking a
  * card chooses the type for every chapter (?type=). A table gives the same numbers for screen readers and keyboards. */
+import { chapterNumber } from "../app/chapters";
 import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useSiteData } from "../data/useSiteData";
@@ -15,7 +16,7 @@
     <section className="ch" aria-labelledby="chapter-2">
       <div className="wrap">
         <p className="eyebrow">
-          2 · <span className="q">Who says yes?</span>
+          2 · <span className="q">{chapterNumber(2).title}</span>
         </p>
         <h1 id="chapter-2">
           {data ? `Some types say yes ${timesAsOften(data.types.types)} times as often as others.` : "Who says yes?"}
--- a/site/src/chapters/Trust.tsx
+++ b/site/src/chapters/Trust.tsx
@@ -1,5 +1,6 @@
-/** Chapter 6, Can we trust it?: the algorithm on 2010 by the locked rules, type by type; what the AI layer adds, as a
+/** Chapter 6, Did the algorithm hold up a year later?: the algorithm on 2010 by the locked rules, type by type; what the AI layer adds, as a
  * separate layer (the owner's framing); the 2008-09 checks, with E1; what it means. Loaded lazily. */
+import { chapterNumber } from "../app/chapters";
 import { NextChapter } from "../app/NextChapter";
 import story from "../content/story.json";
 import { useEvidenceData } from "../data/evidenceData";
@@ -70,7 +71,7 @@
     <section className="ch" aria-labelledby="chapter-6">
       <div className="wrap">
         <p className="eyebrow">
-          6 · <span className="q">Does it hold up?</span>
+          6 · <span className="q">{chapterNumber(6).title}</span>
         </p>
         <h1 id="chapter-6">
           {WORDS.h1}{" "}
--- a/site/src/chapters/Try.tsx
+++ b/site/src/chapters/Try.tsx
@@ -1,9 +1,10 @@
-/** Chapter 5, Try it: decision A for the chosen type and the story's example offer. 200 possible futures per channel
+/** Chapter 5, What would my offer do?: decision A for the chosen type and the story's example offer. 200 possible futures per channel
  * (one dot each), the medians, the leading channel and how sure it is. Run again draws 200 new futures and keeps them
  * in the link (?seed=). Loaded lazily with the engine data. */
 import { useMemo } from "react";
 import story from "../content/story.json";
 import { useSeed } from "../app/seed";
+import { chapterNumber } from "../app/chapters";
 import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useEngineData } from "../data/engineData";
@@ -38,7 +39,7 @@
     <section className="ch" aria-labelledby="chapter-5">
       <div className="wrap">
         <p className="eyebrow">
-          5 · <span className="q">What would my offer do?</span>
+          5 · <span className="q">{chapterNumber(5).title}</span>
         </p>
         <h1 id="chapter-5">
           How to reach this type: 200 possible futures <span className="chip syn">◇ Synthetic</span>
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -1,7 +1,8 @@
-/** Chapter 4, Why they say yes or no: for the chosen type and the story's example offer, out of 100 contacted on each
+/** Chapter 4, Which channel reaches them?: for the chosen type and the story's example offer, out of 100 contacted on each
  * channel, how many open the message and how many say yes (the rivers), averaged over the engine's 200 futures.
  * Loaded lazily with the engine data. */
 import { useMemo } from "react";
+import { chapterNumber } from "../app/chapters";
 import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useEngineData } from "../data/engineData";
@@ -34,7 +35,7 @@
     <section className="ch" aria-labelledby="chapter-4">
       <div className="wrap">
         <p className="eyebrow">
-          4 · <span className="q">Where does the offer lose people?</span>
+          4 · <span className="q">{chapterNumber(4).title}</span>
         </p>
         <h1 id="chapter-4">
           Who opens the message, and who says yes <span className="chip syn">◇ Synthetic</span>
```

## Rules
- Only these ten files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Make one edit at a time (not several edits to the same file at once).
- Seven chapter files get the same two kinds of change: one new import line (`import { chapterNumber } from
  "../app/chapters";`, placed exactly where the diff puts it) and the eyebrow line. Their first comment line changes too.
- Keep the apostrophes as plain `'` exactly as in the diff.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
