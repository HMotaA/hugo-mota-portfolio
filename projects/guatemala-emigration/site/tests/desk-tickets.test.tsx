// Tests for site/src/desk/DeskTickets.tsx (M8, B-099), on the committed data/mesa.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Desk, DeskAnswer } from "../src/data/types";
import {
  AnswerPanel,
  BAR_WORDS,
  deskLine,
  DeskTickets,
  KIND_WORDS,
  listWords,
  missedBars,
  QUESTION_GLOSS,
  REFUSAL_WORDS,
  rewording,
  sourceDetail,
} from "../src/desk/DeskTickets";
import { plainText } from "../src/desk/plainWords";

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
      "These 12 answers were recorded from the one sealed run of the study's assistant (a local AI model, run once on questions kept closed until then), which missed 4 of the 7 " +
        "bars set before it ran (missed: exact numbers, right sources, following the wording rules and a valid answer format every " +
        "time). They were chosen from the 60 of 80 answers that passed every automatic check, and each one is shown as recorded, except where it is marked “Reworded”: there, database queries and Spanish field names are put in plain words, a Spanish check status is translated, and a document section goes by its name. This changes 2 of the questions too. The 20 that failed are not shown.",
    );
    expect(deskLine({ nota: "no bars", barras_fallidas: [], respuestas: desk.respuestas.slice(0, 2) })).toBe(
      "These 2 answers were recorded from the one sealed run of the study's assistant (a local AI model, run once on questions kept closed until then). They were chosen from the 60 of 80 " +
        "answers that passed every automatic check, and each one is shown as recorded, except where it is marked “Reworded”: there, database queries and Spanish field names are put in plain words, a Spanish check status is translated, and a document section goes by its name. The 20 that failed are not shown.",
    );
  });

  it("names each missed bar, as many as the note counts", () => {
    expect(desk.barras_fallidas).toHaveLength(missedBars(desk.nota)?.[0] ?? -1);
    for (const b of desk.barras_fallidas) expect(BAR_WORDS[b]).toBeTruthy();
    expect(Object.keys(BAR_WORDS)).toHaveLength(missedBars(desk.nota)?.[1] ?? -1);
    expect([listWords([]), listWords(["a"]), listWords(["a", "b"]), listWords(["a", "b", "c"])]).toEqual([
      "",
      "a",
      "a and b",
      "a, b and c",
    ]);
  });

  it("names every kind and refusal reason in the data", () => {
    for (const a of desk.respuestas) {
      expect(KIND_WORDS[a.kind]).toBeTruthy();
      if (a.refused) expect(REFUSAL_WORDS[a.refusal_reason ?? ""]).toBeTruthy();
    }
    expect(KIND_WORDS.scan).toBe("From the printed 2002 report");
    expect(REFUSAL_WORDS.person_level).toBe("the question is about one person or household");
  });

  it("explains the study's own words under the question that uses them, and leaves the question as recorded", () => {
    const { container } = render(<DeskTickets desk={desk} />);
    for (const a of desk.respuestas) expect(/Part \d|bake-off/.test(a.question)).toBe(a.qid in QUESTION_GLOSS);
    const gloss = container.querySelector(".desk-gloss");
    expect(gloss?.textContent).toBe(QUESTION_GLOSS.q030);
    expect(gloss?.closest(".desk-ticket")?.querySelector(".desk-question")?.textContent).toBe(byId("q030").question);
  });

  it("points a printed cell to its page and check, a table row to the tables its query read, and a document to its section's name", () => {
    const scan = byId("q012").citations[0];
    if (!scan) throw new Error("no citation");
    expect(sourceDetail(scan)).toBe("page 167, verified: the municipalities add up to the department");
    expect(sourceDetail({ ...scan, page: null, status: null })).toBe("page not given, not checked");
    const row = byId("q008").citations[0];
    if (!row) throw new Error("no citation");
    expect(sourceDetail(row)).toBe("read from: list of municipalities; shares and predictions by municipality");
    const section = byId("q030").citations[0];
    if (!section) throw new Error("no citation");
    expect(sourceDetail(section)).toBe("section 1, \u201cWhich model\u201d");
  });
});

describe("the reworded mark", () => {
  it("says what was reworded beside the badges of each answer that is not shown word for word, and on no other", () => {
    const marks = Object.fromEntries(desk.respuestas.map((a) => [a.qid, rewording(a)]));
    const queries = "Reworded: queries in plain words";
    expect(marks).toEqual({
      q008: queries,
      q020: queries,
      q037: queries,
      q038: queries,
      q103: queries,
      q012: "Reworded: field names in plain words, check status translated, question too",
      q026: "Reworded: field names in plain words, check status translated, question too",
      q030: "Reworded: document section by its name",
      q017: null,
      q029: null,
      q039: null,
      q119: null,
    });
    const { container } = render(<AnswerPanel answer={byId("q026")} />);
    expect(container.querySelector(".desk-badges + .desk-reworded")?.textContent).toBe(marks.q026);
    cleanup();
    expect(render(<AnswerPanel answer={byId("q017")} />).container.querySelector(".desk-reworded")).toBeNull();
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
    expect(container.querySelectorAll(".desk-sources dd")).toHaveLength(a.citations.length);
  });

  it("shows the editor's note right after the recorded answer, only on the answer that has one", () => {
    const { container } = render(<AnswerPanel answer={byId("q038")} />);
    const note = container.querySelector(".desk-note");
    expect(note?.textContent).toBe(
      "Editor's note: This total covers the 18 development departments only: the 4 test departments are not in the " +
        "table it was read from, and women whose year of leaving was not declared are not counted.",
    );
    expect(note?.previousElementSibling?.textContent).toBe(byId("q038").answer_short);
    expect(desk.respuestas.filter((a) => a.nota_editor !== null).map((a) => a.qid)).toEqual(["q038", "q030"]);
    cleanup();
    expect(render(<AnswerPanel answer={byId("q037")} />).container.querySelector(".desk-note")).toBeNull();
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
      expect(b.querySelector(".desk-question")?.textContent).toBe(plainText(a?.question ?? ""));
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
