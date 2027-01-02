// Tests for site/src/findings/FindingsList.tsx (M8, B-105): the six findings and the table, on data/hallazgos.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Findings } from "../src/data/types";
import { FindingsList } from "../src/findings/FindingsList";
import { DOCS, part4Lines, urbanPeopleLine } from "../src/findings/words";

const data = JSON.parse(readFileSync(resolve(process.cwd(), "public/data/hallazgos.json"), "utf8")) as Findings;

afterEach(() => cleanup());

describe("FindingsList", () => {
  it("renders six findings in story order, each with its lines and its source", () => {
    const { container } = render(<FindingsList data={data} />);
    expect(container.firstElementChild?.className).toBe("findings-list");
    const articles = [...container.querySelectorAll("article.finding")];
    expect(articles.map((a) => a.querySelector("h3")?.textContent)).toEqual([
      "No stable types of municipality",
      "Urban share: the firmest link, still only suggestive",
      "None of the main models predicted detectably better than earlier emigration",
      "Who left, year by year",
      "The money home",
      "Reading the printed tables of the 2002 census report",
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
    expect(articles[1]?.querySelector(":scope > p")?.textContent).toBe(
      "More urban municipalities had less emigration. This is only suggestive: part of it rests on one of the 18 departments, and it is an association, not a cause.",
    );
    expect(articles[2]?.querySelectorAll(":scope > p")[3]?.textContent).toBe(
      "The department's own 1992–2002 emigration did not itself detectably beat one national rate: 0.56 points better, 95% interval −0.02 to 1.11.",
    );
    expect(articles[2]?.querySelectorAll(":scope > p")[4]?.textContent).toBe(
      "A municipality's own record of 2002–2007 does better than its department's of 1992–2002: 2.04 points of error against 3.45 (exploratory, computed after). It comes from the same 2018 census, so it is not a forecast, and uneven reporting could explain part of the gain: roughly a fifth, if reporting is as uneven as the census suggests.",
    );
    expect(articles[2]?.querySelectorAll(":scope > p")[5]?.textContent).toBe(
      "The finding that no model did detectably better is fragile: without one of the 18 departments, gradient boosting, refitted, gains 0.73 points (0.1 to 1.2) and passes the rule. That shows too little data, not a winner (exploratory, computed after). Gradient boosting adds up many small decision trees.",
    );
    expect(articles[2]?.querySelectorAll(":scope > p")[6]?.textContent).toBe(
      "With all 18 departments, no later model built on the same 2002 conditions passed the 0.5-point rule for this outcome (the best gained about 0.5, with an interval that includes zero); one passes when either of two departments is left out (exploratory, computed after).",
    );
    expect(articles[2]?.querySelectorAll(":scope > p")[7]?.textContent).toBe(
      "The 4 test departments, opened once afterwards, question this finding, but only weakly. There gradient boosting did better by 0.79 points, over the 0.5 set in advance. By chance alone some model would pass in 30% to 63% of groups of 4 (computed after), so this names no winner.",
    );
    expect(articles[2]?.querySelectorAll(":scope > p")[8]?.textContent).toBe(
      "With a municipality's own record known, the 2002 conditions do add: over the 18 departments, a model with both does 0.64 points better than the record alone (0.35 to 0.94), over the bar set in advance. It is still not a forecast, and reporting that is uneven along those conditions could look the same (exploratory, computed after).",
    );
    expect([...(articles[3]?.querySelectorAll(":scope > p:not(.finding-source)") ?? [])].map((p) => p.textContent)).toEqual(part4Lines(data.parte4));
  });

  it("puts the four associations in a table with a verdict per check, then the every-check line", () => {
    render(<FindingsList data={data} />);
    const table = screen.getByRole("table", { name: "The four associations, per standard deviation of each condition: 58.8 km for the border distance, 26.7 points for urban share. Within a department both usually differ by less. The intervals assume the same association in every department; where it differs they are too narrow." });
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
        "holds one way of the two",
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
    const heads = [...document.querySelectorAll(".findings-table thead th")].map((h) => h.textContent);
    expect(heads).toHaveLength(5);
    for (const row of rows) {
      // on a phone each number stands under its own column's words, taken from this attribute
      expect([...row.querySelectorAll("td")].map((c) => c.getAttribute("data-label"))).toEqual(heads.slice(1));
    }
    expect(rows.map((r) => r.firstElementChild?.tagName)).toEqual(["TH", "TH", "TH", "TH"]);
    expect(document.querySelector(".findings-verdict")?.textContent).toBe(
      "Only urban share passes this table's checks; it fails the stricter one below.",
    );
    expect(document.querySelector(".findings-verdict + p")?.textContent).toBe(
      "A later check, not in this table, is stricter: when each department is left out in turn, all four intervals widen and none passes the correction for many tests. Allowing for alike neighbours in the intervals too, no condition passes the correction for 12 tests (exploratory, computed after).",
    );
    const after = [...document.querySelectorAll(".findings-verdict ~ p:not(.finding-source)")].map((p) => p.textContent?.replace(/\s+/g, " "));
    expect(after.slice(1)).toEqual([
      "In the table's model, 20 points more urban goes with about 20% lower odds. If the association may differ by department, 20 points more urban goes with about 15% lower odds (1% to 27%). Even that assumes that town and country report emigrants equally: if 20 points more urban meant 1% fewer recorded, the interval would reach “no association”. Two rough outside sources suggest 3% to 8% (exploratory, computed after).",
      "No row is adjusted for a municipality's own past. With its 2002–2007 record held fixed, urban share keeps its association (20 points more urban: 13% lower odds, 8% to 17%), the association with border distance is about half as strong on the log scale (odds ratio 0.769 instead of 0.596 per standard deviation) and the one with education changes sign (exploratory, from the same 2018 census).",
      urbanPeopleLine(data.parte4),
    ]);
  });
});
