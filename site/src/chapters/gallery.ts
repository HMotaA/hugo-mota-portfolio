/** Gallery maths for chapter 2: the order of the ten cards, the 100 figures of each, and the headline ratio. */
import type { TypesDoc } from "../data/schema-types";

type TypeEntry = TypesDoc["types"][number];
type Customer = TypesDoc["types"][number]["customers"][number];

/** Cards from the lowest yes-rate to the highest; ties keep type order. */
export function galleryOrder(types: readonly TypeEntry[]): TypeEntry[] {
  return [...types].sort((a, b) => a.yes_rate - b.yes_rate || a.type_id - b.type_id);
}

/** The 100 figures in reading order: those who said yes first (filled), then the rest; each group in customer order. */
export function figures(customers: readonly Customer[]): Customer[] {
  const yes = [];
  const no = [];
  for (const c of customers) {
    if (c.real.said_yes) yes.push(c);
    else no.push(c);
  }
  return [...yes, ...no];
}

/** How many times more often the most likely type says yes than the least likely, rounded to a whole number. */
export function timesAsOften(types: readonly TypeEntry[]): number {
  const rates = types.map((t) => t.yes_rate);
  return Math.round(Math.max(...rates) / Math.min(...rates));
}
