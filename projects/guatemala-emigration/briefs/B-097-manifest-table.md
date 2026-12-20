# Brief B-097: the manifest table and the household-size warning (exact-code brief, one new file, one edit)

## Goal
Create `site/src/manifest/ManifestTable.tsx` and edit `site/src/data/types.ts` exactly as below. The tests in
`site/tests/manifest-table.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/data/types.ts`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, the manifest. Its rows are groups of emigrants, never people: sex by age at leaving, with the people still
abroad in 2018 by period. Under it, the household-size warning shows the odds ratios with and without emigrants
counted back, side by side. The next brief puts both on the page with their states.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/data/types.ts b/site/src/data/types.ts
index c489df2..0467330 100644
--- a/site/src/data/types.ts
+++ b/site/src/data/types.ts
@@ -1,4 +1,4 @@
-// Shapes of the site data written by `make site-data` (site/schemas/tablero.schema.json, anios.schema.json).
+// Shapes of the site data written by `make site-data` (site/schemas/*.schema.json).
 export type Estado = "above" | "near" | "below";
 
 export interface BoardRow {
@@ -31,3 +31,22 @@ export interface Gap {
   municipios: { id: number; clase: GapClass | null; prueba: boolean }[];
   conteos: { more: number; less: number; none: number; hidden: number };
 }
+
+export interface ManifestGroup {
+  sexo: "hombre" | "mujer";
+  edad: string;
+  conteos: (number | null)[];
+}
+
+export interface SizeRow {
+  banda: string;
+  con: number[];
+  sin: number[];
+}
+
+export interface Manifest {
+  departamentos: number;
+  periodos: string[];
+  grupos: ManifestGroup[];
+  tamano: SizeRow[];
+}
diff --git a/site/src/manifest/ManifestTable.tsx b/site/src/manifest/ManifestTable.tsx
new file mode 100644
index 0000000..dc08ab4
--- /dev/null
+++ b/site/src/manifest/ManifestTable.tsx
@@ -0,0 +1,110 @@
+// The manifest (M8, B-097): groups of emigrants, never people, by sex and age at leaving and by period, with the
+// household-size warning under it. Every number is read from data/manifiesto.json.
+import type { Manifest, ManifestGroup, SizeRow } from "../data/types";
+
+export const SEX_WORDS: Record<ManifestGroup["sexo"], string> = { hombre: "Men", mujer: "Women" };
+export const AGE_WORDS: Record<string, string> = {
+  "<15": "under 15",
+  "15-17": "15 to 17",
+  "18-29": "18 to 29",
+  "30-44": "30 to 44",
+  "45+": "45 and over",
+};
+export const PERIOD_WORDS: Record<string, string> = {
+  "2008-2012": "Left 2008 to 2012",
+  "2013-2018": "Left 2013 to 2018",
+  no_declarado: "Year not declared",
+};
+export const HIDDEN = "too few to publish";
+
+const N = new Intl.NumberFormat("en-US");
+
+/** The row label: "Men, 18 to 29 at leaving"; an age code missing from AGE_WORDS is shown as it is. */
+export function groupLabel(g: ManifestGroup): string {
+  return `${SEX_WORDS[g.sexo]}, ${AGE_WORDS[g.edad] ?? g.edad} at leaving`;
+}
+
+/** The sentence over the table: the largest group by its count over the declared years, and the total there. */
+export function largestGroupLine(m: Manifest): string {
+  const declared = (g: ManifestGroup) => (g.conteos[0] ?? 0) + (g.conteos[1] ?? 0);
+  const top = m.grupos.reduce((a, b) => (declared(b) > declared(a) ? b : a));
+  const total = m.grupos.reduce((s, g) => s + declared(g), 0);
+  return (
+    `${groupLabel(top)} are the largest group: ${N.format(declared(top))} of the ${N.format(total)} people ` +
+    `still abroad in 2018 with a declared year of leaving, in the ${m.departamentos} departments shown.`
+  );
+}
+
+/** An odds ratio with its interval: [7.34, 7.11, 7.59] gives "7.34 (7.11 to 7.59)". */
+export function formatRatio(v: number[]): string {
+  return `${v[0] ?? ""} (${v[1] ?? ""} to ${v[2] ?? ""})`;
+}
+
+/** The size band as words: "3-4" gives "3 to 4 members", "7+" gives "7 or more members". */
+export function bandWords(banda: string): string {
+  return banda.endsWith("+") ? `${banda.slice(0, -1)} or more members` : `${banda.replace("-", " to ")} members`;
+}
+
+/** The manifest table: one row per group, one column per period, a hidden count in words. */
+export function ManifestTable({ manifest }: { manifest: Manifest }) {
+  return (
+    <table className="manifest">
+      <caption>
+        Who left: people still abroad in 2018, by sex and age at leaving ({manifest.departamentos} development
+        departments; the 4 test departments are left out)
+      </caption>
+      <thead>
+        <tr>
+          <th scope="col">Group</th>
+          {manifest.periodos.map((p) => (
+            <th scope="col" key={p}>
+              {PERIOD_WORDS[p] ?? p}
+            </th>
+          ))}
+        </tr>
+      </thead>
+      <tbody>
+        {manifest.grupos.map((g) => (
+          <tr key={`${g.sexo}${g.edad}`} className="manifest-row">
+            <th scope="row">{groupLabel(g)}</th>
+            {g.conteos.map((c, i) => (
+              <td key={manifest.periodos[i] ?? i}>{c === null ? HIDDEN : N.format(c)}</td>
+            ))}
+          </tr>
+        ))}
+      </tbody>
+    </table>
+  );
+}
+
+/** The household-size warning: the odds ratios with and without the add-back, side by side, and what they mean. */
+export function SizeWarning({ rows }: { rows: SizeRow[] }) {
+  return (
+    <div className="size-warning">
+      <p>
+        <strong>Household size points both ways.</strong> Counted with each emigrant put back in their 2018 household,
+        larger households show higher odds that someone left in 2008 to 2017; counted only by who was there in 2018,
+        they show lower odds. Neither count is a bound, so the study does not read household size.
+      </p>
+      <table>
+        <caption>Odds of leaving in 2008 to 2017 against households of 1 to 2 members (95% intervals)</caption>
+        <thead>
+          <tr>
+            <th scope="col">Household size</th>
+            <th scope="col">Emigrants counted back</th>
+            <th scope="col">Only who was there in 2018</th>
+          </tr>
+        </thead>
+        <tbody>
+          {rows.map((r) => (
+            <tr key={r.banda}>
+              <th scope="row">{bandWords(r.banda)}</th>
+              <td>{formatRatio(r.con)}</td>
+              <td>{formatRatio(r.sin)}</td>
+            </tr>
+          ))}
+        </tbody>
+      </table>
+    </div>
+  );
+}
```

Reference ran: `npm --prefix site run check` (128 of 128 tests, build) and `npm --prefix site run e2e` (18 of 18),
2026-12-20.

## Known pitfalls
- Create the folder `site/src/manifest/` for the new file.
- The new types go at the end of `types.ts`, after a blank line; the first comment line of `types.ts` changes too.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Create the new file with the file-writing tool; edit `types.ts` with small targeted edits, never rewriting it. Run
  commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/manifest/ManifestTable.tsx`; only edit `site/src/data/types.ts`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/manifest-table.test.tsx`
