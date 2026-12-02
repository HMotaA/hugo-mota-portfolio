import { describe, expect, test } from "vitest";
import typesJson from "../public/data/v1/types.json";
import { figures, galleryOrder, timesAsOften } from "../src/chapters/gallery";
import type { TypesDoc } from "../src/data/schema-types";

const types = (typesJson as TypesDoc).types;

/** The type at index i (fails loudly instead of a non-null assertion). */
function typeAt(i: number) {
  const t = types[i];
  if (!t) throw new Error(`no type at ${i}`);
  return t;
}

describe("gallery maths", () => {
  test("cards from the lowest yes-rate to the highest, ties by type", () => {
    expect(galleryOrder(types).map((t) => t.type_id)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
    const shuffled = [types[9], types[0], types[4], types[3]].filter((t) => t !== undefined);
    expect(galleryOrder(shuffled).map((t) => t.type_id)).toEqual([1, 4, 5, 10]);
    const tie = [{ ...typeAt(1), yes_rate: 0.1 }, { ...typeAt(0), yes_rate: 0.1 }];
    expect(galleryOrder(tie).map((t) => t.type_id)).toEqual([1, 2]);
    expect(types.map((t) => t.type_id)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
  });

  test("100 figures, yeses first, each group in customer order", () => {
    const f = figures(typeAt(9).customers);
    expect(f).toHaveLength(100);
    expect(f.slice(0, 55).every((c) => c.real.said_yes)).toBe(true);
    expect(f.slice(55).every((c) => !c.real.said_yes)).toBe(true);
    const ids = (part: typeof f) => part.map((c) => c.customer_id);
    expect(ids(f.slice(0, 55))).toEqual([...ids(f.slice(0, 55))].sort((a, b) => a - b));
    expect(new Set(ids(f)).size).toBe(100);
  });

  test("the headline ratio comes from the real rates", () => {
    expect(timesAsOften(types)).toBe(10);
    expect(timesAsOften([{ ...typeAt(0), yes_rate: 0.05 }, { ...typeAt(1), yes_rate: 0.3 }])).toBe(6);
  });
});
