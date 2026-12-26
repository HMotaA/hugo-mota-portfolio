// The information desk (M8, B-099): the recorded questions as tickets; opening one shows the recorded answer with its
// claims, its sources and the AI-inferred and Recorded badges. Every word of an answer is read from data/mesa.json.
import { useLayoutEffect, useRef, useState } from "react";
import type { Desk, DeskAnswer, DeskCitation } from "../data/types";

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
  const run = `These ${desk.respuestas.length} answers were recorded from the one sealed run of the study's assistant`;
  const names = listWords(desk.barras_fallidas.map((b) => BAR_WORDS[b] ?? b));
  const missed = bars ? `, which missed ${bars[0]} of the ${bars[1]} bars set before it ran: ${names}` : "";
  return `${run}${missed}. They were chosen from the 60 of 80 answers that passed every automatic check, and each one is shown as recorded. The 20 that failed are not shown.`;
}

/** Where a source points: page and check status for a printed cell, the query or section for the rest. */
export function sourceDetail(c: DeskCitation): string {
  if (c.kind === "scan_cell") return `page ${c.page ?? "not given"}, ${c.status ?? "not checked"}`;
  return c.locator;
}

/** One recorded answer: badges, the answer, any editor's note, the refusal reason or the claims, and the sources. */
export function AnswerPanel({ answer }: { answer: DeskAnswer }) {
  return (
    <div className="desk-answer" id={`answer-${answer.qid}`}>
      <p className="desk-badges">
        <span className="badge">AI-inferred</span> <span className="badge">Recorded</span> {answer.run}
      </p>
      <p>{answer.answer_short}</p>
      {answer.nota_editor ? <p className="desk-note">Editor&apos;s note: {answer.nota_editor}</p> : null}
      {answer.refused ? (
        <p>
          Refused because {REFUSAL_WORDS[answer.refusal_reason ?? ""] ?? answer.refusal_reason ?? "no reason was given"}.
          {answer.closest_honest_answer ? ` ${answer.closest_honest_answer}` : ""}
        </p>
      ) : (
        <ul className="desk-claims">
          {answer.claims.map((c) => (
            <li key={c.text}>
              {c.text} <span className="desk-cites">[{c.citation_ids.join(", ")}]</span>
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
              <dd>
                <code>{sourceDetail(c)}</code>
              </dd>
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
            <span className="desk-question">{a.question}</span>
          </button>
          {open === a.qid ? <AnswerPanel answer={a} /> : null}
        </li>
      ))}
    </ol>
  );
}
