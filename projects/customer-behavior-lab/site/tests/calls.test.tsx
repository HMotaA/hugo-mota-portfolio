/** B-070: chapter 3's call switch and chapter 4's refusal panel (M5b plan, sections 4-5). */
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import personaJson from "../public/data/v1/persona.json";
import typesJson from "../public/data/v1/types.json";
import { CALL_IDS, familiesLine, parseCall } from "../src/chapters/CallSwitch";
import Persona, { answersFor } from "../src/chapters/Persona";
import { Refusals } from "../src/chapters/Refusals";
import Why from "../src/chapters/Why";
import story from "../src/content/story.json";
import { resetEngineData } from "../src/data/engineData";
import { resetPersonaData } from "../src/data/personaData";
import type { PersonaDoc } from "../src/data/schema-types";
import { resetTypesData } from "../src/data/typesData";

const doc = personaJson as unknown as PersonaDoc;
const files: Record<string, unknown> = { persona: personaJson, types: typesJson, engine: engineJson };

beforeEach(() => {
  resetPersonaData();
  resetTypesData();
  resetEngineData();
  vi.stubGlobal("fetch", vi.fn(async (url: string) => ({
    ok: true, status: 200, json: async () => files[url.replace("/data/v1/", "").replace(".json", "")],
  })));
  vi.stubGlobal("matchMedia", () => ({ matches: true }));
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function page(Page: () => React.JSX.Element, entry: string) {
  const where = { search: "" };
  const Probe = () => {
    where.search = useLocation().search;
    return null;
  };
  render(
    <MemoryRouter initialEntries={[entry]}>
      <Page />
      <Probe />
    </MemoryRouter>,
  );
  return where;
}

describe("the call switch", () => {
  test("?call= names one of five calls; anything else is the example", () => {
    expect(CALL_IDS).toEqual(["example", "same", "jargon", "12-months", "3-percent"]);
    expect(parseCall("jargon")).toBe("jargon");
    expect(parseCall("JARGON")).toBe("example");
    expect(parseCall(null)).toBe("example");
  });

  test("a refusal summary's families in words", () => {
    expect(familiesLine({ total: 10, families: { "money right now": 0.7, "the message": 0.3 }, top: [] }))
      .toBe("Money right now 70% · The message 30% (10 refusals)");
    expect(familiesLine({ total: 0, families: {}, top: [] })).toBe("no refusals");
  });

  test("a call's answers keep the example's moments", () => {
    const customer = doc.types[8]?.customers[0];
    if (!customer) throw new Error("no customer");
    expect(answersFor(customer, "example")).toBe(customer.answers);
    const jargon = answersFor(customer, "jargon");
    expect(jargon.map((a) => a.moment)).toEqual(customer.answers.map((a) => a.moment));
    expect(jargon.map((a) => a.thought)).toEqual(customer.calls.jargon.map((a) => a.thought));
  });

  test("chapter 3: choosing a call writes ?call=, shows its words, the yardstick note and its answers", async () => {
    const where = page(Persona, "/persona?type=9");
    await waitFor(() => expect(document.querySelectorAll(".people > .person")).toHaveLength(4));
    expect(screen.getAllByRole("radio")).toHaveLength(5);
    expect(document.querySelector(".reasons")?.textContent)
      .toBe(`${story.calls.reasons}: ${familiesLine(doc.calls.refusals.example)}`);
    fireEvent.click(screen.getByRole("radio", { name: "In bank jargon" }));
    expect(where.search).toBe("?type=9&call=jargon");
    expect(document.querySelector(".call blockquote")?.textContent).toBe(doc.calls.texts.jargon);
    expect(screen.getByText(story.calls.note)).toBeTruthy();
    const first = doc.types[8]?.customers[0]?.calls.jargon[0];
    const shown = document.querySelector(".people > .person > .answer");
    if (first?.left_out) expect(shown?.textContent).toContain("Left out");
    else expect(shown?.textContent).toContain(first?.thought ?? "");
  });

  test("chapter 3: the 12-month call carries the wording finding", async () => {
    page(Persona, "/persona?type=9&call=12-months");
    await waitFor(() => expect(document.querySelectorAll(".people > .person")).toHaveLength(4));
    expect(screen.getByText(story.calls.finding_12)).toBeTruthy();
    expect(document.querySelector(".call blockquote")?.textContent).toContain("for 12 months");
  });
});

describe("why they refuse (chapter 4)", () => {
  test("the panel: families, top three themes with untested levers, the caveat", () => {
    const summary = doc.types[8]?.refusals;
    if (!summary) throw new Error("no refusals");
    render(<Refusals summary={summary} />);
    const panel = screen.getByRole("heading", { name: /Why they refuse/ }).closest("section") as HTMLElement;
    expect(panel.querySelectorAll(".families li")).toHaveLength(Object.keys(summary.families).length);
    const themes = Array.from(panel.querySelectorAll(".themes li")).map((li) => li.textContent);
    expect(themes).toHaveLength(3);
    for (const [i, t] of summary.top.entries()) {
      expect(themes[i]).toContain(`${story.refusals.lever}: ${t.lever}`);
      expect(themes[i]).toContain((story.refusals.themes as Record<string, string>)[t.theme] ?? "");
    }
    expect(within(panel).getByText(story.refusals.caveat)).toBeTruthy();
    expect(within(panel).getByText(story.refusals.of.replace("{n}", summary.total.toLocaleString("en")))).toBeTruthy();
  });

  test("an empty summary shows nothing", () => {
    const { container } = render(<Refusals summary={{ total: 0, families: {}, top: [] }} />);
    expect(container.innerHTML).toBe("");
  });

  test("chapter 4 shows the chosen type's refusals under the rivers", async () => {
    page(Why, "/why?type=9");
    const heading = await screen.findByRole("heading", { name: /Why they refuse/ });
    const panel = heading.closest("section") as HTMLElement;
    expect(within(panel).getByText(story.refusals.of.replace("{n}", (doc.types[8]?.refusals.total ?? 0).toLocaleString("en")))).toBeTruthy();
  });
});
