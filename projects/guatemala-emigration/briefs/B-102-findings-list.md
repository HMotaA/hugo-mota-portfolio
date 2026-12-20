# Brief B-102: the short findings as sentences and a table (exact-code brief, one new file, one edit)

## Goal
Create `site/src/findings/FindingsList.tsx` and edit `site/src/data/types.ts` exactly as below. The tests in
`site/tests/findings-list.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/data/types.ts`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, the short findings after the desk. Six findings, each a title, sentences built from `data/hallazgos.json` and
a link to its results document; "What holds" adds a table with a verdict per later check and a line naming what holds
under every check. A number the export already rounded is shown as stored, never rounded again. The next brief puts the
section on the page with its states.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/data/types.ts b/site/src/data/types.ts
index aeb1ff6..3a0f7a0 100644
--- a/site/src/data/types.ts
+++ b/site/src/data/types.ts
@@ -83,3 +83,43 @@ export interface Desk {
   nota: string;
   respuestas: DeskAnswer[];
 }
+
+export interface FindingType {
+  tipo: number;
+  municipios: number;
+  cuota: number;
+  ic: [number, number];
+}
+
+export interface FindingHolds {
+  termino: string;
+  estimado: number;
+  ic: [number, number];
+  razon_odds: number;
+  razon_odds_ic: [number, number];
+  holm: number;
+  z_espacial: number;
+  lecturas: [number, number];
+}
+
+export interface FindingReader {
+  lector: string;
+  celdas: number;
+  errores: number;
+  superior: number;
+}
+
+export interface Findings {
+  tipos: {
+    k: number;
+    estable: boolean;
+    municipios: number;
+    grupos: FindingType[];
+    diferencias: { entrada: string; tipo_1: number; tipo_2: number }[];
+  };
+  se_sostiene: FindingHolds[];
+  prediccion: { modelos: number; mejor: string; mejora: number; ic: [number, number]; supera: boolean };
+  parte4: { eventos: number; persona_anios: number; ganador: string };
+  remesas: { hogares_si: number; hogares_no: number; municipios: number; municipios_mostrados: number };
+  lectores: FindingReader[];
+}
diff --git a/site/src/findings/FindingsList.tsx b/site/src/findings/FindingsList.tsx
new file mode 100644
index 0000000..2088781
--- /dev/null
+++ b/site/src/findings/FindingsList.tsx
@@ -0,0 +1,200 @@
+// The short findings after the desk (M8, B-102): every number and every verdict is computed here from
+// data/hallazgos.json, so a changed report changes the words with it. A number the export already rounded to three
+// significant digits is shown as stored, never rounded again (B-101a: rounding twice turned 3.05 into 3.03).
+import type { Findings, FindingHolds } from "../data/types";
+
+export const DOCS = "https://github.com/HMotaA/hugo-mota-portfolio/blob/feat/guatemala-emigration/projects/guatemala-emigration/docs";
+export const HOLM_LEVEL = 0.05;
+export const Z_95 = 1.96;
+// The pre-registered reading bar (docs/prereg-extraction.md, H1): error at most 0.5%, upper bound at most 1.0%.
+export const READ_BAR = { error: 0.005, upper: 0.01 };
+
+export const INPUT_WORDS: Record<string, string> = {
+  Services: "services",
+  Housing: "poor housing",
+  Education: "education",
+  Farm: "farm work",
+  Labour: "labour-market activity",
+  Age: "household size",
+  Urban__urbana: "urban share",
+  Identity__maya: "Maya share",
+  Identity__idioma_maya: "Mayan-language share",
+  dist_capital_km: "distance to the capital",
+  dist_frontera_mx_km: "distance to the Mexican border",
+};
+export const HOLDS_WORDS: Record<string, string> = {
+  Urban__urbana: "Urban share, within departments",
+  emig_previa_1992_2002_pct: "Earlier emigration 1992–2002, between the 18 departments",
+  Education: "Education, within departments",
+  dist_frontera_mx_km: "Distance to the Mexican border, within departments",
+};
+export const MODEL_WORDS: Record<string, string> = {
+  a: "the national mean (a)",
+  c: "the multilevel model with a spatial term (c)",
+  d: "gradient boosting (d)",
+  e: "the Gaussian process (e)",
+  e_lineal: "the Gaussian process with earlier emigration as its linear mean (e)",
+};
+export const WINNER_WORDS: Record<string, string> = {
+  logistica: "logistic regression",
+  boosting: "gradient boosting",
+  mlp: "the neural-network ensemble",
+};
+export const READER_WORDS: Record<string, string> = { qwen: "Qwen", claude_blind: "Claude (reading blind)" };
+
+const count = new Intl.NumberFormat("en-US");
+
+/** A rate computed here from two counts, as a percent with two decimals: 126202 / 78047224 gives "0.16%". */
+export function pct(x: number): string {
+  return `${(x * 100).toFixed(2)}%`;
+}
+
+/** A stored share (three significant digits) as a percent with the same digits: 0.0603 gives "6.03%". */
+export function storedPct(x: number): string {
+  return `${(x * 100).toPrecision(3)}%`;
+}
+
+/** A stored number as written, with a sign and a true minus sign: -0.135 gives "−0.135", 1.15 gives "+1.15". */
+export function signed(x: number): string {
+  return `${x < 0 ? "−" : "+"}${Math.abs(x)}`;
+}
+
+/** Whether a stable row survives both later checks: Holm across the 12 coefficients and the spatial term. */
+export function holdsEverywhere(r: FindingHolds): boolean {
+  return r.holm < HOLM_LEVEL && Math.abs(r.z_espacial) >= Z_95;
+}
+
+/** The line under the table: which rows hold under every check, named in table order. */
+export function everyCheckLine(rows: FindingHolds[]): string {
+  const names = rows.filter(holdsEverywhere).map((r) => (HOLDS_WORDS[r.termino] ?? r.termino).split(",")[0] ?? "");
+  if (names.length === 0) return "None of them holds under every check.";
+  if (names.length === 1) return `Only ${(names[0] ?? "").toLowerCase()} holds under every check.`;
+  return `${names.join(", ")} hold under every check.`;
+}
+
+/** The odds ratio and its interval as stored: "0.746 (0.649 to 0.858)". */
+export function oddsWords(r: FindingHolds): string {
+  const [lo, hi] = r.razon_odds_ic;
+  return `${r.razon_odds} (${lo} to ${hi})`;
+}
+
+/** The types finding: the shares by type, then the inputs that set them apart. */
+export function typesLines(f: Findings["tipos"]): [string, string, string] {
+  const byShare = [...f.grupos].sort((a, b) => b.cuota - a.cuota);
+  const shares = byShare
+    .map((g) => `type ${g.tipo} (${g.municipios} municipalities): ${storedPct(g.cuota)}, 95% interval ${storedPct(g.ic[0])} to ${storedPct(g.ic[1])}`)
+    .join("; ");
+  const lead = `The ${f.municipios} development municipalities fall into ${f.k} types by their 2002 conditions. Households with someone who left in 2008–2018: ${shares}.`;
+  const diffs = f.diferencias
+    .map((d) => `${INPUT_WORDS[d.entrada] ?? d.entrada} (${signed(d.tipo_2)} against ${signed(d.tipo_1)} standard deviations)`)
+    .join(", ");
+  const apart = `Type 2 differs from type 1 most in ${diffs}.`;
+  const grade = f.estable
+    ? "Stable by the pre-registered rule."
+    : "Unstable by the pre-registered rule: a finer split fits better but does not reproduce, so read the two types as a rough split.";
+  return [lead, apart, grade];
+}
+
+/** The prediction finding: whether any model beat the earlier-emigration baseline, and the best gain. */
+export function predictionLines(p: Findings["prediccion"]): [string, string] {
+  const verdict = p.supera
+    ? `At least one of the ${p.modelos} models beat the baseline that uses only earlier emigration.`
+    : `None of the ${p.modelos} models beat the baseline that uses only earlier emigration.`;
+  const best = `The best, ${MODEL_WORDS[p.mejor] ?? p.mejor}, cut the mean absolute error by ${signed(p.mejora)} percentage points (95% interval ${signed(p.ic[0])} to ${signed(p.ic[1])}); the rule needed at least 0.5 with the interval above zero.`;
+  return [verdict, best];
+}
+
+/** The Part 4 finding: the yearly rate of leaving in 2008–2017, with its counts. */
+export function part4Line(p: Findings["parte4"]): string {
+  const rate = pct(p.eventos / p.persona_anios);
+  return `People in the 18 development departments in 2008–2017 left at about ${rate} a year, and were still abroad in 2018: ${count.format(p.eventos)} departures in ${count.format(p.persona_anios)} person-years. The rates by trait come from a ${WINNER_WORDS[p.ganador] ?? p.ganador}, the only model of the bake-off inside its calibration limits.`;
+}
+
+/** The remittance finding: the national share, its base, and how many municipalities are published. */
+export function remittanceLine(r: Findings["remesas"]): string {
+  const base = r.hogares_si + r.hogares_no;
+  return `${pct(r.hogares_si / base)} of households reported receiving remittances in 2018: ${count.format(r.hogares_si)} of the ${count.format(base)} that answered. Municipal shares pass the publication rule in ${r.municipios_mostrados} of ${r.municipios} municipalities. Measured in 2018, so this is described, never used as an input.`;
+}
+
+/** The 2002 readers finding: each reader's error with its upper bound, then whether any meets the bar alone. */
+export function readerLines(readers: Findings["lectores"]): [string, string] {
+  const each = readers
+    .map((r) => `${READER_WORDS[r.lector] ?? r.lector} misread ${count.format(r.errores)} of ${count.format(r.celdas)} cells (${pct(r.errores / r.celdas)}, upper bound ${storedPct(r.superior)})`)
+    .join("; ");
+  const meets = readers.filter((r) => r.errores / r.celdas <= READ_BAR.error && r.superior <= READ_BAR.upper).length;
+  const bar =
+    meets === 0
+      ? "Neither meets the pre-registered bar on its own (error at most 0.5%, upper bound at most 1.0%): the readers help, but a person still checks."
+      : `${meets} of ${readers.length} meet the pre-registered bar on their own (error at most 0.5%, upper bound at most 1.0%).`;
+  return [`Two AI readers read the scanned 2002 report cell by cell. ${each}.`, bar];
+}
+
+/** One finding: its title, its lines, and the results document it comes from. */
+function Finding({ title, lines, doc, children }: { title: string; lines: string[]; doc: string; children?: React.ReactNode }) {
+  return (
+    <article className="finding">
+      <h3>{title}</h3>
+      {lines.map((l) => (
+        <p key={l}>{l}</p>
+      ))}
+      {children}
+      <p className="finding-source">
+        <a href={`${DOCS}/${doc}`}>Source: {doc}</a>
+      </p>
+    </article>
+  );
+}
+
+/** The six short findings, in story order. */
+export function FindingsList({ data }: { data: Findings }) {
+  return (
+    <div className="findings-list">
+      <Finding title="Two kinds of municipality" lines={typesLines(data.tipos)} doc="results-part3-municipios.md" />
+      <Finding
+        title="What holds"
+        lines={[
+          "Four 2002 conditions met the pre-registered rule: an interval that excludes zero, and the same sign in at least 80% of 200 refits that each leave out 3 departments. Two later checks narrow them.",
+        ]}
+        doc="results-part2.md"
+      >
+        <table className="findings-table">
+          <caption>The four associations, per standard deviation of each condition</caption>
+          <thead>
+            <tr>
+              <th scope="col">Condition</th>
+              <th scope="col">Odds ratio (95% interval)</th>
+              <th scope="col">Holm, 12 coefficients</th>
+              <th scope="col">With a spatial term</th>
+              <th scope="col">Reading error</th>
+            </tr>
+          </thead>
+          <tbody>
+            {data.se_sostiene.map((r) => (
+              <tr key={r.termino}>
+                <th scope="row">{HOLDS_WORDS[r.termino] ?? r.termino}</th>
+                <td>{oddsWords(r)}</td>
+                <td>{r.holm < HOLM_LEVEL ? "holds" : "does not hold"}</td>
+                <td>{Math.abs(r.z_espacial) >= Z_95 ? "holds" : "loses its signal"}</td>
+                <td>
+                  held in {r.lecturas[0]} of {r.lecturas[1]} readings
+                </td>
+              </tr>
+            ))}
+          </tbody>
+        </table>
+        <p className="findings-verdict">{everyCheckLine(data.se_sostiene)}</p>
+      </Finding>
+      <Finding
+        title="Earlier emigration predicts as well as any model"
+        lines={[
+          ...predictionLines(data.prediccion),
+          "The 4 test departments, opened once afterwards and not a clean holdout, question this finding.",
+        ]}
+        doc="results-prediction.md"
+      />
+      <Finding title="Who left, year by year" lines={[part4Line(data.parte4)]} doc="results-part4.md" />
+      <Finding title="The money home" lines={[remittanceLine(data.remesas)]} doc="data-decisions.md" />
+      <Finding title="Rebuilding the 2002 census" lines={readerLines(data.lectores)} doc="results-extraction.md" />
+    </div>
+  );
+}
```

Reference ran: `npm --prefix site run check` (171 of 171 tests, build) and `npm --prefix site run e2e` (23 of 23, 1 skipped by
design: the phone-only test at 1440 px), 2026-12-20.

## Known pitfalls
- Create the folder `site/src/findings/` for the new file.
- The new types go at the end of `types.ts`, after a blank line.
- The minus sign in `signed` is U+2212 (−), not a hyphen; the dash in 2008–2018 and 1992–2002 is U+2013 (–).
- `Finding` is not exported; it takes optional `children` typed as `React.ReactNode`.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Create the new file with the file-writing tool; edit `types.ts` with small targeted edits, never rewriting it. Run
  commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/findings/FindingsList.tsx`; only edit `site/src/data/types.ts`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/findings-list.test.tsx`
