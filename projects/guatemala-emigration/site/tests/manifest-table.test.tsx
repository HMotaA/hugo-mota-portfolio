// Tests for site/src/manifest/ManifestTable.tsx (M8, B-097), on the committed data/manifiesto.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Manifest } from "../src/data/types";
import {
  AGE_WORDS,
  bandWords,
  formatRatio,
  groupLabel,
  HIDDEN,
  largestGroupLine,
  ManifestTable,
  PERIOD_WORDS,
  SizeWarning,
} from "../src/manifest/ManifestTable";

const manifest = JSON.parse(readFileSync(resolve(process.cwd(), "public/data/manifiesto.json"), "utf8")) as Manifest;

afterEach(() => cleanup());

describe("words", () => {
  it("names each group by sex and age at leaving", () => {
    expect(groupLabel({ sexo: "hombre", edad: "18-29", conteos: [] })).toBe("Men, 18 to 29 at leaving");
    expect(groupLabel({ sexo: "mujer", edad: "<15", conteos: [] })).toBe("Women, under 15 at leaving");
    expect(groupLabel({ sexo: "mujer", edad: "45+", conteos: [] })).toBe("Women, 45 and over at leaving");
    expect(groupLabel({ sexo: "hombre", edad: "60-64", conteos: [] })).toBe("Men, 60-64 at leaving");
    expect(Object.keys(AGE_WORDS)).toEqual(["<15", "15-17", "18-29", "30-44", "45+"]);
    expect(PERIOD_WORDS).toEqual({
      "2008-2012": "Left 2008 to 2012",
      "2013-2018": "Left 2013 to 2018",
      no_declarado: "Year not declared",
    });
  });

  it("writes size bands and odds ratios in words", () => {
    expect(bandWords("3-4")).toBe("3 to 4 members");
    expect(bandWords("5-6")).toBe("5 to 6 members");
    expect(bandWords("7+")).toBe("7 or more members");
    expect(formatRatio([7.34, 7.11, 7.59])).toBe("7.34 (7.11 to 7.59)");
    expect(formatRatio([0.65, 0.639, 0.66])).toBe("0.65 (0.639 to 0.66)");
  });
});

describe("largestGroupLine", () => {
  it("names the largest group over the declared years, from the committed data", () => {
    expect(largestGroupLine(manifest)).toBe(
      "Men, 18 to 29 at leaving are the largest group: 57,728 of the 150,278 people whom households listed as having left in 2008 to 2018 " +
        "and still being abroad in 2018, in the 18 departments shown.",
    );
  });

  it("says when a hidden count is missing from the total, and ignores the undeclared column", () => {
    const m: Manifest = {
      ...manifest,
      grupos: [
        { sexo: "mujer", edad: "30-44", conteos: [null, 50, 900] },
        { sexo: "hombre", edad: "45+", conteos: [20, 40, 10] },
      ],
    };
    expect(largestGroupLine(m)).toBe(
      "Men, 45 and over at leaving are the largest group: 60 of the 110 people whom households listed as having left in 2008 to 2018 and " +
        "still being abroad in 2018, in the 18 departments shown. Counts that are too few to publish are left out, so the total is too low.",
    );
    const onlyUndeclared = { ...m, grupos: [{ sexo: "hombre" as const, edad: "45+", conteos: [20, 40, null] }] };
    expect(largestGroupLine(onlyUndeclared)).not.toContain("too few to publish");
  });

  it("adds the declared periods by name, wherever the file puts the undeclared column", () => {
    const m: Manifest = {
      ...manifest,
      periodos: ["no_declarado", "2008-2012", "2013-2018"],
      grupos: [
        { sexo: "mujer", edad: "30-44", conteos: [900, 10, 50] },
        { sexo: "hombre", edad: "45+", conteos: [10, 20, 60] },
      ],
    };
    expect(largestGroupLine(m)).toContain("Men, 45 and over at leaving are the largest group: 80 of the 140 people");
  });
});

describe("ManifestTable", () => {
  it("is a captioned table that names its coverage and the left-out test departments", () => {
    render(<ManifestTable manifest={manifest} />);
    const table = screen.getByRole("table", {
      name: "People whom households listed as having left in 2008 to 2018 and still being abroad, plus those with no declared year, by sex and age at leaving (18 departments used to build the models; the 4 kept apart to test them are left out)",
    });
    expect(table.className).toBe("manifest");
    expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual([
      "Group",
      "Left 2008 to 2012",
      "Left 2013 to 2018",
      "Year not declared",
    ]);
  });

  it("prints one row per group in file order with every count from the file", () => {
    const { container } = render(<ManifestTable manifest={manifest} />);
    const rows = [...container.querySelectorAll("tbody tr")];
    expect(rows).toHaveLength(10);
    expect(rows.every((r) => r.className === "manifest-row")).toBe(true);
    expect([...(rows[2]?.children ?? [])].map((c) => c.textContent)).toEqual([
      "Men, 18 to 29 at leaving",
      "15,637",
      "42,091",
      "3,146",
    ]);
    expect([...(rows[9]?.children ?? [])].map((c) => c.textContent)).toEqual([
      "Women, 45 and over at leaving",
      "513",
      "1,221",
      "422",
    ]);
    manifest.grupos.forEach((g, i) => {
      expect(rows[i]?.querySelector("th")?.textContent).toBe(groupLabel(g));
    });
  });

  it("writes a hidden count in words", () => {
    const m: Manifest = { ...manifest, grupos: [{ sexo: "mujer", edad: "<15", conteos: [null, 3069, 394] }] };
    const { container } = render(<ManifestTable manifest={m} />);
    expect([...container.querySelectorAll("tbody td")].map((c) => c.textContent)).toEqual([HIDDEN, "3,069", "394"]);
    expect(HIDDEN).toBe("too few to publish");
  });
});

describe("SizeWarning", () => {
  it("states the reversal and shows both counts side by side for each band", () => {
    const { container } = render(<SizeWarning rows={manifest.tamano} />);
    expect(container.firstElementChild?.className).toBe("size-warning");
    expect(container.querySelector("p")?.textContent).toBe(
      "Household size points both ways. The answer depends on how households are counted. With each emigrant " +
        "put back in their 2018 household, larger households show higher odds that someone left in 2008 to 2018. With " +
        "only the people there in 2018, they show lower odds. The truth may lie outside both counts, so the study draws no conclusion from household size.",
    );
    const table = screen.getByRole("table", {
      name: "Odds of leaving in 2008 to 2018, ages 10 to 59, against households of 1 to 2 members (95% intervals, too narrow: they assume the same association in every department)",
    });
    expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual([
      "Household size",
      "Emigrants counted back",
      "Only who was there in 2018",
    ]);
    const rows = [...table.querySelectorAll("tbody tr")].map((r) => [...r.children].map((c) => c.textContent));
    expect(rows).toEqual([
      ["3 to 4 members", "4.57 (4.42 to 4.72)", "0.639 (0.628 to 0.65)"],
      ["5 to 6 members", "7.34 (7.11 to 7.59)", "0.429 (0.421 to 0.437)"],
      ["7 or more members", "7.24 (6.99 to 7.48)", "0.151 (0.147 to 0.154)"],
    ]);
  });
});
