/** B-085: E6's words and helpers on chapter 7 (docs/plans/M7-B-site.md). Every sentence is filled from the data. */
import { describe, expect, test } from "vitest";
import evidenceJson from "../public/data/v1/evidence.json";
import result from "../../reports/e6/result.json";
import { exampleView, fill, rows, showsLines, signed, WORDS, xAtPoints } from "../src/chapters/e6View";
import type { EvidenceDoc } from "../src/data/schema-types";

const e6 = (evidenceJson as unknown as EvidenceDoc).e6;

describe("fill and signed", () => {
  test("fill replaces known names and leaves unknown ones", () => {
    expect(fill("{a} and {b}", { a: 1 })).toBe("1 and {b}");
    expect(fill("{bar}-point bar", { bar: 10 })).toBe("10-point bar");
    expect(fill("no names", {})).toBe("no names");
  });

  test("signed: one decimal, plus for positives, a true minus for negatives, no sign on zero", () => {
    expect(signed(27.1)).toBe("+27.1");
    expect(signed(-3.3)).toBe("−3.3");
    expect(signed(0)).toBe("0.0");
    expect(signed(-0.04)).toBe("0.0");
    expect(signed(52.1)).toBe("+52.1");
    expect(signed(6.25)).toBe("+6.3");
  });
});

describe("xAtPoints", () => {
  test("maps -40..60 points onto the plot and clamps outside it", () => {
    expect(xAtPoints(-40, 100, 300)).toBe(100);
    expect(xAtPoints(60, 100, 300)).toBe(400);
    expect(xAtPoints(0, 100, 300)).toBe(220);
    expect(xAtPoints(10, 0, 100)).toBe(50);
    expect(xAtPoints(-99, 100, 300)).toBe(100);
    expect(xAtPoints(99, 100, 300)).toBe(400);
  });
});

describe("rows", () => {
  test("the control first, then the eight comparisons in the file's order", () => {
    const list = rows(e6);
    expect(list).toHaveLength(9);
    expect(list.map((r) => r.verdict)).toEqual(["control", "none", "none", "none", "none", "none", "shift", "none", "none"]);
    expect(list.map((r) => r.name)).toEqual([
      "Re-ask, same card", "Age: to 30", "Age: to 60", "Marital: married to single", "Marital: divorced to single",
      "Marital: divorced to married", "Marital: single to married", "Marital: married to divorced",
      "Marital: single to divorced"]);
    expect(list.map((r) => r.key)[0]).toBe("control");
  });

  test("every row's numbers equal result.json", () => {
    const source = result.comparisons as Record<string, { customers: number; difference_points: number; range_points: number[] }>;
    for (const r of rows(e6)) {
      const s = source[r.key === "control" ? "re-ask (control)" : r.key];
      expect([r.n, r.difference, r.lo, r.hi]).toEqual([s?.customers, s?.difference_points, s?.range_points[0], s?.range_points[1]]);
    }
  });
});

describe("showsLines", () => {
  const lines = showsLines(e6);

  test("four lines: age, the one shift, the other marital directions, the themes", () => {
    expect(lines).toHaveLength(4);
  });

  test("age: no shift at the 10-point bar, with the widest range end (15.6)", () => {
    expect(lines[0]).toBe(
      "Age: no shift detected at the pre-registered 10-point bar, in either direction. The ranges still allow shifts of up to 15.6 points, so smaller age effects aren't ruled out.");
  });

  test("single to married: shift, n=8, its range, and the 34% chance of a false hit beside it", () => {
    expect(lines[1]).toBe(
      "Marital, single to married: shift, on 8 customers (+27.1 points, range +8.3 to +52.1). 8 comparisons were tested with no correction, so if nothing really shifted, the chance of at least one false hit is about 34% (descriptive, computed after). A repeat on more single customers would tell.");
  });

  test("the other five marital directions, with the smallest detectable shifts (10.3 to 31.3)", () => {
    expect(lines[2]).toBe(
      "The other 5 marital directions: no shift detected at the bar. The smallest shift each could have detected was 10.3 to 31.3 points, so smaller shifts aren't ruled out.");
  });

  test("themes: none moved; the check passed at exactly 34 of 40", () => {
    expect(lines[3]).toBe(
      "Reasons for saying no: no theme's share moved 10 points or more. The sorting into themes passed its hand check at exactly 34 of 40, the bar itself, with no margin.");
  });

  test("a theme that moved is named instead (planted)", () => {
    const moved = showsLines({ ...e6, themes_moved: ["lock_in", "cash_timing"] });
    expect(moved[3]).toBe("Reasons for saying no: these themes moved 10 points or more: lock_in, cash_timing.");
  });

  test("no shift anywhere (planted): no shift line, six other directions", () => {
    const none = showsLines({ ...e6, comparisons: e6.comparisons.map((c) => ({ ...c, shift: false })) });
    expect(none).toHaveLength(3);
    expect(none[1]).toContain("The other 6 marital directions");
    expect(none[1]).toContain("10.3 to 31.3 points");
  });
});

describe("exampleView", () => {
  test("the two pre-registered pairs: what changed, the moment, Yes or No, the thoughts", () => {
    const [a, b] = e6.examples.map(exampleView);
    expect(a).toEqual({
      change: "Age set to 30", moment: "moment 1 of 3",
      before: { answer: "Yes", thought: result.examples[0]?.baseline.thought },
      after: { answer: "No", thought: result.examples[0]?.variant.thought },
    });
    expect(b?.change).toBe("Marital status set to single");
    expect(b?.moment).toBe("moment 2 of 3");
    expect([b?.before.answer, b?.after.answer]).toEqual(["No", "Yes"]);
  });

  test("an unknown arm falls back to its id", () => {
    const [first] = e6.examples;
    if (!first) throw new Error("no example");
    expect(exampleView({ ...first, arm: "re-ask" }).change).toBe("re-ask");
    expect(WORDS.arm["age-60"]).toBe("Age set to 60");
  });
});
