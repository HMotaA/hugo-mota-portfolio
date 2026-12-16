# Brief B-078 (withdrawn 2026-12-15: `site/e2e/**` is the judge's; see LOG.md, F-021): the text floor counts text hidden from screen readers (exact-code brief; process fix, 2026-12-15)

## Goal
The end-to-end test "no visible text under 11 px" skipped any text inside `aria-hidden="true"`, so chapter 2's 10 px
type numerals (hidden from screen readers, read by sight) passed it; only the interaction sweep caught them (F9). The
check moves into a helper, `site/e2e/text-floor.ts`, that counts aria-hidden text and still skips text nobody can see.
The tests that use it are already written in `site/e2e/site.spec.ts`.

Create exactly the file below. The tests named "text floor" and "no visible text under 11 px" must pass.
**Do not edit any test.**

## Files to read (only these)
- None: create the one new file. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `site/src/`, `site/tests/` or `site/e2e/site.spec.ts`: everything you need is in this brief.

## Create exactly this file; change nothing else
```diff
diff --git a/site/e2e/text-floor.ts b/site/e2e/text-floor.ts
new file mode 100644
index 0000000..38c67ad
--- /dev/null
+++ b/site/e2e/text-floor.ts
@@ -0,0 +1,28 @@
+import type { Page } from "@playwright/test";
+
+// Every visible text on the page smaller than `min` px, as "<size> px: <first 30 characters>". SVG text is measured at
+// its size on screen. Text hidden from screen readers (aria-hidden) still counts, since people read it by sight (F9);
+// text nobody can see (no box, visibility hidden, or inside something fully transparent) does not.
+export async function smallText(page: Page, min = 11): Promise<string[]> {
+  return page.evaluate((floor) => {
+    const found: string[] = [];
+    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
+    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
+      const el = n.parentElement;
+      if (!el || !n.textContent?.trim()) continue;
+      const r = el.getBoundingClientRect();
+      const s = getComputedStyle(el);
+      if (!r.width || !r.height || s.visibility === "hidden") continue;
+      let transparent = false;
+      for (let a: Element | null = el; a; a = a.parentElement) if (getComputedStyle(a).opacity === "0") transparent = true;
+      if (transparent) continue;
+      let px = parseFloat(s.fontSize);
+      if (el instanceof SVGElement) {
+        const m = el.getScreenCTM();
+        if (m) px *= Math.hypot(m.a, m.b);
+      }
+      if (px < floor) found.push(`${px.toFixed(1)} px: ${n.textContent.trim().slice(0, 30)}`);
+    }
+    return found;
+  }, min);
+}
```

## Rules
- Only this one new file, word for word.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run build && npm --prefix site run e2e -- e2e/site.spec.ts -g "text floor|no visible text under 11 px" && npm --prefix site run lint`
