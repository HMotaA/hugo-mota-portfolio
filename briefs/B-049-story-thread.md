# Brief B-049: the story's thread (exact-code brief: the wording is the judge's; from the story audit)

## Goal
The story audit found the story's "but" missing and no chapter handing off to the next. Add a hand-off at the end of
every chapter, let the two placeholders tell the story they will tell, and apply the judge's copy fixes. All words come
from `site/src/content/story.json` and `site/src/content/model-card.json` (written by the judge; never edit them) or
from this brief. The tests in `site/tests/story.test.tsx`, `site/tests/app.test.tsx`, `site/tests/chapter2.test.tsx`,
`site/tests/chapter7.test.tsx` and `site/tests/chapters45.test.tsx` must pass, and all other tests keep passing.
**Do not edit any test.**

## Files to read (only these)
- `site/tests/story.test.tsx`. **Do not open any other file** before writing: everything you need is below. Don't `cd`.

## 1. New file `site/src/app/NextChapter.tsx`, exactly
```tsx
/** The hand-off at the end of a chapter: one line that carries the story on (from the judge's story.json), and a link
 * to the next chapter that keeps the chosen type. */
import { Link } from "react-router";
import story from "../content/story.json";
import { chapterNumber } from "./chapters";
import { useSelectedType, withType } from "./selectedType";

const LINES: Record<string, string> = story.next;

export function NextChapter({ from }: { from: number }) {
  const [selected] = useSelectedType();
  const line = LINES[String(from)];
  if (line === undefined) return null;
  const next = chapterNumber(from + 1);
  return (
    <nav className="nextch" aria-label="Next chapter">
      <p>{line}</p>
      <Link to={`${next.path}${withType("", selected)}`}>
        Chapter {next.n}: {next.title} →
      </Link>
    </nav>
  );
}
```

## 2. Replace the whole of `site/src/app/ChapterPlaceholder.tsx` with exactly this
(Replacing this short file whole is intended.)
```tsx
/** What a chapter shows until its content is built (the story it will tell, from the judge's story.json, and the
 * hand-off to the next chapter), and the page for any unknown path. */
import { Link } from "react-router";
import story from "../content/story.json";
import type { Chapter } from "./chapters";
import { NextChapter } from "./NextChapter";

const TEASERS: Record<string, string[]> = story.placeholders;

export function ChapterPlaceholder({ chapter }: { chapter: Chapter }) {
  const teaser = TEASERS[String(chapter.n)] ?? [];
  return (
    <section className="ch" aria-labelledby={`chapter-${chapter.n}`}>
      <div className="wrap">
        <p className="eyebrow">Chapter {chapter.n} of 7</p>
        <h1 id={`chapter-${chapter.n}`}>{chapter.title}</h1>
        <p className="lede">{chapter.question}</p>
        {teaser.map((text) => (
          <p key={text} className="teaser">
            {text}
          </p>
        ))}
        <p className="chip">{story.coming}</p>
        <NextChapter from={chapter.n} />
      </div>
    </section>
  );
}

export function NotFound() {
  return (
    <section className="ch" aria-labelledby="not-found">
      <div className="wrap">
        <h1 id="not-found">Page not found</h1>
        <p className="lede">
          This page isn't part of the story. <Link to="/">Start at chapter 1</Link>.
        </p>
      </div>
    </section>
  );
}
```

