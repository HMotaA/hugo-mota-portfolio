// Tests for site/src/findings/words.ts, part 2 (M8, B-104): the sentence of each finding, on data/hallazgos.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import type { Findings } from "../src/data/types";
import { part4Lines, predictionLines, readerLines, remittanceLine, typesLines, typesTitle, urbanPeopleLine } from "../src/findings/words";

const data = JSON.parse(readFileSync(resolve(process.cwd(), "public/data/hallazgos.json"), "utf8")) as Findings;

describe("finding lines", () => {
  it("states the types by share, what sets them apart, and their grade", () => {
    expect(typesLines(data.tipos)).toEqual([
      "The 266 municipalities in the 18 departments used to build the models do not fall into stable types: no number of types, by their 2002 conditions, passes the rule written before the results. A split into 2 types holds in only about half of the resamples (repeats on data drawn again). Finer splits fit better, but are less stable than the rule asks. So the 2 types are shown only as a rough split. Households with someone who left in 2008–2018: type 2 (108 municipalities): 6.03%; type 1 (158 municipalities): 2.87%. A better-fitting split, 95 and 171 municipalities, is not stable either.",
      "Type 2's share is 2.11 times type 1's. With whole departments resampled (computed after the results), the 95% interval is 0.91 to 3.61, so the data cannot rule out no gap. The types change when some departments are left out, so the size of the gap should not be read.",
      "Type 2 has more speakers of Mayan languages, more Maya people and more large households with few adults. None of these met the study's rule for an association with leaving.",
    ]);
    expect(typesLines({ ...data.tipos, estable: true })[0]).toMatch(
      /^The 266 municipalities in the 18 departments used to build the models fall into 2 types by their 2002 conditions, stable by the rule written before the results\. Households/,
    );
    const clear = { ...data.tipos, razon: { ...data.tipos.razon, ic: [1.2, 3.61] as [number, number] } };
    expect(typesLines(clear)[1]).toContain("the 95% interval is 1.2 to 3.61, so chance alone is an unlikely explanation.");
    expect(typesTitle(data.tipos)).toBe("No stable types of municipality");
    expect(typesTitle({ ...data.tipos, estable: true })).toBe("Kinds of municipality");
  });

  it("states the prediction verdict from the flag and the best gain", () => {
    expect(predictionLines(data.prediccion)).toEqual([
      "None of the 4 models, nor one national rate, predicted detectably better than the baseline, the department's 1992–2002 emigration alone.",
      "The best gained 0.32 percentage points in mean absolute error (95% interval −0.13 to +0.72); the rule needed at least 0.5 with the interval above zero.",
      "With 18 departments, a small real gain could easily be missed: depending on the model, a gain had to be at least 0.70 to 1.31 points to be found 4 times in 5 (computed after the results; the low end is optimistic). If conditions act in a straight line, simulations found a true gain of 0.5 in roughly 3 to 4 of 10. So this result does not show that 2002 conditions do not matter: it argues against a large, simple gain, not against a small one, nor against one that comes only from conditions in combination.",
    ]);
    expect(predictionLines({ ...data.prediccion, supera: true })[0]).toBe(
      "At least one of the 4 models, or one national rate, predicted detectably better than the baseline, the department's 1992–2002 emigration alone.",
    );
  });

  it("states the Part 4 rate with the wording rule", () => {
    expect(part4Lines(data.parte4)).toEqual([
      "Men aged 15 to 29 left at about 0.4% a year, as households listed them, and probably more.",
      "Among people aged 10 to 59 in the 18 departments used to build the models, about 0.16% a year left in 2008–2017 and were still abroad in 2018, as households listed them: 126,202 departures in 78,047,224 person-years (one person counted for one year). The true rate is probably higher.",
      "The yearly rates by trait, in the linked document, come from a logistic regression. Their published intervals are too narrow. In simulations they held the true rate about 68% to 82% of the time, not 95%. In a harder case, other departments like these with a few extreme places among them, they held it 43% of the time (computed after). This model was chosen because only its rates matched the observed ones within the set limits (calibration). A step in that test was later judged too noisy, so the choice does not show that the others predict worse. The step that turns scores into rates was changed after the results were seen; both versions are published.",
      "On the 4 test departments the model matched the observed rates within its limits overall, but predicted 7.6% fewer departures than observed: by 5-year age band, 12% to 19% fewer for men aged 15 to 29 and 25% to 32% fewer for women aged 15 to 24. It was scored with a fit later found faulty, and not scored again. Those departments' municipal shares had already been opened, so this is not a fully unseen test.",
    ]);
  });

  it("says how the urban share does in the model of people", () => {
    expect(urbanPeopleLine(data.parte4)).toBe(
      "In the study's later model, of people leaving year by year, urban share points the same way. That is another question on the same census, not a second confirmation. It passes the correction for many tests (p = 0.005) if the association is the same in every department, which is doubtful. If it may differ, the odds ratio per standard deviation is 0.78 (0.60 to 1.02) and it does not pass.",
    );
    expect(urbanPeopleLine({ ...data.parte4, urbana_holm: 0.051 })).toContain("It does not pass the correction for many tests (p = 0.05)");
  });

  it("states the remittance share over the households that answered", () => {
    expect(remittanceLine(data.remesas)).toBe(
      "8.49% of households reported receiving remittances regularly in 2018: 278,057 of the 3,275,931 that answered. Municipal shares pass the rule on small numbers and are published in 325 of the 331 municipalities of 2002. Measured in 2018, so this is described, never used as an input.",
    );
  });

  it("states each reader's error and whether any meets the bar", () => {
    expect(readerLines(data.lectores)).toEqual([
      "The scanned 2002 report was read mostly by a text-recognition program (OCR) and checked against its printed totals. Two AI readers were tested on a sample of its cells. Qwen misread 64 of 2,315 sampled cells from columns that already added up (2.76%, upper bound 4.05%); Claude (reading blind) misread 51 of 2,351 sampled cells from columns that already added up (2.17%, upper bound 3.01%).",
      "Neither meets the bar set before the results on its own (error at most 0.5%, upper bound at most 1.0%), so neither is used alone: the values are checked against the report's printed totals, which can't catch misreads that cancel out.",
    ]);
    const wide = data.lectores.map((r, i) => (i === 0 ? { ...r, errores: 10, superior: 0.011 } : r));
    expect(readerLines(wide)[1]).toMatch(/^Neither meets/); // a low error with an upper bound past the bar
    const edge = data.lectores.map((r, i) => (i === 0 ? { ...r, errores: 10, celdas: 2000, superior: 0.01 } : r));
    expect(readerLines(edge)[1]).toMatch(/^1 of 2 meet/); // exactly at both bars
    const good = data.lectores.map((r, i) => (i === 0 ? { ...r, errores: 10, superior: 0.009 } : r));
    expect(readerLines(good)[1]).toBe(
      "1 of 2 meet the bar set before the results on their own (error at most 0.5%, upper bound at most 1.0%).",
    );
  });
});
