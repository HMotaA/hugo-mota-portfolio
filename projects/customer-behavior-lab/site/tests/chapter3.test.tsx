/** B-059: chapter 3, What the numbers can't see (M5 plan, section 3). */
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import personaJson from "../public/data/v1/persona.json";
import typesJson from "../public/data/v1/types.json";
import Persona from "../src/chapters/Persona";
import { footerLine, percent, WORDS } from "../src/chapters/personaView";
import story from "../src/content/story.json";
import { resetPersonaData } from "../src/data/personaData";
import type { PersonaDoc, TypesDoc } from "../src/data/schema-types";
import { resetTypesData } from "../src/data/typesData";

const doc = personaJson as unknown as PersonaDoc;
const types = (typesJson as TypesDoc).types;
const topType = [...types].sort((a, b) => b.yes_rate - a.yes_rate || a.type_id - b.type_id)[0]?.type_id ?? 0;
let failPersona = false;
let asked: string[] = [];

beforeEach(() => {
  failPersona = false;
  asked = [];
  resetPersonaData();
  resetTypesData();
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      asked.push(url);
      if (url.endsWith("persona.json")) {
        return failPersona ? { ok: false, status: 500, json: async () => null } : { ok: true, status: 200, json: async () => doc };
      }
      return { ok: true, status: 200, json: async () => typesJson };
    }),
  );
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function page(entry: string) {
  const where = { search: "" };
  const Probe = () => {
    where.search = useLocation().search;
    return null;
  };
  render(
    <MemoryRouter initialEntries={[entry]}>
      <Persona />
      <Probe />
    </MemoryRouter>,
  );
  return where;
}

const people = () => Array.from(document.querySelectorAll<HTMLElement>(".people > .person"));

