// Tests for site/src/findings/words.ts, part 2 (M8, B-104): the sentence of each finding, on data/hallazgos.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import type { Findings } from "../src/data/types";
import { part4Line, predictionLines, readerLines, remittanceLine, typesLines } from "../src/findings/words";

const data = JSON.parse(readFileSync(resolve(process.cwd(), "public/data/hallazgos.json"), "utf8")) as Findings;

describe("finding lines", () => {
  it("states the types by share, what sets them apart, and their grade", () => {
    expect(typesLines(data.tipos)).toEqual([
      "The 266 development municipalities fall into 2 types by their 2002 conditions. Households with someone who left in 2008–2018: type 2 (108 municipalities): 6.03%, 95% interval 4.79% to 7.55%; type 1 (158 municipalities): 2.87%, 95% interval 2.37% to 3.55%.",
      "Type 2 differs from type 1 most in Mayan-language share (+1.15 against −0.786 standard deviations), Maya share (+1.05 against −0.717 standard deviations), household size (+0.726 against −0.496 standard deviations).",
      "Unstable by the pre-registered rule: a finer split fits better but does not reproduce, so read the two types as a rough split.",
    ]);
    expect(typesLines({ ...data.tipos, estable: true })[2]).toBe("Stable by the pre-registered rule.");
  });

  it("states the prediction verdict from the flag and names the best model", () => {
    expect(predictionLines(data.prediccion)).toEqual([
      "None of the 5 models beat the baseline that uses only earlier emigration.",
      "The best, the Gaussian process with earlier emigration as its linear mean (e), had an estimated gain in mean absolute error of +0.316 percentage points (95% interval −0.135 to +0.716); the rule needed at least 0.5 with the interval above zero.",
    ]);
    expect(predictionLines({ ...data.prediccion, supera: true })[0]).toBe(
      "At least one of the 5 models beat the baseline that uses only earlier emigration.",
    );
  });

  it("states the Part 4 rate with the wording rule", () => {
    expect(part4Line(data.parte4)).toBe(
      "People in the 18 development departments in 2008–2017 left at about 0.16% a year, and were still abroad in 2018: 126,202 departures in 78,047,224 person-years. The yearly rates by trait, in the linked document, come from a logistic regression, the only model of the bake-off inside its calibration limits.",
    );
  });

  it("states the remittance share over the households that answered", () => {
    expect(remittanceLine(data.remesas)).toBe(
      "8.49% of households reported receiving remittances in 2018: 278,057 of the 3,275,931 that answered. Municipal shares pass the publication rule in 325 of 331 municipalities. Measured in 2018, so this is described, never used as an input.",
    );
  });

  it("states each reader's error and whether any meets the bar", () => {
    expect(readerLines(data.lectores)).toEqual([
      "Two AI readers read the scanned 2002 report cell by cell. Qwen misread 64 of 2,315 cells (2.76%, upper bound 4.05%); Claude (reading blind) misread 51 of 2,351 cells (2.17%, upper bound 3.01%).",
      "Neither meets the pre-registered bar on its own (error at most 0.5%, upper bound at most 1.0%), so a person still checks the values.",
    ]);
    const wide = data.lectores.map((r, i) => (i === 0 ? { ...r, errores: 10, superior: 0.011 } : r));
    expect(readerLines(wide)[1]).toMatch(/^Neither meets/); // a low error with an upper bound past the bar
    const edge = data.lectores.map((r, i) => (i === 0 ? { ...r, errores: 10, celdas: 2000, superior: 0.01 } : r));
    expect(readerLines(edge)[1]).toMatch(/^1 of 2 meet/); // exactly at both bars
    const good = data.lectores.map((r, i) => (i === 0 ? { ...r, errores: 10, superior: 0.009 } : r));
    expect(readerLines(good)[1]).toBe(
      "1 of 2 meet the pre-registered bar on their own (error at most 0.5%, upper bound at most 1.0%).",
    );
  });
});
