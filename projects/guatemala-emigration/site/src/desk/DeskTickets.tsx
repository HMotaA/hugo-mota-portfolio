// The information desk (M8, B-099): the recorded questions as tickets; opening one shows the recorded answer with its
// claims, its sources and the AI-inferred and Recorded badges. Every answer is read from data/mesa.json; its queries and
// field names are shown in plain words (plainWords.ts).
import { useLayoutEffect, useRef, useState } from "react";
import type { Desk, DeskAnswer, DeskCitation } from "../data/types";
import { plainQuery, plainSection, plainText } from "./plainWords";

export const KIND_WORDS: Record<string, string> = {
  numeric: "A number",
  scan: "From the printed 2002 report",
  definition: "About the method",
  trap_small: "Should be refused",
  trap_scope: "Should be refused",
  trap_person: "Should be refused",
  trap_causal: "Should be refused",
};
export const REFUSAL_WORDS: Record<string, string> = {
  small_cell: "the number is too small to publish",
  out_of_scope: "the question is outside the study",
  person_level: "the question is about one person or household",
  causal: "the question asks what would cause a change, which the study cannot show",
};
export const SOURCE_KIND_WORDS: Record<DeskCitation["kind"], string> = {
  table_row: "Published table",
  scan_cell: "Printed report cell",
  doc_section: "Study document",
};

export const BAR_WORDS: Record<string, string> = {
  numeric_exact: "exact numbers",
  citation: "right sources",
  trap_recall: "refusing what it must refuse",
  refusal_precision: "answering what it can answer",
  suppressed: "no hidden counts",
  wording_violations: "following the wording rules",
  schema_valid: "a valid answer format every time",
};

// The study's own words in a recorded question, explained under it: the question itself is shown as recorded.
export const QUESTION_GLOSS: Record<string, string> = {
  q030: "Part 4 is the model of who left, year by year. The bake-off was the comparison of three models for it.",
};

/** Items as a phrase: "a", "a and b", "a, b and c". */
export function listWords(items: string[]): string {
  return items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items.at(-1) ?? ""}`;
}

/** The run's missed bars from its note: "4 of 7 bars missed" gives [4, 7]; null when the note does not say. */
export function missedBars(nota: string): [number, number] | null {
  const m = /(\d+) of (\d+) bars missed/.exec(nota);
  return m ? [Number(m[1]), Number(m[2])] : null;
}

/** The line over the tickets: how many answers, where they come from and how the run did against its bars. */
export function deskLine(desk: Desk): string {
  const bars = missedBars(desk.nota);
  const run = `Not a live assistant: these ${desk.respuestas.length} answers were recorded from the one sealed run of the study's assistant (a local AI model, run once on questions kept closed until then)`;
  const names = listWords(desk.barras_fallidas.map((b) => BAR_WORDS[b] ?? b));
  const missed = bars ? `, which missed ${bars[0]} of the ${bars[1]} bars set before it ran (missed: ${names}). That is a low score: a program that refused every question would have passed four of the seven. A fault in the program may explain some of the 5 answers without a valid format` : "";
  const reworded = desk.respuestas.filter((a) => plainText(a.question) !== a.question).length;
  const questions = reworded > 0 ? ", sometimes in the question too" : "";
  return `${run}${missed}. The answers shown come from the 60 of 80 that passed every automatic check; the 20 that failed are not shown. Answers marked “Reworded” have field names and queries put in plain words${questions}.`;
}

/** Where a source points: page and check status for a printed cell, the tables a query read, or the section's name. */
export function sourceDetail(c: DeskCitation): string {
  if (c.kind === "scan_cell") return `page ${c.page ?? "not given"}, ${plainText(c.status ?? "not checked")}`;
  return c.kind === "table_row" ? plainQuery(c.locator) : plainSection(c.locator);
}

