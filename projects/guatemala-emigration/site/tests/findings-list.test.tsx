// Tests for site/src/findings/FindingsList.tsx (M8, B-105): the six findings and the table, on data/hallazgos.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Findings } from "../src/data/types";
import { FindingsList } from "../src/findings/FindingsList";
import { DOCS, part4Line, urbanPeopleLine } from "../src/findings/words";

const data = JSON.parse(readFileSync(resolve(process.cwd(), "public/data/hallazgos.json"), "utf8")) as Findings;

afterEach(() => cleanup());

describe("FindingsList", () => {
  it("renders six findings in story order, each with its lines and its source", () => {
    const { container } = render(<FindingsList data={data} />);
    expect(container.firstElementChild?.className).toBe("findings-list");
    const articles = [...container.querySelectorAll("article.finding")];
    expect(articles.map((a) => a.querySelector("h3")?.textContent)).toEqual([
      "No stable types of municipality",
      "Four suggestive associations",
      "No model beat the department's earlier emigration",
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
        "results-part3-municipios.md",
        "results-extraction.md",
      ].map((d) => `${DOCS}/${d}`),
    );
    expect(articles[0]?.querySelectorAll(":scope > p:not(.finding-source)")).toHaveLength(3);
    expect(articles[2]?.querySelectorAll(":scope > p")[3]?.textContent).toBe(
      "Earlier emigration itself did not detectably beat one national rate: 0.56 points better, 95% interval −0.02 to 1.11.",
    );
    expect(articles[2]?.querySelectorAll(":scope > p")[4]?.textContent).toBe(
      "A municipality's own record of 2002–2007 does better: 2.04 points of error against 3.45 (exploratory, computed after). It comes from the same 2018 census, so it is not a forecast, and uneven reporting could explain part of the gain, roughly a fifth at the unevenness the census suggests.",
    );
    expect(articles[2]?.querySelectorAll(":scope > p")[5]?.textContent).toBe(
      "It is fragile: without one of the 18 departments, gradient boosting, refitted, gains 0.73 points (0.1 to 1.2) and passes the rule. That shows too little data, not a winner (exploratory, computed after).",
    );
    expect(articles[2]?.querySelectorAll(":scope > p")[6]?.textContent).toBe(
      "The 4 test departments, opened once afterwards and not a clean holdout, question this finding.",
    );
    expect(articles[3]?.querySelector("p")?.textContent).toBe(part4Line(data.parte4));
  });

  it("puts the four associations in a table with a verdict per check, then the every-check line", () => {
    render(<FindingsList data={data} />);
    const table = screen.getByRole("table", { name: "The four associations, per standard deviation of each condition: 58.8 km for the border distance, 26.7 points for urban share. Within a department both usually differ by less." });
    const rows = within(table).getAllByRole("row").slice(1);
    expect(rows.map((r) => [...r.children].map((c) => c.textContent))).toEqual([
      ["Urban share, within departments", "0.746 (0.649 to 0.858)", "holds", "holds", "none of 200 simulations changed an input"],
      [
        "Earlier emigration 1992–2002, between the 18 departments",
        "2.05 (1.38 to 3.05)",
        "holds",
        "loses its signal",
        "not tested: its table was left out",
      ],
      [
        "Education, within departments",
        "1.25 (1.05 to 1.49)",
        "does not hold",
        "holds on one of two graphs",
        "none of 200 simulations changed an input",
      ],
      [
        "Distance to the Mexican border, within departments",
        "0.596 (0.392 to 0.907)",
        "does not hold",
        "loses its signal",
        "none of 200 simulations changed an input",
      ],
    ]);
    expect(rows.map((r) => r.firstElementChild?.tagName)).toEqual(["TH", "TH", "TH", "TH"]);
    expect(document.querySelector(".findings-verdict")?.textContent).toBe(
      "Only urban share passes this table's checks; it fails the stricter one below.",
    );
    expect(document.querySelector(".findings-verdict + p")?.textContent).toBe(
      "A later check, not in this table, is stricter: when each department is left out in turn, all four intervals widen and none survives Holm. So urban share is the firmest of the four, but only suggestive, and part of it rests on one of the 18 departments.",
    );
    expect(document.querySelector(".findings-verdict + p + p")?.textContent).toBe(urbanPeopleLine(data.parte4));
  });
});
