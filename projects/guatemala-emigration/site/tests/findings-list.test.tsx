// Tests for site/src/findings/FindingsList.tsx (M8, B-102), on the committed data/hallazgos.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Findings, FindingHolds } from "../src/data/types";
import {
  DOCS,
  everyCheckLine,
  FindingsList,
  holdsEverywhere,
  oddsWords,
  part4Line,
  pct,
  predictionLines,
  readerLines,
  remittanceLine,
  signed,
  storedPct,
  typesLines,
} from "../src/findings/FindingsList";

const data = JSON.parse(readFileSync(resolve(process.cwd(), "public/data/hallazgos.json"), "utf8")) as Findings;
const row = (termino: string): FindingHolds => {
  const r = data.se_sostiene.find((x) => x.termino === termino);
  if (!r) throw new Error(`no row ${termino}`);
  return r;
};

afterEach(() => cleanup());

describe("number words", () => {
  it("rounds a rate from counts once, and shows a stored number with its own digits", () => {
    expect(pct(126202 / 78047224)).toBe("0.16%");
    expect(pct(64 / 2315)).toBe("2.76%");
    expect(storedPct(0.0603)).toBe("6.03%");
    expect(storedPct(0.0405)).toBe("4.05%");
    expect(storedPct(0.00987)).toBe("0.987%");
    expect(signed(-0.135)).toBe("−0.135");
    expect(signed(0.716)).toBe("+0.716");
    expect(signed(0)).toBe("+0");
  });

  it("shows the odds ratio and its stored interval, never one rebuilt from rounded log-odds", () => {
    expect(oddsWords(row("Urban__urbana"))).toBe("0.746 (0.649 to 0.858)");
    expect(oddsWords(row("emig_previa_1992_2002_pct"))).toBe("2.05 (1.38 to 3.05)");
  });
});

describe("what holds", () => {
  it("holds under every check only below the Holm level and at or past the spatial z", () => {
    expect(data.se_sostiene.map(holdsEverywhere)).toEqual([true, false, false, false]);
    const base = row("Urban__urbana");
    expect(holdsEverywhere({ ...base, holm: 0.05 })).toBe(false);
    expect(holdsEverywhere({ ...base, z_espacial: -1.96 })).toBe(true);
    expect(holdsEverywhere({ ...base, z_espacial: 1.95 })).toBe(false);
  });

  it("names the rows that hold, with words for none, one and several", () => {
    expect(everyCheckLine(data.se_sostiene)).toBe("Only urban share holds under every check.");
    const ok = { holm: 0.001, z_espacial: 3 };
    expect(everyCheckLine(data.se_sostiene.map((r) => ({ ...r, holm: 0.5 })))).toBe("None of them holds under every check.");
    expect(everyCheckLine(data.se_sostiene.map((r) => ({ ...r, ...ok })))).toBe(
      "Urban share, Earlier emigration 1992–2002, Education, Distance to the Mexican border hold under every check.",
    );
  });
});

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
      "The best, the Gaussian process with earlier emigration as its linear mean (e), cut the mean absolute error by +0.316 percentage points (95% interval −0.135 to +0.716); the rule needed at least 0.5 with the interval above zero.",
    ]);
    expect(predictionLines({ ...data.prediccion, supera: true })[0]).toBe(
      "At least one of the 5 models beat the baseline that uses only earlier emigration.",
    );
  });

  it("states the Part 4 rate with the wording rule", () => {
    expect(part4Line(data.parte4)).toBe(
      "People in the 18 development departments in 2008–2017 left at about 0.16% a year, and were still abroad in 2018: 126,202 departures in 78,047,224 person-years. The rates by trait come from a logistic regression, the only model of the bake-off inside its calibration limits.",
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
      "Neither meets the pre-registered bar on its own (error at most 0.5%, upper bound at most 1.0%): the readers help, but a person still checks.",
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

describe("FindingsList", () => {
  it("renders six findings in story order, each with its lines and its source", () => {
    const { container } = render(<FindingsList data={data} />);
    expect(container.firstElementChild?.className).toBe("findings-list");
    const articles = [...container.querySelectorAll("article.finding")];
    expect(articles.map((a) => a.querySelector("h3")?.textContent)).toEqual([
      "Two kinds of municipality",
      "What holds",
      "Earlier emigration predicts as well as any model",
      "Who left, year by year",
      "The money home",
      "Rebuilding the 2002 census",
    ]);
    expect(articles.map((a) => a.querySelector(".finding-source a")?.getAttribute("href"))).toEqual(
      [
        "results-part3-municipios.md",
        "results-part2.md",
        "results-prediction.md",
        "results-part4.md",
        "data-decisions.md",
        "results-extraction.md",
      ].map((d) => `${DOCS}/${d}`),
    );
    expect(articles[0]?.querySelectorAll(":scope > p:not(.finding-source)")).toHaveLength(3);
    expect(articles[2]?.querySelectorAll(":scope > p")[2]?.textContent).toBe(
      "The 4 test departments, opened once afterwards and not a clean holdout, question this finding.",
    );
    expect(articles[3]?.querySelector("p")?.textContent).toBe(part4Line(data.parte4));
  });

  it("puts the four associations in a table with a verdict per check, then the every-check line", () => {
    render(<FindingsList data={data} />);
    const table = screen.getByRole("table", { name: "The four associations, per standard deviation of each condition" });
    const rows = within(table).getAllByRole("row").slice(1);
    expect(rows.map((r) => [...r.children].map((c) => c.textContent))).toEqual([
      ["Urban share, within departments", "0.746 (0.649 to 0.858)", "holds", "holds", "held in 200 of 200 readings"],
      [
        "Earlier emigration 1992–2002, between the 18 departments",
        "2.05 (1.38 to 3.05)",
        "holds",
        "loses its signal",
        "held in 200 of 200 readings",
      ],
      ["Education, within departments", "1.25 (1.05 to 1.49)", "does not hold", "holds", "held in 200 of 200 readings"],
      [
        "Distance to the Mexican border, within departments",
        "0.596 (0.392 to 0.907)",
        "does not hold",
        "loses its signal",
        "held in 200 of 200 readings",
      ],
    ]);
    expect(rows.map((r) => r.firstElementChild?.tagName)).toEqual(["TH", "TH", "TH", "TH"]);
    expect(document.querySelector(".findings-verdict")?.textContent).toBe("Only urban share holds under every check.");
  });
});