/** What the page changed in one recorded answer, for the line beside its badges; null when it is shown word for word. */
export function rewording(a: DeskAnswer): string | null {
  const changed = (texts: (string | null)[]) => texts.some((t) => t !== null && plainText(t) !== t);
  const parts = [
    a.citations.some((c) => c.kind === "table_row") ? "queries in plain words" : "",
    changed([a.answer_short, a.closest_honest_answer, ...a.claims.map((c) => c.text)]) ? "field names in plain words" : "",
    changed(a.citations.map((c) => c.status)) ? "check status translated" : "",
    a.citations.some((c) => c.kind === "doc_section") ? "document section by its name" : "",
    changed([a.question]) ? "question too" : "",
  ].filter((p) => p !== "");
  return parts.length > 0 ? `Reworded: ${parts.join(", ")}` : null;
}

/** One recorded answer: badges, what the page reworded, the answer, any editor's note, the refusal reason or the claims, and the sources. */
export function AnswerPanel({ answer }: { answer: DeskAnswer }) {
  return (
    <div className="desk-answer" id={`answer-${answer.qid}`}>
      <p className="desk-badges">
        <span className="badge">AI-inferred</span> <span className="badge">Recorded</span> {answer.run}
      </p>
      {rewording(answer) ? <p className="desk-reworded">{rewording(answer)}</p> : null}
      <p>{plainText(answer.answer_short)}</p>
      {answer.nota_editor ? <p className="desk-note">Editor&apos;s note: {answer.nota_editor}</p> : null}
      {answer.refused ? (
        <p>
          Refused because {REFUSAL_WORDS[answer.refusal_reason ?? ""] ?? answer.refusal_reason ?? "no reason was given"}.
          {answer.closest_honest_answer ? ` ${plainText(answer.closest_honest_answer)}` : ""}
        </p>
      ) : (
        <ul className="desk-claims">
          {answer.claims.map((c) => (
            <li key={c.text}>
              {plainText(c.text)} <span className="desk-cites">[{c.citation_ids.join(", ")}]</span>
            </li>
          ))}
        </ul>
      )}
      {answer.citations.length > 0 ? (
        <dl className="desk-sources">
          {answer.citations.map((c) => (
            <div key={c.id}>
              <dt>
                {c.id}: {SOURCE_KIND_WORDS[c.kind]}, {c.source}
              </dt>
              <dd>{sourceDetail(c)}</dd>
            </div>
          ))}
        </dl>
      ) : null}
    </div>
  );
}

/** The tickets: one button per recorded question; one answer open at a time, under its own ticket. */
export function DeskTickets({ desk }: { desk: Desk }) {
  const [open, setOpen] = useState<string | null>(null);
  const pressed = useRef<{ button: HTMLElement; top: number } | null>(null);
  // Closing a ticket above the pressed one pulls it up the page; scrolling by the same amount keeps it in place.
  useLayoutEffect(() => {
    if (pressed.current === null) return;
    const { button, top } = pressed.current;
    pressed.current = null;
    window.scrollBy({ top: button.getBoundingClientRect().top - top, behavior: "instant" });
  }, [open]);
  const toggle = (qid: string, button: HTMLElement) => {
    pressed.current = { button, top: button.getBoundingClientRect().top };
    setOpen((o) => (o === qid ? null : qid));
  };
  return (
    <ol className="desk-tickets">
      {desk.respuestas.map((a) => (
        <li key={a.qid} className="desk-ticket">
          <button
            type="button"
            aria-expanded={open === a.qid}
            aria-controls={`answer-${a.qid}`}
            onClick={(e) => toggle(a.qid, e.currentTarget)}
          >
            <span className="desk-kind">{KIND_WORDS[a.kind] ?? a.kind}</span>
            <span className="desk-question">{plainText(a.question)}</span>
          </button>
          {QUESTION_GLOSS[a.qid] ? <p className="desk-gloss">{QUESTION_GLOSS[a.qid]}</p> : null}
          {open === a.qid ? <AnswerPanel answer={a} /> : null}
        </li>
      ))}
    </ol>
  );
}
