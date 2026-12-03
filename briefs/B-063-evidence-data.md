# Brief B-063: chapter 6's data loader and helpers (exact-code brief; M6 plan v3)

## Goal
Chapter 6 reads `evidence.json` (B-062). This brief adds its lazy loader, `site/src/data/evidenceData.ts` (the same pattern as `personaData.ts`), and `site/src/chapters/trustView.ts`: the pure helpers that write the 2010 rule lines and E1's lines from the numbers (so a verdict can never drift from its data), the AI layer's table rows and value line, and the charts' scales and mark shapes.

Apply exactly the diff below. The tests in `site/tests/trust-view.test.ts` must pass. **Do not edit any test.**

## Files to read (only these)
None: both files are new, created whole from the diff. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/trustView.ts b/site/src/chapters/trustView.ts
new file mode 100644
index 0000000..a3a255f
--- /dev/null
+++ b/site/src/chapters/trustView.ts
@@ -0,0 +1,141 @@
+/** Chapter 6's words and pure helpers: the 2010 rule lines written from the data (so a verdict can never drift from
+ * its numbers), the AI layer's table and value line, and the charts' scales and marks. Words from story.json. */
+import story from "../content/story.json";
+import type { EvidenceDoc } from "../data/schema-types";
+
+export type System = EvidenceDoc["e8"]["systems"][number];
+export type SystemId = System["id"];
+export type Cell = EvidenceDoc["ai_layer"]["cells"][number];
+
+export const WORDS = story.trust;
+export const SYSTEM_ORDER: readonly SystemId[] = ["forest", "types", "forest_types"];
+/** Each system's mark: a shape (so identity never rests on colour) and a token colour. */
+export const MARK: Record<SystemId, { shape: "circle" | "square" | "triangle"; color: string }> = {
+  forest: { shape: "circle", color: "var(--star)" },
+  types: { shape: "square", color: "var(--dust)" },
+  forest_types: { shape: "triangle", color: "var(--accent)" },
+};
+
+/** A share as a whole percentage: 0.4528 -> "45%". */
+export function pct(x: number): string {
+  return `${Math.round(x * 100)}%`;
+}
+
+/** A gap in points with a true minus sign and one decimal: -0.0686 -> "−6.9 points". */
+export function points(x: number): string {
+  const v = (x * 100).toFixed(1);
+  return `${v.startsWith("-") ? `−${v.slice(1)}` : `+${v}`} points`;
+}
+
+export function systemName(id: SystemId): string {
+  return WORDS.systems[id];
+}
+
+function byId(doc: EvidenceDoc, id: SystemId): System {
+  const s = doc.e8.systems.find((x) => x.id === id);
+  if (!s) throw new Error(`evidence.json has no system ${id}`);
+  return s;
+}
+
+export interface RuleLine {
+  rule: string;
+  /** null for a result that is not a pass/miss rule (which system came closest). */
+  passes: boolean | null;
+  text: string;
+}
+
+/** The four rule lines for the algorithm, pass or miss first, each sentence built from the numbers. */
+export function ruleLines(doc: EvidenceDoc): RuleLine[] {
+  const f = byId(doc, "forest");
+  const t = byId(doc, "types");
+  const ft = byId(doc, "forest_types");
+  const close = (s: System) => s.level_label !== "Miss";
+  const [lo, hi] = f.gap_95;
+  return [
+    {
+      rule: "Level",
+      passes: close(f),
+      text:
+        `${close(f) ? "Close enough" : "Missed"}: the algorithm predicted ${pct(f.predicted)} against the real ` +
+        `${pct(doc.e8.observed)} (${points(f.gap)}; range ${points(lo ?? 0)} to ${points(hi ?? 0)}). ` +
+        `With the types: ${close(ft) ? "close enough" : "missed"} (${pct(ft.predicted)}). ` +
+        `The ten types alone: ${close(t) ? "close enough" : "missed"} (${pct(t.predicted)}).`,
+    },
+    {
+      rule: "Ranking",
+      passes: f.auc_passes,
+      text:
+        `${f.auc_passes ? "Reached" : "Missed"} the 0.70 bar: ${f.auc.toFixed(3)} (with the types, ` +
+        `${ft.auc.toFixed(3)}). 0.5 is a coin toss; 1 is perfect.`,
+    },
+    {
+      rule: "Type order",
+      passes: f.spearman_passes,
+      text:
+        `${f.spearman_passes ? "Reached" : "Missed"} the 0.8 bar for the order of the types (${f.spearman.toFixed(2)}), ` +
+        `${f.median_error_passes ? "though" : "and"} its typical error per type was ${(f.median_error * 100).toFixed(1)} ` +
+        `points (${f.median_error_passes ? "under" : "over"} the 10-point bar).`,
+    },
+    {
+      rule: "Closest overall",
+      passes: null,
+      text: `${systemName(doc.e8.closest)}, with ${doc.e8.closest_vs_forest} from the algorithm alone.`,
+    },
+  ];
+}
+
+/** The AI table's rows, in the plan's order, with plain words for the two calls. */
+export function cellRows(cells: readonly Cell[]): { called: string; happened: string; n: number; disagreed: string }[] {
+  return cells.map((c) => ({
+    called: c.forest_call === "likely" ? "Likely" : "Unlikely",
+    happened: c.outcome === "yes" ? "Said yes" : "Said no",
+    n: c.n,
+    disagreed: `${c.disagreed} ${c.forest_call === "likely" ? "doubted it" : "leaned yes"}`,
+  }));
+}
+
+/** "Cases worth a second look", from the two cells where the algorithm failed. */
+export function secondLookLine(cells: readonly Cell[]): string {
+  const wrongYes = cells.find((c) => c.forest_call === "likely" && c.outcome === "no");
+  const wrongNo = cells.find((c) => c.forest_call === "unlikely" && c.outcome === "yes");
+  if (!wrongYes || !wrongNo) return "";
+  return (
+    `Cases worth a second look. ${wrongYes.disagreed} of the ${wrongYes.n} customers the algorithm wrongly called ` +
+    `likely had a persona with a doubt and a reason; ${wrongNo.disagreed} of the ${wrongNo.n} it wrongly called ` +
+    `unlikely had a persona leaning yes.`
+  );
+}
+
+export function combinedLine(combined: EvidenceDoc["ai_layer"]["combined"]): string {
+  return WORDS.ai_combined.replace("{predicted}", pct(combined.predicted)).replace("{observed}", pct(combined.observed));
+}
+
+/** Where a share (0-1) sits on a chart axis of the given width, after a left margin. */
+export function xAt(share: number, left: number, width: number): number {
+  return left + Math.min(1, Math.max(0, share)) * width;
+}
+
+/** An SVG path for a mark of the given shape and size, centred on (x, y). */
+export function markPath(shape: "circle" | "square" | "triangle", x: number, y: number, r: number): string {
+  if (shape === "square") return `M${x - r},${y - r}h${2 * r}v${2 * r}h${-2 * r}Z`;
+  if (shape === "triangle") return `M${x},${y - r * 1.2}L${x + r * 1.1},${y + r * 0.8}L${x - r * 1.1},${y + r * 0.8}Z`;
+  return `M${x - r},${y}a${r},${r} 0 1,0 ${2 * r},0a${r},${r} 0 1,0 ${-2 * r},0`;
+}
+
+/** A share with one decimal: 0.0913 -> "9.1%". */
+export function pct1(x: number): string {
+  return `${(x * 100).toFixed(1)}%`;
+}
+
+/** E1's three rule lines, pass or miss first. */
+export function e1Lines(e1: EvidenceDoc["e1"]): RuleLine[] {
+  const [lo, hi] = e1.auc_95;
+  return [
+    { rule: "Ranking", passes: e1.auc_passes,
+      text: `${e1.auc_passes ? "Reached" : "Missed"} the 0.70 bar: ${e1.auc.toFixed(3)} (range ${(lo ?? 0).toFixed(3)} to ${(hi ?? 0).toFixed(3)}).` },
+    { rule: "Level", passes: e1.level_passes,
+      text: `${e1.level_passes ? "Within" : "Outside"} 2 points: predicted ${pct1(e1.predicted)} against the real ${pct1(e1.observed)}.` },
+    { rule: "Calibration", passes: e1.calibration_passes,
+      text: `${e1.calibration_passes ? "Every" : "Not every"} tenth of customers within 5 points of its prediction.` },
+  ];
+}
diff --git a/site/src/data/evidenceData.ts b/site/src/data/evidenceData.ts
new file mode 100644
index 0000000..665e472
--- /dev/null
+++ b/site/src/data/evidenceData.ts
@@ -0,0 +1,47 @@
+/** Loads evidence.json (chapter 6: the 2010 test, the AI layer, the 2008-09 checks) for chapter 6 only, once per visit. */
+import { useEffect, useState } from "react";
+import { checkContract, defaultFetch, type FetchJson } from "./load";
+import type { EvidenceDoc } from "./schema-types";
+
+let pending: Promise<EvidenceDoc> | null = null;
+
+/** Fetches evidence.json from base (default /data/v1), checks its contract and that the 2010 result has its three
+ * real-data systems and the AI layer its four cells. */
+export async function loadEvidence(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<EvidenceDoc> {
+  const doc = (await fetchJson(`${base}/evidence.json`)) as EvidenceDoc;
+  checkContract("evidence", doc);
+  if (doc.e8.systems.length !== 3) throw new Error(`evidence.json: ${doc.e8.systems.length} systems, expected 3`);
+  if (doc.ai_layer.cells.length !== 4) throw new Error(`evidence.json: ${doc.ai_layer.cells.length} cells, expected 4`);
+  return doc;
+}
+
+/** Shared load (started on first use). resetEvidenceData() is for tests. */
+export function evidenceData(): Promise<EvidenceDoc> {
+  pending ??= loadEvidence();
+  return pending;
+}
+
+export function resetEvidenceData(): void {
+  pending = null;
+}
+
+export interface EvidenceDataState {
+  data: EvidenceDoc | null;
+  error: string | null;
+}
+
+/** { data, error }: both null while loading. */
+export function useEvidenceData(): EvidenceDataState {
+  const [state, setState] = useState<EvidenceDataState>({ data: null, error: null });
+  useEffect(() => {
+    let live = true;
+    evidenceData().then(
+      (data) => live && setState({ data, error: null }),
+      (error: unknown) => live && setState({ data: null, error: error instanceof Error ? error.message : String(error) }),
+    );
+    return () => {
+      live = false;
+    };
+  }, []);
+  return state;
+}
```

## Rules
- Only these two new files.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site exec vitest run tests/trust-view.test.ts`. Other test files wait for briefs B-064 and B-065 and may fail until then: don't open them or try to fix them.
