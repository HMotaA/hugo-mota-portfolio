/** B-086: E6's chart on chapter 7, and the loader's E6 check (docs/plans/M7-B-site.md). */
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test } from "vitest";
import evidenceJson from "../public/data/v1/evidence.json";
import { E6Chart, verdictWord } from "../src/chapters/E6Chart";
import { rows, WORDS, xAtPoints } from "../src/chapters/e6View";
import { loadEvidence } from "../src/data/evidenceData";
import type { EvidenceDoc } from "../src/data/schema-types";

const doc = evidenceJson as unknown as EvidenceDoc;
afterEach(cleanup);

describe("the E6 chart", () => {
  test("an image named by its title, nine rows in the rows() order", () => {
    render(<E6Chart e6={doc.e6} />);
    const chart = screen.getByRole("img", { name: WORDS.chart_title });
    const names = Array.from(chart.querySelectorAll(".row .name")).map((t) => t.textContent);
    expect(names).toEqual(rows(doc.e6).map((r) => `${r.name} (n=${r.n})`));
    expect(Array.from(chart.querySelectorAll(".row .verdict")).map((t) => t.textContent)).toEqual([
      "control (chance)", "no shift detected", "no shift detected", "no shift detected", "no shift detected",
      "no shift detected", "shift", "no shift detected", "no shift detected"]);
  });

  test("dots and ranges sit where the numbers say, on a 640-wide chart", () => {
    render(<E6Chart e6={doc.e6} />);
    const chart = screen.getByRole("img", { name: WORDS.chart_title });
    expect(chart.getAttribute("viewBox")).toBe("0 0 640 332");
    const shift = chart.querySelector(".row.shift");
    expect(Number(shift?.querySelector(".dot")?.getAttribute("cx"))).toBeCloseTo(xAtPoints(27.1, 250, 260), 6);
    expect(Number(shift?.querySelector(".range")?.getAttribute("x1"))).toBeCloseTo(xAtPoints(8.3, 250, 260), 6);
    expect(Number(shift?.querySelector(".range")?.getAttribute("x2"))).toBeCloseTo(xAtPoints(52.1, 250, 260), 6);
    const band = chart.querySelector(".band");
    expect(Number(band?.getAttribute("x"))).toBeCloseTo(xAtPoints(-10, 250, 260), 6);
    expect(Number(band?.getAttribute("width"))).toBeCloseTo(xAtPoints(10, 250, 260) - xAtPoints(-10, 250, 260), 6);
    expect(chart.querySelector(".band title")?.textContent).toBe("the 10-point bar");
  });

  test("the axis reads −40 to +60 in steps of 20 and is hidden from screen readers", () => {
    render(<E6Chart e6={doc.e6} />);
    const axis = document.querySelector(".chart.e6 .axis");
    expect(axis?.getAttribute("aria-hidden")).toBe("true");
    expect(Array.from(axis?.querySelectorAll("text") ?? []).map((t) => t.textContent)).toEqual(["−40", "−20", "0", "+20", "+40", "+60"]);
  });

  test("no colour carries meaning: no inline fill or stroke on any mark", () => {
    render(<E6Chart e6={doc.e6} />);
    for (const el of Array.from(document.querySelectorAll(".chart.e6 *"))) {
      expect(el.getAttribute("style")).toBeNull();
      expect(el.getAttribute("fill")).toBeNull();
    }
  });

  test("verdictWord", () => {
    const [control, first] = rows(doc.e6);
    expect(control && verdictWord(control)).toBe("control (chance)");
    expect(first && verdictWord(first)).toBe("no shift detected");
    expect(first && verdictWord({ ...first, verdict: "shift" })).toBe("shift");
  });
});

describe("loadEvidence checks E6", () => {
  test("a document whose E6 block lost a comparison is refused (planted)", async () => {
    const broken = { ...doc, e6: { ...doc.e6, comparisons: doc.e6.comparisons.slice(1) } };
    await expect(loadEvidence("/data/v1", async () => broken)).rejects.toThrow("7 E6 comparisons, expected 8");
    await expect(loadEvidence("/data/v1", async () => doc)).resolves.toBe(doc);
  });
});
