/** B-087: E6 on chapter 7 (docs/plans/M7-B-site.md): loading, the section, the chart, the table, the examples, error. */
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import evidenceJson from "../public/data/v1/evidence.json";
import Built from "../src/chapters/Built";
import { resetEvidenceData } from "../src/data/evidenceData";
import { showsLines, WORDS } from "../src/chapters/e6View";
import type { EvidenceDoc } from "../src/data/schema-types";

const doc = evidenceJson as unknown as EvidenceDoc;
let fail = false;
let asked: string[] = [];

beforeEach(() => {
  fail = false;
  asked = [];
  resetEvidenceData();
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    asked.push(url);
    return fail ? { ok: false, status: 500, json: async () => null } : { ok: true, status: 200, json: async () => doc };
  }));
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const page = () =>
  render(
    <MemoryRouter initialEntries={["/built"]}>
      <Built />
    </MemoryRouter>,
  );

describe("chapter 7, E6", () => {
  test("the heading shows at once, with a loading line until the data arrives; only evidence.json is fetched", async () => {
    page();
    expect(screen.getByRole("heading", { level: 2, name: WORDS.title })).toBeTruthy();
    expect(screen.getByText(WORDS.loading).getAttribute("aria-busy")).toBe("true");
    await waitFor(() => expect(screen.queryByText(WORDS.loading)).toBeNull());
    expect([...new Set(asked)]).toEqual(["/data/v1/evidence.json"]);
  });

  test("it sits after 'How it was done' and before 'Limits'", async () => {
    page();
    const subs = Array.from(document.querySelectorAll("h2")).map((h) => h.textContent);
    const at = subs.indexOf(WORDS.title);
    expect(subs[at - 1]).toBe("How it was done");
    expect(subs[at + 1]).toBe("Limits");
  });

  test("intro and bar are filled from the data: 40 customers, 660 answers, the 10-point bar", async () => {
    page();
    await screen.findByText(/^Does the persona answer differently/);
    expect(screen.getByText(/^Does the persona answer differently/).textContent).toContain("chapter 3's 40 customers");
    expect(screen.getByText(/^Does the persona answer differently/).textContent).toContain("660 answers");
    expect(screen.getByText(/^A change counts as a shift/).textContent).toContain("moves 10 points or more");
  });

  test("the chart: nine rows, one shift, a band labelled the 10-point bar, a title on every dot", async () => {
    page();
    const chart = await screen.findByRole("img", { name: WORDS.chart_title });
    expect(chart.querySelectorAll(".row")).toHaveLength(9);
    expect(chart.querySelectorAll(".row.shift")).toHaveLength(1);
    expect(chart.querySelectorAll(".row.control")).toHaveLength(1);
    expect(chart.querySelector(".row.shift .name")?.textContent).toBe("Marital: single to married (n=8)");
    expect(chart.querySelector(".row.shift .verdict")?.textContent).toBe("shift");
    expect(chart.querySelector(".bandlabel")?.textContent).toBe("the 10-point bar");
    expect(chart.querySelectorAll(".dot title")).toHaveLength(9);
    expect(chart.querySelector(".row.shift .dot title")?.textContent).toBe(
      "Marital: single to married: +27.1 points, 95% range +8.3 to +52.1, 8 customers (shift)");
  });

  test("the table carries every number of the chart", async () => {
    page();
    const table = await screen.findByRole("table", { name: WORDS.table_caption });
    const body = within(table).getAllByRole("row").slice(1);
    expect(body).toHaveLength(9);
    const shift = body.find((r) => r.textContent?.startsWith("Marital: single to married"));
    expect(Array.from(shift?.querySelectorAll("th, td") ?? []).map((c) => c.textContent)).toEqual([
      "Marital: single to married", "8", "3", "+27.1", "+8.3 to +52.1", "shift", "21.9"]);
    expect(Array.from(body[0]?.querySelectorAll("th, td") ?? []).map((c) => c.textContent)).toEqual([
      "Re-ask, same card", "40", "14", "+1.3", "−7.5 to +10.4", "control (chance)", ""]);
  });

  test("what it shows: the four lines, from the data", async () => {
    page();
    await screen.findByRole("heading", { level: 3, name: WORDS.shows_title });
    for (const line of showsLines(doc.e6)) expect(screen.getByText(line)).toBeTruthy();
  });

  test("the two example pairs, each badged AI-inferred · Recorded, with no customer id", async () => {
    page();
    await screen.findByRole("heading", { level: 3, name: WORDS.examples_title });
    const pairs = Array.from(document.querySelectorAll(".e6pairs > li"));
    expect(pairs).toHaveLength(2);
    expect(pairs[0]?.textContent).toContain("Age set to 30 · moment 1 of 3");
    expect(pairs[0]?.querySelectorAll("blockquote")).toHaveLength(2);
    expect(Array.from(pairs[0]?.querySelectorAll(".said") ?? []).map((p) => p.textContent)).toEqual([
      `${WORDS.before}: Yes`, `${WORDS.after}: No`]);
    expect(Array.from(pairs[1]?.querySelectorAll(".said strong") ?? []).map((p) => p.textContent)).toEqual(["No", "Yes"]);
    expect(pairs.map((p) => p.querySelector(".chip")?.textContent)).toEqual([WORDS.badge, WORDS.badge]);
    expect(pairs[1]?.textContent).toContain(`“${doc.e6.examples[1]?.after.thought ?? "missing"}”`);
    expect(document.querySelector(".e6")?.textContent).not.toMatch(/1779|2619/);
  });

  test("the limit and the source", async () => {
    page();
    await screen.findByText(/^One model, one wording and 40 customers/);
    expect(screen.getByText(WORDS.source)).toBeTruthy();
  });

  test("an error keeps the rest of chapter 7 and says what failed", async () => {
    fail = true;
    page();
    await screen.findByText(WORDS.error);
    expect(screen.queryByText(WORDS.loading)).toBeNull();
    expect(document.querySelectorAll(".layers > li")).toHaveLength(3);
  });
});
