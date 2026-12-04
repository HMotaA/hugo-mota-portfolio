# Brief B-058: chapter 3's data loader and helpers (exact-code brief; M5 plan, section 3)

## Goal
Chapter 3 reads `persona.json` (B-057). This brief adds its lazy loader, `site/src/data/personaData.ts` (the same pattern as `typesData.ts`), and `site/src/chapters/personaView.ts`: the pure helpers that pick a type's four customers and put facts, labels and the footer in the judge's words from `story.json`. (`personaView.ts`, not `persona.ts`: the page will be `Persona.tsx`, and the two names would clash on a case-insensitive disk.)

Apply exactly the diff below. The tests in `site/tests/persona-data.test.tsx` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
None: both files are new, created whole from the diff. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/personaView.ts b/site/src/chapters/personaView.ts
new file mode 100644
index 0000000..858a4e3
--- /dev/null
+++ b/site/src/chapters/personaView.ts
@@ -0,0 +1,64 @@
+/** Chapter 3's words and pure helpers: a type's four customers, their facts in words, and the labels for where a
+ * persona stopped, why an answer was left out and where each card sentence comes from (the judge's story.json). */
+import story from "../content/story.json";
+import type { PersonaDoc } from "../data/schema-types";
+
+export type PersonaCustomer = PersonaDoc["types"][number]["customers"][number];
+export type PersonaAnswer = PersonaCustomer["answers"][number];
+export type CardSource = PersonaCustomer["card"][number]["source"];
+
+export const WORDS = story.persona;
+
+const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
+  "November", "December"];
+
+/** The four customers of a type, in the document's order (low to high estimate); empty for an unknown type. */
+export function customersOf(doc: PersonaDoc, typeId: number): readonly PersonaCustomer[] {
+  return doc.types.find((t) => t.type_id === typeId)?.customers ?? [];
+}
+
+/** A probability as a whole percentage ("3%"); under half a percent reads "under 1%". */
+export function percent(p: number): string {
+  return p < 0.005 ? "under 1%" : `${Math.round(p * 100)}%`;
+}
+
+/** Who the customer is, in one line: "56, blue-collar, married, 6 years of school". */
+export function whoLine(c: PersonaCustomer): string {
+  return `${c.age}, ${c.job}, ${c.marital}, ${c.education}`;
+}
+
+const yesNo = (value: boolean | null) => (value === null ? "unknown" : value ? "yes" : "no");
+
+/** The bank's other facts: "Housing loan: yes · Personal loan: no · Earlier campaigns: never contacted before". */
+export function bankLine(c: PersonaCustomer): string {
+  return `Housing loan: ${yesNo(c.housing_loan)} · Personal loan: ${yesNo(c.personal_loan)} · Earlier campaigns: ${c.earlier_campaigns}`;
+}
+
+/** "AI persona of customer #1779, not their words". */
+export function personaLabel(customerId: number): string {
+  return WORDS.persona.replace("{id}", String(customerId));
+}
+
+export function stoppedLabel(stage: PersonaAnswer["stopped_at"]): string {
+  return WORDS.stopped[stage];
+}
+
+export function leftOutLabel(reason: NonNullable<PersonaAnswer["left_out"]>): string {
+  return WORDS.left_out[reason];
+}
+
+export function sourceLabel(source: CardSource): string {
+  return WORDS.sources[source];
+}
+
+/** "2026-12-02" as "2 December 2026". */
+export function longDate(iso: string): string {
+  const [year, month, day] = iso.split("-").map(Number);
+  return `${day} ${MONTHS[(month ?? 1) - 1]} ${year}`;
+}
+
+/** The footer: when, with which model and card, how the four were chosen. */
+export function footerLine(recording: PersonaDoc["recording"]): string {
+  return WORDS.footer.replace("{recorded}", longDate(recording.recorded)).replace("{model}", recording.model)
+    .replace("{card}", recording.card).replace("{rule}", recording.rule);
+}
diff --git a/site/src/data/personaData.ts b/site/src/data/personaData.ts
new file mode 100644
index 0000000..9356af8
--- /dev/null
+++ b/site/src/data/personaData.ts
@@ -0,0 +1,55 @@
+/** Loads persona.json (chapter 3's customers, cards and recorded answers) for chapter 3 only, once per page visit. */
+import { useEffect, useState } from "react";
+import { checkContract, defaultFetch, type FetchJson } from "./load";
+import type { PersonaDoc } from "./schema-types";
+
+let pending: Promise<PersonaDoc> | null = null;
+
+/** Fetches persona.json from base (default /data/v1), checks its contract and that every type has four customers with
+ * three answers each. */
+export async function loadPersona(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<PersonaDoc> {
+  const doc = (await fetchJson(`${base}/persona.json`)) as PersonaDoc;
+  checkContract("persona", doc);
+  for (const type of doc.types) {
+    if (type.customers.length !== 4) {
+      throw new Error(`persona.json: type ${type.type_id} has ${type.customers.length} customers, expected 4`);
+    }
+    for (const customer of type.customers) {
+      if (customer.answers.length !== 3) {
+        throw new Error(`persona.json: customer ${customer.customer_id} has ${customer.answers.length} answers, expected 3`);
+      }
+    }
+  }
+  return doc;
+}
+
+/** Shared load (started on first use). resetPersonaData() is for tests. */
+export function personaData(): Promise<PersonaDoc> {
+  pending ??= loadPersona();
+  return pending;
+}
+
+export function resetPersonaData(): void {
+  pending = null;
+}
+
+export interface PersonaDataState {
+  data: PersonaDoc | null;
+  error: string | null;
+}
+
+/** { data, error }: both null while loading. */
+export function usePersonaData(): PersonaDataState {
+  const [state, setState] = useState<PersonaDataState>({ data: null, error: null });
+  useEffect(() => {
+    let live = true;
+    personaData().then(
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
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
