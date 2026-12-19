# Brief B-089: chapter 1's lede stays readable over the turning galaxy (exact-code brief; M7 part A2, F2)

## Goal
On chapter 1 the lede's longer lines ran over the galaxy's brightest clusters, so words such as "The bright ones" were
hard to read while it turned (plan `docs/plans/M7-release-candidate.md` section 5, F2, amendment 4). Measured word by
word over one full turn, a lede of at most 30 characters a line ends before the clusters. This brief caps the lede at
30ch and keeps "2008–09" on one line.

Apply exactly the diff below. The end-to-end tests in `site/e2e/galaxy-legibility.spec.ts` must pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/styles.css` and `site/src/chapters/MeetThem.tsx`, only to apply the edits. **Do not open any other file.**
  Don't `cd`.
- Do not read `docs/`, `briefs/`, `reports/` or `site/e2e/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/MeetThem.tsx b/site/src/chapters/MeetThem.tsx
index 486c158..7752904 100644
--- a/site/src/chapters/MeetThem.tsx
+++ b/site/src/chapters/MeetThem.tsx
@@ -36,7 +36,7 @@ export function MeetThem() {
             </p>
             <h1 id="chapter-1">31,294 customers. Ten kinds of people.</h1>
             <p className="lede">
-              Each point in this galaxy is one customer of a Portuguese bank, 2008–09. The higher a type floats, the more
+              Each point in this galaxy is one customer of a Portuguese bank, <span className="nowrap">2008–09</span>. The higher a type floats, the more
               likely its people were to say yes to a savings offer. The bright ones did. <span className="chip">● Real</span>
             </p>
           </div>
diff --git a/site/src/styles.css b/site/src/styles.css
index afad13c..bc56870 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -63,12 +63,13 @@ h2 { font-size: clamp(1.7rem, 4vw, 2.8rem); line-height: 1.02; max-width: 20ch }
 .copy { position: absolute; top: 0; left: 0; right: 0; z-index: 2; pointer-events: none; padding-block: 40px 0; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)) }
 .copy .inner { max-width: 1080px; margin: 0 auto }
 .copy .inner > * { width: fit-content }
-.copy .lede { max-width: 44ch; margin: 0; text-shadow: 0 0 6px var(--night), 0 0 14px var(--night), 0 0 24px var(--night) }
+.copy .lede { max-width: 30ch; margin: 0; text-shadow: 0 0 6px var(--night), 0 0 14px var(--night), 0 0 24px var(--night) }
 .copy h1 { text-shadow: 0 0 18px var(--night) }
 .q { color: var(--accent) }
 .dock { padding-block: 20px 56px; display: grid; gap: 14px }
 .readout { font-family: var(--font-display); font-size: clamp(1.05rem, 2vw, 1.3rem); max-width: 44ch; line-height: 1.3; margin: 0; text-wrap: balance }
 .note { color: var(--dust); margin: 0 }
+.nowrap { white-space: nowrap }
 @media (max-width: 640px) {
   .stage::after { display: none }
   .stage { height: auto; min-height: 0; display: flex; flex-direction: column }
```

## Rules
- Only these two files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Keep the en dash in "2008–09" exactly as it is (copy it from the existing line; don't type a hyphen).
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run build && npm --prefix site run e2e -- e2e/galaxy-legibility.spec.ts --reporter=line && npm --prefix site run typecheck && npm --prefix site run lint`
