/** Chapter 3, Why do they say no? AI personas answer: for the chosen type, four real customers, the algorithm's estimate for each,
 * and what their AI personas said to the bank's call in three moments, with the card each persona was given. The
 * answers were recorded before 2010 was opened; a failing one is shown as left out, never replaced. Loaded lazily. */
import { chapterNumber } from "../app/chapters";
import { NextChapter } from "../app/NextChapter";
import story from "../content/story.json";
import { useSelectedType } from "../app/selectedType";
import { usePersonaData } from "../data/personaData";
import { useTypesData } from "../data/typesData";
import {
  bankLine, customersOf, footerLine, leftOutLabel, percent, personaLabel, sourceLabel, stoppedLabel, whoLine, WORDS,
  type PersonaAnswer, type PersonaCustomer,
} from "./personaView";
import { CallSwitch, familiesLine, useCall, type CallId } from "./CallSwitch";
import { shownType, TypePicker } from "./TypePicker";

/** One answer; a left-out one says why, and the first answer on a card (note) also says where the others are. */
function Answer({ answer, customerId, note = false }: { answer: PersonaAnswer; customerId: number; note?: boolean }) {
  if (answer.left_out !== null) {
    return (
      <p className="answer left">
        {leftOutLabel(answer.left_out)}
        {note ? <span className="why"> {WORDS.left_out_note}</span> : null}
      </p>
    );
  }
  return (
    <blockquote className="answer">
      <p className="said">{stoppedLabel(answer.stopped_at)}</p>
      <p>“{answer.thought}”</p>
      <footer>
        <span className="chip" data-source="ai-inferred">
          ✦ {personaLabel(customerId)}
        </span>
      </footer>
    </blockquote>
  );
}

/** The customer's three answers for the chosen call, each with its moment (the moments never change). */
export function answersFor(customer: PersonaCustomer, call: CallId): PersonaAnswer[] {
  if (call === "example") return customer.answers;
  return customer.calls[call].map((a, i) => ({ ...a, moment: customer.answers[i]?.moment ?? "" }));
}

function Person({ customer, typeRate, call }: { customer: PersonaCustomer; typeRate: number | null; call: CallId }) {
  const answers = answersFor(customer, call);
  const first = answers[0];
  return (
    <li className="person">
      <h3>
        Customer #{customer.customer_id} <span className="who">{whoLine(customer)}</span>
      </h3>
      <p className="bank">
        <span className="chip" data-source="real">
          ● Real
        </span>{" "}
        {bankLine(customer)}
      </p>
      <p className="estimate">
        {WORDS.estimate}: <b>{percent(customer.estimate)}</b> {WORDS.estimate_note}
        {typeRate === null ? "." : `; ${percent(typeRate)} ${WORDS.type_rate}.`}
      </p>
      {first ? <Answer answer={first} customerId={customer.customer_id} note /> : null}
      <details className="more">
        <summary>{WORDS.moments}</summary>
        <p className="note">{WORDS.moments_note}</p>
        <ol className="moments">
          {answers.map((answer) => (
            <li key={answer.moment}>
              <p className="when">{answer.moment}</p>
              <Answer answer={answer} customerId={customer.customer_id} />
            </li>
          ))}
        </ol>
      </details>
      <details className="more">
        <summary>{WORDS.card}</summary>
        <p className="note">{WORDS.card_note}</p>
        <ul className="card">
          {customer.card.map((part) => (
            <li key={part.text} data-source={part.source}>
              <span className="src">{sourceLabel(part.source)}</span> {part.text}
            </li>
          ))}
        </ul>
      </details>
    </li>
  );
}

export default function Persona() {
  const site = useTypesData();
  const persona = usePersonaData();
  const [selected, select] = useSelectedType();
  const [call, chooseCall] = useCall();
  const types = site.data?.types ?? [];
  const type = shownType(selected, types);
  const info = types.find((t) => t.type_id === type);
  const name = info?.name ?? `Type ${type}`;
  const doc = persona.data;
  const customers = doc ? customersOf(doc, type) : [];
  const error = site.error ?? persona.error;

  return (
    <section className="ch" aria-labelledby="chapter-3">
      <div className="wrap">
        <p className="eyebrow">
          3 · <span className="q">{chapterNumber(3).title}</span>
        </p>
        <h1 id="chapter-3">
          {WORDS.h1}{" "}
          <span className="chip" data-source="ai-inferred">
            ✦ AI
          </span>
        </h1>
        {WORDS.lede.map((text) => (
          <p key={text} className="lede">
            {text}
          </p>
        ))}
        <p className="honest">{WORDS.honest}</p>
        <TypePicker types={types} value={type} onChange={select} />
        {error ? <p className="note">The data could not load: {error}</p> : null}
        {!doc && !error ? <p className="note">Loading the personas…</p> : null}
        {doc ? (
          <>
            <figure className="call">
              <figcaption className="eyebrow">{WORDS.call}</figcaption>
              <blockquote>{call === "example" ? doc.script : doc.calls.texts[call]}</blockquote>
            </figure>
            <CallSwitch call={call} onChange={chooseCall} />
            {call === "example" ? null : <p className="note">{story.calls.note}</p>}
            {call === "12-months" ? <p className="honest">{story.calls.finding_12}</p> : null}
            <p className="note reasons">
              {story.calls.reasons}: {familiesLine(doc.calls.refusals[call])}
            </p>
            <h2 className="sub">
              <b>{name}</b>
              {selected === null && info ? " (the type that says yes most often; pick another above)" : ""}: four customers
            </h2>
            <ul className="people">
              {customers.map((customer) => (
                <Person key={customer.customer_id} customer={customer} typeRate={info?.yes_rate ?? null} call={call} />
              ))}
            </ul>
            <p className="note sowhat">{WORDS.so_what}</p>
            <p className="note recorded">{footerLine(doc.recording)}</p>
          </>
        ) : null}
        {doc ? <NextChapter from={3} /> : null}
      </div>
    </section>
  );
}
