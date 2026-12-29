// Tests for site/src/findings/words.ts, part 1 (M8, B-103): number words and what holds, on data/hallazgos.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import type { Findings, FindingHolds } from "../src/data/types";
import {
  BETTER_SPLIT,
  everyCheckLine,
  graphsHeld,
  holdsEverywhere,
  oddsWords,
  pct,
  readingWords,
  signed,
  spatialWords,
  storedPct,
} from "../src/findings/words";

const data = JSON.parse(readFileSync(resolve(process.cwd(), "public/data/hallazgos.json"), "utf8")) as Findings;
const row = (termino: string): FindingHolds => {
  const r = data.se_sostiene.find((x) => x.termino === termino);
  if (!r) throw new Error(`no row ${termino}`);
  return r;
};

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

describe("what the documents say", () => {
  const doc = (name: string) => readFileSync(resolve(process.cwd(), "../docs", name), "utf8").replace(/\s+/g, " ");

  it("no simulation changed an input, so none refitted a model", () => {
    expect(doc("results-error-budget.md")).toContain("| Draws that change a model input (refitted) | reported | 0 of 200 |");
  });

  it("the better-fitting split has these sizes and returns less often than the published one", () => {
    expect(doc("results-part3-municipios.md")).toContain(`with ${BETTER_SPLIT.join(" and ")} municipalities`);
    expect(doc("results-part3-municipios.md")).toContain("returns in resamples even less often (median 0.28");
  });
});

it("the figures typed in the prediction finding are those of the results page", () => {
  const page = readFileSync(resolve(process.cwd(), "../docs/results-prediction.md"), "utf8");
  expect(page).toContain("| (a) national mean | 4.00 | 3.39 | −0.56 (−1.11 to +0.02) |");
  expect(page).toContain("| (b) department's 1992–2002 rate | 3.45 |");
  expect(page).toContain("| (h) the municipality's own 2002–2007 history, alone | 2.04 |");
});

describe("what holds", () => {
  it("holds under every check only below the Holm level and at or past the spatial z on both graphs", () => {
    expect(data.se_sostiene.map(holdsEverywhere)).toEqual([true, false, false, false]);
    const base = row("Urban__urbana");
    expect(holdsEverywhere({ ...base, holm: 0.05 })).toBe(false);
    expect(holdsEverywhere({ ...base, z_espacial: -1.96 })).toBe(true);
    expect(holdsEverywhere({ ...base, z_espacial: 1.95 })).toBe(false);
    expect(holdsEverywhere({ ...base, z_espacial_knn5: 1.95 })).toBe(false);
  });

  it("says on how many graphs a row holds, and which row the reading simulation did not test", () => {
    expect(data.se_sostiene.map(graphsHeld)).toEqual([2, 0, 1, 0]);
    expect(data.se_sostiene.map(spatialWords)).toEqual([
      "holds",
      "loses its signal",
      "holds on one of two graphs",
      "loses its signal",
    ]);
    expect(readingWords(row("emig_previa_1992_2002_pct"))).toBe("not tested: its table was left out");
    expect(readingWords(row("Education"))).toBe("none of 200 simulations changed an input");
    expect(readingWords({ ...row("Education"), lecturas: [199, 200] })).toBe("held in 199 of 200 simulated readings");
  });

  it("names the rows that hold, with words for none, one and several", () => {
    expect(everyCheckLine(data.se_sostiene)).toBe("Only urban share passes this table's checks; it fails the stricter one below.");
    const ok = { holm: 0.001, z_espacial: 3, z_espacial_knn5: 3 };
    expect(everyCheckLine(data.se_sostiene.map((r) => ({ ...r, holm: 0.5 })))).toBe("None of them passes this table's checks.");
    expect(everyCheckLine(data.se_sostiene.map((r) => ({ ...r, ...ok })))).toBe(
      "Urban share, Earlier emigration 1992–2002, Education, Distance to the Mexican border pass this table's checks; none passes the stricter one below.",
    );
  });
});
