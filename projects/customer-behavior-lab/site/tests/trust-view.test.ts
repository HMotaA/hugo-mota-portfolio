/** B-063: chapter 6's loader and pure helpers (M6 plan v3). */
import { describe, expect, test } from "vitest";
import evidenceJson from "../public/data/v1/evidence.json";
import {
  bigErrorsClause, cellRows, combinedLine, e1Lines, markPath, pct, pct1, points, ruleLines, secondLookLine, xAt,
} from "../src/chapters/trustView";
import { loadEvidence } from "../src/data/evidenceData";
import type { EvidenceDoc } from "../src/data/schema-types";

const doc = evidenceJson as unknown as EvidenceDoc;

describe("the helpers", () => {
  test("numbers in words", () => {
    expect(pct(0.4528)).toBe("45%");
    expect(pct1(0.0913)).toBe("9.1%");
    expect(points(-0.0686)).toBe("−6.9 points");
    expect(points(0.0002)).toBe("+0.0 points");
    expect(xAt(0.5, 200, 400)).toBe(400);
    expect(xAt(1.4, 200, 400)).toBe(600);
    expect(markPath("square", 10, 10, 2)).toBe("M8,8h4v4h-4Z");
  });

  test("the four 2010 rule lines, pass or miss first, written from the numbers", () => {
    expect(ruleLines(doc).map((l) => [l.rule, l.passes, l.text])).toEqual([
      ["Level", true, "Close enough: the algorithm predicted 45% against the real 52% (−6.9 points; range −8.9 points to −4.9 points). With the types: close enough (45%). The ten types alone: missed (26%)."],
      ["Ranking", false, "Missed the 0.70 bar: 0.689 (with the types, 0.690). 0.5 is a coin toss; 1 is perfect."],
      ["Type order", false, "Missed the 0.8 bar for the order of the types (0.19). Its middle error per type was 2.4 points (under the 10-point bar), but 2 of 8 types were off by more than 10 points (up to 12.1 points)."],
      ["Closest overall", null, "The algorithm with the types, with no measurable difference from the algorithm alone."],
    ]);
  });

  test("the large type errors the median hides", () => {
    expect(bigErrorsClause([0.121, 0.118, 0.077, 0.02])).toBe(", but 2 of 4 types were off by more than 10 points (up to 12.1 points)");
    expect(bigErrorsClause([0.05, 0.02])).toBe("");
  });

  test("E1's three lines", () => {
    expect(e1Lines(doc.e1).map((l) => [l.rule, l.passes, l.text])).toEqual([
      ["Ranking", true, "Reached the 0.70 bar: 0.725 (range 0.702 to 0.747)."],
      ["Level", true, "Within 2 points: predicted 9.1% against the real 9.1%."],
      ["Calibration", true, "Every tenth of customers within 5 points of its prediction."],
    ]);
  });

  test("the AI table, the second-look line and the combined score, from the data", () => {
    expect(cellRows(doc.ai_layer.cells)).toEqual([
      { called: "Likely", happened: "Said no", n: 169, disagreed: "120 doubted it" },
      { called: "Unlikely", happened: "Said yes", n: 565, disagreed: "80 leaned yes" },
      { called: "Likely", happened: "Said yes", n: 508, disagreed: "395 doubted it" },
      { called: "Unlikely", happened: "Said no", n: 816, disagreed: "131 leaned yes" },
    ]);
    expect(secondLookLine(doc.ai_layer.cells)).toBe(
      "Cases worth a second look. 120 of the 169 customers the algorithm wrongly called likely had a persona with a doubt and a reason; 80 of the 565 it wrongly called unlikely had a persona leaning yes.",
    );
    expect(combinedLine(doc.ai_layer.combined)).toBe(
      "Before 2010 was opened, the locked rules also scored the algorithm adjusted by the personas: it predicted 38% against the real 52%.",
    );
  });

  test("the loader refuses another contract or a wrong shape", async () => {
    await expect(loadEvidence("/d", async () => ({ ...doc, contract: "x" }))).rejects.toThrow(/contract/);
    await expect(loadEvidence("/d", async () => ({ ...doc, e8: { ...doc.e8, systems: [] } }))).rejects.toThrow("0 systems, expected 3");
    await expect(loadEvidence("/d", async () => ({ ...doc, ai_layer: { ...doc.ai_layer, cells: [] } }))).rejects.toThrow("0 cells, expected 4");
  });
});
