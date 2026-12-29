/** Chapter 4, Which channel reaches them?: for the chosen type and the story's example offer, out of 100 contacted on each
 * channel, how many open the message and how many say yes (the rivers), averaged over the engine's 200 futures.
 * Loaded lazily with the engine data. */
import { useMemo } from "react";
import story from "../content/story.json";
import { chapterNumber } from "../app/chapters";
import { NextChapter } from "../app/NextChapter";
import { useSelectedType } from "../app/selectedType";
import { useEngineData } from "../data/engineData";
import { useOffer } from "../engine/offer";
import { useTypesData } from "../data/typesData";
import { usePersonaData } from "../data/personaData";
import { useRun } from "../engine/useRun";
import { describeOffer, OfferSwitches } from "./OfferSwitches";
import { Refusals } from "./Refusals";
import { riverRows } from "./rivers";
import { RiversChart } from "./RiversChart";
import { shownType, TypePicker } from "./TypePicker";

export default function Why() {
  const site = useTypesData();
  const engine = useEngineData();
  const persona = usePersonaData();
  const [selected, select] = useSelectedType();
  const [offer, chooseOffer] = useOffer();
  const types = site.data?.types ?? [];
  const type = shownType(selected, types);
  const known = types.find((t) => t.type_id === type);
  const name = known?.name ?? `Type ${type}`;
  const doc = engine.data;
  const run = useRun(doc, doc?.constants.seed ?? 0);
  const rows = useMemo(() => (doc && run ? riverRows(run, doc, type - 1, offer) : null), [doc, run, type, offer]);
  const error = site.error ?? engine.error;

  return (
    <section className="ch" aria-labelledby="chapter-4">
      <div className="wrap">
        <p className="eyebrow">
          4 · <span className="q">{chapterNumber(4).title}</span>
        </p>
        <h1 id="chapter-4">
          {story.headlines["4"]} <span className="chip syn">◇ Synthetic</span>
        </h1>
        <p className="lede">
          {story.headlineScope["4"]} <b>{name}</b>
          {selected === null && known ? " (the type that says yes most often; pick another below)" : ""}: out of 100 contacted on
          each channel with {describeOffer(offer)}, how many open the message and how many say
          yes: the bars below. The message history is simulated, so these numbers show the method, not real behaviour.
        </p>
        <TypePicker types={types} value={type} onChange={select} />
        <OfferSwitches offer={offer} onChange={chooseOffer} />
        {error ? <p className="note">The data could not load: {error}</p> : null}
        {!rows && !error ? <p className="note">Loading the engine…</p> : null}
        {rows ? (
          <figure className="riversfig">
            <figcaption className="note">
              <span className="chip syn">◇ Synthetic</span> Simulated rates: they don't match the real yes-rates in chapter 2.
              Compare the channels with each other.
            </figcaption>
            <RiversChart rows={rows} type={type} />
          </figure>
        ) : null}
        {rows ? (
          <p className="note">
            Averages over 200 possible futures (chapter 5 shows them one by one). Yes on a call-back counts people who
            never opened the message but said yes when the bank called. These rates come from a simulated history of a
            different offer, and how each channel does follows the simulator's stated rules (chapter 7), not real
            campaigns. What AI personas said to this offer, and why some refused, is in chapter 3.
          </p>
        ) : null}
        {rows && persona.data ? (
          <Refusals summary={persona.data.types.find((t) => t.type_id === type)?.refusals ?? { total: 0, families: {}, top: [] }} />
        ) : null}
        {rows ? <NextChapter from={4} /> : null}
      </div>
    </section>
  );
}