describe("chapter 3, the AI personas", () => {
  test("question, heading with the AI badge, the approved lede, and the honest line at the top", async () => {
    page("/persona?type=9");
    expect(screen.getByText("Why do they say no? AI personas answer")).toBeTruthy();
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1.textContent).toBe(`${story.persona.h1} ✦ AI`);
    expect(h1.querySelector('.chip[data-source="ai-inferred"]')).not.toBeNull();
    expect(Array.from(document.querySelectorAll(".lede")).map((p) => p.textContent)).toEqual(story.persona.lede);
    const honest = document.querySelector(".honest");
    expect(honest?.textContent).toBe(story.persona.honest);
    // the honest line comes before any answer
    await waitFor(() => expect(people()).toHaveLength(4));
    const firstAnswer = document.querySelector(".answer");
    expect(honest && firstAnswer && honest.compareDocumentPosition(firstAnswer) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  test("the bank's call word for word, then the chosen type's four customers in order", async () => {
    page("/persona?type=9");
    await waitFor(() => expect(people()).toHaveLength(4));
    expect(document.querySelector(".call blockquote")?.textContent).toBe(doc.script);
    expect(document.querySelector(".call figcaption")?.textContent).toBe(WORDS.call);
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Retirees: four customers");
    expect(people().map((p) => p.querySelector("h3")?.textContent)).toEqual([
      "Customer #8951 60, retired, married, professional course",
      "Customer #20354 58, retired, married, university degree",
      "Customer #37425 66, retired, marital status unknown, 9 years of school",
      "Customer #38007 71, retired, married, 4 years of school",
    ]);
  });

  test("each customer: the bank's facts (Real), the algorithm's estimate beside the type's real yes-rate", async () => {
    page("/persona?type=9");
    await waitFor(() => expect(people()).toHaveLength(4));
    const card = people()[0] as HTMLElement;
    const bank = card.querySelector(".bank");
    expect(bank?.querySelector('.chip[data-source="real"]')?.textContent).toBe("● Real");
    expect(bank?.textContent).toBe("● Real Housing loan: yes · Personal loan: no · Earlier campaigns: never contacted before");
    const rate = types.find((t) => t.type_id === 9)?.yes_rate ?? 0;
    expect(card.querySelector(".estimate")?.textContent)
      .toBe(`The algorithm's estimate: 6% chance of a yes; ${percent(rate)} of this type said yes in 2008–09.`);
  });

  test("the first answer: where the persona stopped, its words, labelled as a persona and not the customer", async () => {
    page("/persona?type=9");
    await waitFor(() => expect(people()).toHaveLength(4));
    const card = people()[0] as HTMLElement;
    const answer = card.querySelector(":scope > .answer") as HTMLElement;
    const recorded = doc.types[8]?.customers[0]?.answers[0];
    expect(answer.querySelector(".said")?.textContent).toBe("Said no: a deal-breaker");
    expect(within(answer).getByText(`“${recorded?.thought}”`)).toBeTruthy();
    expect(answer.querySelector('.chip[data-source="ai-inferred"]')?.textContent)
      .toBe("✦ AI persona of customer #8951, not their words");
  });

  test("a left-out answer stays in its place with its reason, never replaced", async () => {
    page("/persona?type=9");
    await waitFor(() => expect(people()).toHaveLength(4));
    const third = people()[2] as HTMLElement;  // customer #37425: the first moment failed the gate-order check
    expect(doc.types[8]?.customers[2]?.answers[0]?.left_out).toBe("gate order");
    const shown = third.querySelector(":scope > .answer.left");
    expect(shown?.textContent).toBe(`Left out: the answer contradicted itself ${WORDS.left_out_note}`);
    expect(shown?.querySelector(".why")?.textContent?.trim()).toBe(WORDS.left_out_note);
    expect(third.querySelector(":scope > blockquote.answer")).toBeNull();
  });

  test("three moments, closed by default: each moment, then its answer", async () => {
    page("/persona?type=9");
    await waitFor(() => expect(people()).toHaveLength(4));
    const card = people()[1] as HTMLElement;
    const moments = card.querySelectorAll("details.more")[0] as HTMLDetailsElement;
    expect(moments.open).toBe(false);
    expect(moments.querySelector("summary")?.textContent).toBe("Three moments");
    expect(moments.querySelector(".note")?.textContent).toBe(WORDS.moments_note);
    const items = Array.from(moments.querySelectorAll(".moments > li"));
    const recorded = doc.types[8]?.customers[1]?.answers ?? [];
    expect(items.map((li) => li.querySelector(".when")?.textContent)).toEqual(recorded.map((a) => a.moment));
    expect(items.map((li) => li.querySelector(".answer") !== null)).toEqual([true, true, true]);
    const left = items.filter((li) => li.querySelector(".answer.left")).length;
    expect(left).toBe(recorded.filter((a) => a.left_out !== null).length);
    expect(moments.querySelector(".why")).toBeNull();  // the note is for the card's first answer only
  });

  test("the persona's card, closed by default: every sentence with its source", async () => {
    page("/persona?type=9");
    await waitFor(() => expect(people()).toHaveLength(4));
    const card = people()[0] as HTMLElement;
    const details = card.querySelectorAll("details.more")[1] as HTMLDetailsElement;
    expect(details.open).toBe(false);
    expect(details.querySelector("summary")?.textContent).toBe("Show the persona's card");
    expect(details.querySelector(".note")?.textContent).toBe(WORDS.card_note);
    const recorded = doc.types[8]?.customers[0]?.card ?? [];
    const items = Array.from(details.querySelectorAll(".card > li"));
    expect(items.map((li) => li.getAttribute("data-source"))).toEqual(recorded.map((p) => p.source));
    expect(items.map((li) => li.querySelector(".src")?.textContent)).toEqual(
      recorded.map((p) => WORDS.sources[p.source]),
    );
    expect(items[0]?.textContent).toBe(`● Real ${recorded[0]?.text}`);
  });

  test("the so-what line, the recording footer and the hand-off to chapter 4", async () => {
    page("/persona?type=9");
    await waitFor(() => expect(people()).toHaveLength(4));
    expect(document.querySelector(".sowhat")?.textContent).toBe(WORDS.so_what);
    expect(document.querySelector(".recorded")?.textContent).toBe(footerLine(doc.recording));
    const next = screen.getByRole("navigation", { name: "Next chapter" });
    expect(within(next).getByRole("link").getAttribute("href")).toBe("/why?type=9");
    expect(within(next).getByText(story.next["3"])).toBeTruthy();
  });

  test("without a type: the type with the highest real yes-rate, said so", async () => {
    page("/persona");
    await waitFor(() => expect(people()).toHaveLength(4));
    const name = types.find((t) => t.type_id === topType)?.name;
    expect(screen.getByRole("heading", { level: 2 }).textContent)
      .toBe(`${name} (the type that says yes most often; pick another above): four customers`);
    const ids = doc.types.find((t) => t.type_id === topType)?.customers.map((c) => `#${c.customer_id}`);
    expect(people().map((p) => p.querySelector("h3")?.textContent?.split(" ")[1])).toEqual(ids);
  });

  test("picking a type writes the URL and shows its four customers", async () => {
    const where = page("/persona?type=9");
    await waitFor(() => expect(people()).toHaveLength(4));
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "2" } });
    expect(where.search).toBe("?type=2");
    await waitFor(() => expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Young manual workers: four customers"));
    expect(people()[0]?.querySelector("h3")?.textContent?.startsWith("Customer #3507 ")).toBe(true);
  });

  test("a loading note until the data arrives, and no hand-off yet", () => {
    page("/persona?type=9");
    expect(screen.getByText("Loading the personas…")).toBeTruthy();
    expect(screen.queryByRole("navigation", { name: "Next chapter" })).toBeNull();
  });

  test("if persona.json fails, the page says so", async () => {
    failPersona = true;
    page("/persona?type=9");
    expect(await screen.findByText(/The data could not load: .*persona/)).toBeTruthy();
    expect(people()).toHaveLength(0);
  });

  test("it asks only for types.json and persona.json, never the galaxy or the engine", async () => {
    page("/persona?type=9");
    await waitFor(() => expect(people()).toHaveLength(4));
    expect([...new Set(asked)].sort()).toEqual(["/data/v1/persona.json", "/data/v1/types.json"]);
  });
});
