/** B-064: chapter 6, Can we trust it? (M6 plan v3, sections 2 and 2b). */
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import evidenceJson from "../public/data/v1/evidence.json";
import typesJson from "../public/data/v1/types.json";
import Trust from "../src/chapters/Trust";
import { combinedLine, pct, secondLookLine, WORDS } from "../src/chapters/trustView";
import story from "../src/content/story.json";
import { resetEvidenceData } from "../src/data/evidenceData";
import { resetTypesData } from "../src/data/typesData";
import type { EvidenceDoc } from "../src/data/schema-types";

const doc = evidenceJson as unknown as EvidenceDoc;
let fail = false;
let asked: string[] = [];

beforeEach(() => {
  fail = false;
  asked = [];
  resetEvidenceData();
  resetTypesData();
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    asked.push(url);
    const body = url.endsWith("/types.json") ? typesJson : doc;
    return fail ? { ok: false, status: 500, json: async () => null } : { ok: true, status: 200, json: async () => body };
  }));
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function page() {
  render(
    <MemoryRouter initialEntries={["/trust"]}>
      <Trust />
    </MemoryRouter>,
  );
}

describe("chapter 6, the page", () => {
  test("question, heading, lede; only evidence.json and types.json (the type names, M7 A2) are fetched", async () => {
    page();
    expect(screen.getByText("Did the algorithm hold up a year later?")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe(`${WORDS.h1} ● Real`);
    expect(Array.from(document.querySelectorAll(".lede")).slice(0, 2).map((p) => p.textContent)).toEqual(WORDS.lede);
    await waitFor(() => expect(document.querySelector(".rules")).not.toBeNull());
    await waitFor(() => expect([...asked].sort()).toEqual(["/data/v1/evidence.json", "/data/v1/types.json"]));
  });

  test("the rule lines carry Pass, Miss or Result first", async () => {
    page();
    await waitFor(() => expect(document.querySelector(".rules")).not.toBeNull());
    const first = document.querySelectorAll(".rules")[0] as HTMLElement;
    expect(Array.from(first.querySelectorAll(".rbadge")).map((v) => v.textContent)).toEqual(["Pass", "Miss", "Miss", "Result"]);
    expect(Array.from(first.querySelectorAll(".rbadge")).map((v) => v.className))
      .toEqual(["rbadge pass", "rbadge miss", "rbadge miss", "rbadge result"]);
    expect(document.querySelector(".verdict")).toBeNull(); // chapter 5 owns .verdict (M6b)
  });

  test("a scoreboard of the three locked rules comes before the detail", async () => {
    page();
    const board = await screen.findByRole("list", { name: "The 2010 test at a glance" });
    const cells = within(board).getAllByRole("listitem").map((li) => li.querySelector(".verdict6")?.textContent);
    expect(cells).toEqual(["Pass", "Miss", "Miss"]);
    expect(board.compareDocumentPosition(document.querySelector(".rules") as Node) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  test("the results table: one row per real-data system, every rule marked", async () => {
    page();
    const table = await screen.findByRole("table", { name: "The 2010 results, 2,058 customers" });
    const rows = within(table).getAllByRole("row").slice(1).map((r) => Array.from(r.children).map((c) => c.textContent));
    expect(rows).toEqual([
      ["The algorithm (random forest)", "45%", "Close enough", "0.689 (miss)", "0.19 (miss)", "2.4 pts (pass)", "0.643"],
      ["The ten types alone", "26%", "Miss", "0.667 (miss)", "0.67 (miss)", "27.5 pts (miss)", "0.868"],
      ["The algorithm with the types", "45%", "Close enough", "0.690 (miss)", "0.21 (miss)", "2.3 pts (pass)", "0.642"],
    ]);
    expect(document.body.textContent).not.toContain("forest_ai");
  });

  test("the charts: three systems on the level chart, eight types, twenty calibration points", async () => {
    page();
    await waitFor(() => expect(document.querySelector(".chart.level")).not.toBeNull());
    expect(document.querySelectorAll(".chart.level .row")).toHaveLength(3);
    expect(document.querySelector(".chart.level .observedlabel")?.textContent).toBe("What really happened: 52%");
    expect(document.querySelectorAll(".chart.pertype .row")).toHaveLength(8);
    expect(document.querySelectorAll(".chart.calib title")).toHaveLength(20);
    expect(Array.from(document.querySelectorAll(".key li")).map((li) => li.textContent)).toEqual([
      "Real 2010 rate (in the type's colour)", "The algorithm (random forest)", "The ten types alone", "The algorithm with the types",
    ]);
    for (const fig of Array.from(document.querySelectorAll("figure.tfig"))) expect(fig.getAttribute("tabindex")).toBe("0");
  });

  test("the AI section: separate, with its table, the value, the limit beside it, examples and the neutral score", async () => {
    page();
    const table = await screen.findByRole("table", { name: WORDS.ai_table_title });
    expect(within(table).getAllByRole("row")).toHaveLength(5);
    const value = Array.from(document.querySelectorAll(".value li")).map((li) => li.textContent);
    expect(value).toEqual([WORDS.ai_value[0], secondLookLine(doc.ai_layer.cells), ...WORDS.ai_value.slice(1)]);
    expect(document.querySelector(".honest")?.textContent).toBe(WORDS.ai_limit);
    const examples = Array.from(document.querySelectorAll(".examples li"));
    expect(examples).toHaveLength(6);
    expect(examples[0]?.querySelector(".meta")?.textContent).toBe(
      `The algorithm: ${pct(doc.ai_layer.examples[0]?.forest_p ?? 0)} chance · really: said no · the persona: Said no: a deal-breaker`,
    );
    expect(examples[0]?.querySelector("blockquote")?.textContent).toBe(`“${doc.ai_layer.examples[0]?.thought}”`);
    expect(screen.getByText(combinedLine(doc.ai_layer.combined))).toBeTruthy();
    const text = document.body.textContent ?? "";
    expect(text).not.toMatch(/made (it|the (forest|algorithm)) worse|at chance|failed/i);  // never framed as a rival
    expect(text).toContain("not a better or worse predictor");
  });

  test("before 2010, the meaning, and the hand-off to chapter 7", async () => {
    page();
    await waitFor(() => expect(document.querySelector(".meaning")).not.toBeNull());
    expect(Array.from(document.querySelectorAll(".rules")[1]?.querySelectorAll(".rbadge") ?? []).map((v) => v.textContent))
      .toEqual(["Pass", "Pass", "Pass"]);
    expect(screen.getByText(WORDS.simulator)).toBeTruthy();
    expect(screen.getByText(WORDS.answer_key)).toBeTruthy();
    expect(Array.from(document.querySelectorAll(".meaning li")).map((li) => li.textContent)).toEqual(WORDS.meaning);
    const next = screen.getByRole("navigation", { name: "Next chapter" });
    expect(within(next).getByRole("link").getAttribute("href")).toBe("/built");
    expect(within(next).getByText(story.next["6"])).toBeTruthy();
  });

  test("a loading note, then an error if evidence.json fails", async () => {
    fail = true;
    page();
    expect(screen.getByText("Loading the results…")).toBeTruthy();
    expect(await screen.findByText(/The data could not load: .*evidence/)).toBeTruthy();
    expect(screen.queryByRole("navigation", { name: "Next chapter" })).toBeNull();
  });

  // M7 A2 (design review findings 3 and 4): the page shows the story; the detail folds away; the type chart names the types
  test("the detail folds away: the results table, the counts behind the AI section, four of six answers and Before 2010", async () => {
    page();
    await waitFor(() => expect(document.querySelector(".chart.pertype")).not.toBeNull());
    const folded = (el: Element | null) => el?.closest("details.more") ?? null;
    expect(folded(document.querySelector("table.results:not(.cells)"))?.querySelector("summary")?.textContent).toBe(WORDS.results_more);
    expect(folded(document.querySelector("table.results.cells"))?.querySelector("summary")?.textContent).toBe(WORDS.ai_more);
    expect(screen.queryByRole("heading", { name: WORDS.before_title })).toBeNull();
    const before = [...document.querySelectorAll("details.more > summary")].find((s) => s.textContent === WORDS.before_title);
    expect(before?.parentElement?.querySelector(".chart.calib")).not.toBeNull();
    const shown = [...document.querySelectorAll("ul.examples")].filter((u) => !folded(u));
    expect(shown).toHaveLength(1);
    expect(shown[0]?.querySelectorAll("li")).toHaveLength(2);
    const more = [...document.querySelectorAll("ul.examples")].find((u) => folded(u));
    expect(more?.querySelectorAll("li")).toHaveLength(doc.ai_layer.examples.length - 2);
    expect(folded(more ?? null)?.querySelector("summary")?.textContent).toBe(`Show ${doc.ai_layer.examples.length - 2} more answers`);
    expect(document.querySelectorAll("details.more[open]")).toHaveLength(0);
    expect([...document.querySelectorAll("table.results:not(.cells) th")].map((t) => t.textContent)).toContain("Log-loss (lower is better)");
  });

  test("the type chart names each type, with its count", async () => {
    page();
    const names = Object.fromEntries((typesJson as { types: { type_id: number; name: string }[] }).types.map((t) => [t.type_id, t.name]));
    await waitFor(() => expect(document.querySelector(".chart.pertype .name")?.textContent).not.toMatch(/^Type /));
    expect([...document.querySelectorAll(".chart.pertype .name")].map((n) => n.textContent)).toEqual(
      doc.e8.types_scored.map((t) => `${names[t.type_id]} (${t.n})`),
    );
  });
});
