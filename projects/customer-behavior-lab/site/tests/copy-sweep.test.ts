/** M7 A2 copy sweep (docs/plans/M7-release-candidate.md section 5; A2 design review, finding 5 and 6): one preposition for
 * the test year, plain words for the forests and the judge, one meaning of "Robust", and an unknown marital status that
 * reads as one. */
import { describe, expect, test } from "vitest";
import story from "../src/content/story.json";
import card from "../src/content/model-card.json";
import { whoLine, type PersonaCustomer } from "../src/chapters/personaView";

const all = (v: unknown): string[] =>
  typeof v === "string" ? [v] : Array.isArray(v) ? v.flatMap(all) : v && typeof v === "object" ? Object.values(v).flatMap(all) : [];
const shown = (doc: Record<string, unknown>) => all(Object.fromEntries(Object.entries(doc).filter(([k]) => k !== "written_by")));

describe("the copy sweep", () => {
  test("the test year is 'in 2010', never 'on 2010'; chapters are 'in chapter N'", () => {
    const lines = [...shown(story), ...shown(card)];
    expect(lines.filter((l) => /\bon 2010\b/i.test(l))).toEqual([]);
    expect(lines.filter((l) => /\bon chapter \d/i.test(l))).toEqual([]);
    expect(lines.filter((l) => /\bin 2010\b/i.test(l)).length).toBeGreaterThanOrEqual(5);
  });

  test("no 'forests' and no 'the judge' in reader-facing words outside chapter 7's model table", () => {
    const lines = shown(story);
    expect(lines.filter((l) => /forests?\b/i.test(l) && !/random forest\)/.test(l))).toEqual([]);
    expect(lines.filter((l) => /\bthe judge\b/i.test(l))).toEqual([]);
    expect([...shown(card)].filter((l) => /\bthe judge\b/i.test(l))).toEqual([]);
  });

  test("whom to contact: versions agree, a plain break-even, and no futures label", () => {
    expect(story.contact.agree).toBe("{n} of 20 versions agree");
    expect(story.contact.break_even).toBe("worth contacting above {r}×");
    expect(story.contact.lede.startsWith("From real data: 20 versions of the algorithm, each trained on")).toBe(true);
    expect(story.contact.caveat).toBe("The 20 versions agree with each other on 2008–09. In 2010, the algorithm's order of the types did not hold (chapter 6).");
    expect(all(story.contact).filter((l) => /Robust|pays above/.test(l))).toEqual([]);
  });

  test("an unknown marital status reads 'marital status unknown'; a known one is unchanged", () => {
    const c = (marital: string) => ({ age: 66, job: "retired", marital, education: "9 years of school" }) as unknown as PersonaCustomer;
    expect(whoLine(c("unknown"))).toBe("66, retired, marital status unknown, 9 years of school");
    expect(whoLine(c("married"))).toBe("66, retired, married, 9 years of school");
  });
});