## 3. Page edits: apply exactly these changes (a unified diff; lines with `-` go, lines with `+` come)
Open each page only to make these edits; change nothing else.
```diff
diff --git a/site/src/chapters/Built.tsx b/site/src/chapters/Built.tsx
index 38610b8..09fea03 100644
--- a/site/src/chapters/Built.tsx
+++ b/site/src/chapters/Built.tsx
@@ -67,7 +67,7 @@ export default function Built() {
           ))}
         </ul>
         <p className="next">
-          {card.next} <Link to="/trust">Chapter 6, coming in M6</Link>.
+          {card.next} <Link to="/trust">Chapter 6: Can we trust it? (coming next)</Link>.
         </p>
       </div>
     </section>
diff --git a/site/src/chapters/MeetThem.tsx b/site/src/chapters/MeetThem.tsx
index 8c99e7d..027e0ba 100644
--- a/site/src/chapters/MeetThem.tsx
+++ b/site/src/chapters/MeetThem.tsx
@@ -1,5 +1,6 @@
 /** Chapter 1, Meet them: the galaxy of 31,294 real customers, with the type list as its keyboard and no-3D twin. */
 import { useMemo, useState } from "react";
+import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useSiteData } from "../data/useSiteData";
 import { hasWebGL } from "../galaxy/webgl";
@@ -33,8 +34,8 @@ export function MeetThem() {
             </p>
             <h1 id="chapter-1">31,294 real customers. Ten kinds of people.</h1>
             <p className="lede">
-              Each point is one customer of a Portuguese bank, 2008–09. The higher a group floats, the more likely people
-              like them were to say yes to a savings offer. The bright ones did. <span className="chip">● Real</span>
+              Each point in this galaxy is one customer of a Portuguese bank, 2008–09. The higher a type floats, the more
+              likely its people were to say yes to a savings offer. The bright ones did. <span className="chip">● Real</span>
             </p>
           </div>
         </div>
@@ -45,6 +46,7 @@ export function MeetThem() {
         </p>
         {!webgl ? <p className="note">This browser can't show the 3D view; the list below has the same ten types.</p> : null}
         {data ? <TypeList types={data.types.types} selected={selected} onSelect={select} /> : null}
+        <NextChapter from={1} />
       </div>
     </section>
   );
diff --git a/site/src/chapters/TenKinds.tsx b/site/src/chapters/TenKinds.tsx
index 70a492f..c701079 100644
--- a/site/src/chapters/TenKinds.tsx
+++ b/site/src/chapters/TenKinds.tsx
@@ -1,5 +1,6 @@
 /** Chapter 2, Ten kinds of people: each type as 100 real customers, a filled figure for each who said yes. Picking a
  * card chooses the type for every chapter (?type=). A table gives the same numbers for screen readers and keyboards. */
+import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useSiteData } from "../data/useSiteData";
 import { figures, galleryOrder, timesAsOften } from "./gallery";
@@ -17,7 +18,7 @@ export function TenKinds() {
           2 · <span className="q">Who says yes?</span>
         </p>
         <h1 id="chapter-2">
-          {data ? `Some groups say yes ${timesAsOften(data.types.types)} times as often as others.` : "Who says yes?"}
+          {data ? `Some types say yes ${timesAsOften(data.types.types)} times as often as others.` : "Who says yes?"}
         </h1>
         <p className="lede">
           Each type as 100 of its real customers; a filled figure said yes. <span className="chip">● Real</span> Types
@@ -80,6 +81,7 @@ export function TenKinds() {
           </details>
         ) : null}
         {data ? <p className="note">{data.types.sampling.rule}</p> : null}
+        <NextChapter from={2} />
       </div>
     </section>
   );
diff --git a/site/src/chapters/Try.tsx b/site/src/chapters/Try.tsx
index f487c92..c2d1a43 100644
--- a/site/src/chapters/Try.tsx
+++ b/site/src/chapters/Try.tsx
@@ -3,6 +3,7 @@
  * in the link (?seed=). Loaded lazily with the engine data. */
 import { useMemo } from "react";
 import { useSeed } from "../app/seed";
+import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useEngineData } from "../data/engineData";
 import { useTypesData } from "../data/typesData";
@@ -39,8 +40,8 @@ export default function Try() {
           One offer (plain, 3 months, 2%, sent after payday), four channels, and 200 possible futures drawn from the
           simulated message history. Each dot is one future's acceptance rate. The label says how often the leading
           channel stays within 1 point of the best: <b>Robust</b> (80% of futures or more), <b>Leaning</b> (50–80%),
-          <b> Depends on assumptions</b> (under 50%). The numbers show the method, not real behaviour. Whom to call
-          (decision B) and building your own offer arrive in M5.
+          <b> Depends on assumptions</b> (under 50%). The numbers show the method, not real behaviour. Deciding
+          whom to call, and building your own offer, come next.
         </p>
         <div className="controls">
           {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
@@ -100,6 +101,7 @@ export default function Try() {
           </>
         ) : null}
         <BenchNote doc={doc} />
+        <NextChapter from={5} />
       </div>
     </section>
   );
diff --git a/site/src/chapters/Why.tsx b/site/src/chapters/Why.tsx
index f3ca7de..2e0f35c 100644
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -2,6 +2,7 @@
  * channel, how many open the message and how many say yes (the rivers), averaged over the engine's 200 futures.
  * Loaded lazily with the engine data. */
 import { useMemo } from "react";
+import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useEngineData } from "../data/engineData";
 import { useTypesData } from "../data/typesData";
@@ -34,7 +35,7 @@ export default function Why() {
           <b>{name}</b>
           {selected === null ? " (the type that says yes most often; pick another below)" : ""}: out of 100 contacted on
           each channel with a plain 3-month offer at 2%, sent after payday, how many open the message and how many say
-          yes. The message history is simulated, so these numbers show the method, not real behaviour.
+          yes: the rivers below. The message history is simulated, so these numbers show the method, not real behaviour.
         </p>
         {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
         {error ? <p className="note">The data could not load: {error}</p> : null}
@@ -43,10 +44,12 @@ export default function Why() {
         {rows ? (
           <p className="note">
             Averages over the engine's 200 possible futures. Yes on a call-back counts people who never opened the
-            message but said yes when the bank called. What the AI personas say about this offer, and why some refuse,
-            arrives in M5.
+            message but said yes when the bank called. These rates come from a simulated history of a different offer,
+            so they don't match the real yes-rates in chapter 2: compare the channels with each other. What the AI
+            personas say about this offer, and why some refuse, comes with chapter 3.
           </p>
         ) : null}
+        <NextChapter from={4} />
       </div>
     </section>
   );
```

## 4. `site/src/styles.css`: append exactly this block at the end
```css

/* the story's thread: placeholder teasers and the hand-off at the end of every chapter */
.teaser { max-width: 62ch; color: var(--star); margin: 0 0 14px }
.nextch { max-width: 62ch; margin: 40px 0 8px; padding-top: 18px; border-top: 1px solid var(--rule); display: grid; gap: 8px }
.nextch p { margin: 0; font-family: var(--font-display); font-size: 1.1rem; line-height: 1.35; text-wrap: balance }
.nextch a { color: var(--accent); font: 600 14px var(--font-body); justify-self: start }
```

## How to work
- Write the new file and the placeholder with the write tool; make the page edits with small edits; run commands from
  the current folder.
- If a check fails, compare your file with the brief and fix the difference with a small targeted edit.

## Rules
- Only these files: `NextChapter.tsx`, `ChapterPlaceholder.tsx`, `MeetThem.tsx`, `TenKinds.tsx`, `Why.tsx`, `Try.tsx`,
  `Built.tsx`, `styles.css`. No new dependencies. No `console`, no non-null assertions, no `as` casts.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
