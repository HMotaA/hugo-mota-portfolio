// Plain words for the recorded answers (M10, proposal D), on the committed data/mesa.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import type { Desk } from "../src/data/types";
import { sourceDetail } from "../src/desk/DeskTickets";
import { PLAIN_PHRASES, plainQuery, plainSection, plainText, SECTION_WORDS, TABLE_WORDS } from "../src/desk/plainWords";

const raw = readFileSync(resolve(process.cwd(), "public/data/mesa.json"), "utf8");
const desk = JSON.parse(raw) as Desk;
const texts = desk.respuestas.flatMap((a) => [
  a.question,
  a.answer_short,
  a.closest_honest_answer ?? "",
  ...a.claims.map((c) => c.text),
]);
const numbers = (s: string) => s.replace(/\b[a-z0-9]+_[a-z_]+\b/g, "").match(/\d[\d.,]*/g) ?? [];
// A query, a snake_case field name, or the scan's Spanish check status.
const RAW = /\bSELECT\b|\b\w+_\w+\b|\bverificado\b|\bmunicipios\b/;

describe("plain words", () => {
  it("leave no query, field name or Spanish status in any question, answer, claim or source", () => {
    expect(texts.filter((t) => RAW.test(t)).length).toBeGreaterThan(0);
    expect(texts.map(plainText).filter((t) => RAW.test(t))).toEqual([]);
    expect(desk.respuestas.flatMap((a) => a.citations.map(sourceDetail)).filter((t) => RAW.test(t))).toEqual([]);
  });

  it("change no number, and nothing at all in a text without field names", () => {
    for (const t of texts) {
      expect(numbers(plainText(t))).toEqual(numbers(t));
      if (!RAW.test(t)) expect(plainText(t)).toBe(t);
    }
  });

  it("use every entry: each phrase and table is in the data", () => {
    for (const [from] of PLAIN_PHRASES) expect(raw).toContain(from);
    for (const table of Object.keys(TABLE_WORDS)) expect(raw).toContain(table);
  });

  it("name every cited section as its document does, and never print an unknown id", () => {
    const cited = desk.respuestas.flatMap((a) => a.citations).filter((c) => c.kind === "doc_section");
    expect(new Set(cited.map((c) => c.locator))).toEqual(new Set(Object.keys(SECTION_WORDS)));
    for (const c of cited) {
      const headings = readFileSync(resolve(process.cwd(), "..", c.source), "utf8").match(/^#+ .+$/gm) ?? [];
      const titles = headings.map((h) => h.replace(/^#+ /, ""));
      const title = titles.find((t) => t.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") === c.locator);
      const [, number, name] = /^section (\d+), \u201c(.+)\u201d$/.exec(sourceDetail(c)) ?? [];
      expect(title?.startsWith(`${number}. ${name}`), `${c.locator} is "${title}"`).toBe(true);
    }
    expect(plainSection("9-new-section-id")).toBe("a section of this document");
  });

  it("read as sentences", () => {
    const scan = desk.respuestas.find((a) => a.qid === "q012");
    expect(plainText(scan?.question ?? "")).toBe(
      "What does the printed 2002 census report say for households that own their dwelling in Sibinal, San Marcos (table B1)?",
    );
    expect(plainText(scan?.answer_short ?? "")).toBe(
      "For Sibinal, San Marcos, the printed 2002 census report's table B1 records 1771 households that own their " +
        "dwelling, out of 1798 total households.",
    );
    expect(plainText(scan?.claims[1]?.text ?? "")).toBe(
      "The same table B1 for Sibinal gives a household total of 1798, so the owned cell of 1771 sits within that " +
        "household total; the other tenure cells are given or lent 22, rented 5 and other 0.",
    );
    // The two meanings a wrong word could turn round (review of 2026-12-28): owned, not rented; unskilled, not skilled.
    expect(plainText(scan?.claims[0]?.text ?? "")).toBe(
      "In table B1 for Sibinal, San Marcos (municipality code 1208), the accepted cell for owned dwellings is 1771, on " +
        "page 167 of the printed report, verified as the sum of municipalities equaling the department.",
    );
    const work = desk.respuestas.find((a) => a.qid === "q026");
    expect(plainText(work?.question ?? "")).toBe(
      "What does the printed 2002 census report say for workers in unskilled occupations in Santa Cruz Verapaz, Alta " +
        "Verapaz (table A9)?",
    );
    expect(plainText(work?.answer_short ?? "")).toBe(
      "Table A9 of the printed 2002 census report gives 3287 for workers in unskilled occupations in Santa Cruz " +
        "Verapaz, Alta Verapaz.",
    );
    expect(plainText(work?.claims[0]?.text ?? "")).toBe(
      "The accepted cell for unskilled occupations in table A9 for Santa Cruz Verapaz (municipality code 1602, " +
        "department of Alta Verapaz) is 3287, on page 136 of the printed report, with the status 'verified: the " +
        "municipalities add up to the department'.",
    );
  });

  it("keep the one filter a recorded sum had: only women were counted", () => {
    const sum = desk.respuestas.find((a) => a.qid === "q038")?.citations[1];
    expect(sum?.locator).toContain("sexo = 'mujer'");
    expect(sum && sourceDetail(sum)).toBe("calculated from: listed emigrants by sex and age, women only");
  });

  it("name the tables a query read, once each, and never print an unknown name", () => {
    expect(plainQuery("SELECT * FROM emigrantes_sexo_edad")).toBe("read from: listed emigrants by sex and age");
    expect(plainQuery("SELECT ROUND(100.0*si/n, 2) FROM remesas_municipio r JOIN remesas_municipio s")).toBe(
      "calculated from: remittances by municipality",
    );
    expect(plainQuery("SELECT x FROM new_table")).toBe("read from: another published table");
    expect(plainQuery("PRAGMA x")).toBe("a query on the published tables");
  });
});
