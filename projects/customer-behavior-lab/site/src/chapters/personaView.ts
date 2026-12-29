/** Chapter 3's words and pure helpers: a type's four customers, their facts in words, and the labels for where a
 * persona stopped, why an answer was left out and where each card sentence comes from (the judge's story.json). */
import story from "../content/story.json";
import type { PersonaDoc } from "../data/schema-types";

export type PersonaCustomer = PersonaDoc["types"][number]["customers"][number];
export type PersonaAnswer = PersonaCustomer["answers"][number];
export type CardSource = PersonaCustomer["card"][number]["source"];

export const WORDS = story.persona;

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
  "November", "December"];

/** The four customers of a type, in the document's order (low to high estimate); empty for an unknown type. */
export function customersOf(doc: PersonaDoc, typeId: number): readonly PersonaCustomer[] {
  return doc.types.find((t) => t.type_id === typeId)?.customers ?? [];
}

/** A probability as a whole percentage ("3%"); under half a percent reads "under 1%". */
export function percent(p: number): string {
  return p < 0.005 ? "under 1%" : `${Math.round(p * 100)}%`;
}

/** Who the customer is, in one line: "56, blue-collar, married, 6 years of school"; an unknown marital status reads
 * "marital status unknown". */
export function whoLine(c: PersonaCustomer): string {
  const marital = c.marital === "unknown" ? "marital status unknown" : c.marital;
  return `${c.age}, ${c.job}, ${marital}, ${c.education}`;
}

const yesNo = (value: boolean | null) => (value === null ? "unknown" : value ? "yes" : "no");

/** The bank's other facts: "Housing loan: yes · Personal loan: no · Earlier campaigns: never contacted before". */
export function bankLine(c: PersonaCustomer): string {
  return `Housing loan: ${yesNo(c.housing_loan)} · Personal loan: ${yesNo(c.personal_loan)} · Earlier campaigns: ${c.earlier_campaigns}`;
}

/** "AI persona of customer #1779, not their words". */
export function personaLabel(customerId: number): string {
  return WORDS.persona.replace("{id}", String(customerId));
}

export function stoppedLabel(stage: PersonaAnswer["stopped_at"]): string {
  return WORDS.stopped[stage];
}

export function leftOutLabel(reason: NonNullable<PersonaAnswer["left_out"]>): string {
  return WORDS.left_out[reason];
}

export function sourceLabel(source: CardSource): string {
  return WORDS.sources[source];
}

/** "2026-12-02" as "2 December 2026". */
export function longDate(iso: string): string {
  const [year, month, day] = iso.split("-").map(Number);
  return `${day} ${MONTHS[(month ?? 1) - 1]} ${year}`;
}

/** The footer: when, with which model and card, how the four were chosen. */
export function footerLine(recording: PersonaDoc["recording"]): string {
  return WORDS.footer.replace("{recorded}", longDate(recording.recorded)).replace("{model}", recording.model)
    .replace("{card}", recording.card).replace("{rule}", recording.rule);
}
