// Tests for site/src/desk/DeskTickets.tsx (M8, B-099), on the committed data/mesa.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Desk, DeskAnswer } from "../src/data/types";
import {
  AnswerPanel,
  deskLine,
  DeskTickets,
  KIND_WORDS,
  missedBars,
  REFUSAL_WORDS,
  sourceDetail,
} from "../src/desk/DeskTickets";

const desk = JSON.parse(readFileSync(resolve(process.cwd(), "public/data/mesa.json"), "utf8")) as Desk;
const byId = (qid: string): DeskAnswer => {
  const a = desk.respuestas.find((r) => r.qid === qid);
  if (!a) throw new Error(`no answer ${qid}`);
  return a;
};

afterEach(() => cleanup());

describe("words", () => {
  it("reads the missed bars from the note, or nothing", () => {
    expect(missedBars(desk.nota)).toEqual([4, 7]);
    expect(missedBars("2 of 9 bars missed in a later run")).toEqual([2, 9]);
    expect(missedBars("no bars here")).toBeNull();
  });

  it("states the run, the bars it missed and how the answers were chosen", () => {
    expect(deskLine(desk)).toBe(
      "These 12 answers were recorded from the one sealed run of the study's assistant, which missed 4 of its 7 " +
        "bars. They were chosen from the answers that passed every check, and each one is shown as recorded.",
    );
    expect(deskLine({ nota: "no bars", respuestas: desk.respuestas.slice(0, 2) })).toBe(
      "These 2 answers were recorded from the one sealed run of the study's assistant. They were chosen from the " +
        "answers that passed every check, and each one is shown as recorded.",
    );
  });

  it("names every kind and refusal reason in the data", () => {
    for (const a of desk.respuestas) {
      expect(KIND_WORDS[a.kind]).toBeTruthy();
      if (a.refused) expect(REFUSAL_WORDS[a.refusal_reason ?? ""]).toBeTruthy();
    }
    expect(KIND_WORDS.scan).toBe("From the printed 2002 report");
    expect(REFUSAL_WORDS.person_level).toBe("the question is about one person or household");
  });

  it("points a printed cell to its page and check, and the rest to their query or section", () => {
    const scan = byId("q012").citations[0];
    if (!scan) throw new Error("no citation");
    expect(sourceDetail(scan)).toBe("page 167, verificado: suma de municipios = departamento");
    expect(sourceDetail({ ...scan, page: null, status: null })).toBe("page not given, not checked");
    const row = byId("q008").citations[0];
    if (!row) throw new Error("no citation");
    expect(sourceDetail(row)).toBe(row.locator);
  });
});

describe("AnswerPanel", () => {
  it("shows both badges, the run, the answer, each claim with its sources, and every source", () => {
    const a = byId("q037");
    const { container } = render(<AnswerPanel answer={a} />);
    const panel = container.firstElementChild;
    expect(panel?.id).toBe("answer-q037");
    expect(panel?.className).toBe("desk-answer");
    expect([...container.querySelectorAll(".badge")].map((b) => b.textContent)).toEqual(["AI-inferred", "Recorded"]);
    expect(container.querySelector(".desk-badges")?.textContent).toBe("AI-inferred Recorded sealed, 2026-12-19");
    expect(screen.getByText(a.answer_short)).toBeTruthy();
    expect([...container.querySelectorAll(".desk-claims li")].map((l) => l.textContent)).toEqual(
      a.claims.map((c) => `${c.text} [${c.citation_ids.join(", ")}]`),
    );
    expect([...container.querySelectorAll(".desk-sources dt")].map((d) => d.textContent)).toEqual(
      a.citations.map((c) => `${c.id}: Published table, published tables`),
    );
    expect(container.querySelectorAll(".desk-sources code")).toHaveLength(a.citations.length);
  });

  it("shows a refusal's reason and its closest honest answer, and no claims or sources", () => {
    const a = byId("q039");
    const { container } = render(<AnswerPanel answer={a} />);
    const paras = [...container.querySelectorAll(".desk-answer > p")].map((p) => p.textContent);
    expect(paras[2]).toBe(
      `Refused because the question is about one person or household. ${a.closest_honest_answer ?? ""}`,
    );
    expect(container.querySelector(".desk-claims")).toBeNull();
    expect(container.querySelector(".desk-sources")).toBeNull();
  });

  it("falls back to the raw reason, and to a plain sentence when there is none", () => {
    const a = { ...byId("q017"), closest_honest_answer: null };
    const odd = render(<AnswerPanel answer={{ ...a, refusal_reason: "new_reason" }} />);
    expect(odd.container.querySelectorAll(".desk-answer > p")[2]?.textContent).toBe("Refused because new_reason.");
    cleanup();
    const none = render(<AnswerPanel answer={{ ...a, refusal_reason: null }} />);
    expect(none.container.querySelectorAll(".desk-answer > p")[2]?.textContent).toBe(
      "Refused because no reason was given.",
    );
  });
});

describe("DeskTickets", () => {
  it("lists the 12 questions as closed tickets in file order", () => {
    const { container } = render(<DeskTickets desk={desk} />);
    expect(container.firstElementChild?.className).toBe("desk-tickets");
    const buttons = screen.getAllByRole("button");
    expect(buttons).toHaveLength(12);
    buttons.forEach((b, i) => {
      const a = desk.respuestas[i];
      expect(b.getAttribute("aria-expanded")).toBe("false");
      expect(b.getAttribute("aria-controls")).toBe(`answer-${a?.qid ?? ""}`);
      expect(b.querySelector(".desk-question")?.textContent).toBe(a?.question);
      expect(b.querySelector(".desk-kind")?.textContent).toBe(KIND_WORDS[a?.kind ?? ""]);
    });
    expect(container.querySelector(".desk-answer")).toBeNull();
  });

  it("opens one answer under its own ticket, switches to another, and closes on a second click", () => {
    const { container } = render(<DeskTickets desk={desk} />);
    const tickets = [...container.querySelectorAll<HTMLElement>(".desk-ticket")];
    const first = within(tickets[0] as HTMLElement).getByRole("button");
    const last = within(tickets[11] as HTMLElement).getByRole("button");
    fireEvent.click(first);
    expect(first.getAttribute("aria-expanded")).toBe("true");
    expect(tickets[0]?.querySelector(".desk-answer")?.id).toBe("answer-q008");
    fireEvent.click(last);
    expect(first.getAttribute("aria-expanded")).toBe("false");
    expect(container.querySelectorAll(".desk-answer")).toHaveLength(1);
    expect(tickets[11]?.querySelector(".desk-answer")?.id).toBe(`answer-${desk.respuestas[11]?.qid ?? ""}`);
    fireEvent.click(last);
    expect(container.querySelector(".desk-answer")).toBeNull();
    expect(last.getAttribute("aria-expanded")).toBe("false");
  });
});
