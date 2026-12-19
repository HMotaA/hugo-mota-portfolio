/** Chapter 5, What would my offer do?: decision A for the chosen type and the story's example offer. 200 possible futures per channel
 * (one dot each), the medians, the leading channel and how sure it is. Run again draws 200 new futures and keeps them
 * in the link (?seed=). Loaded lazily with the engine data. */
import { useMemo } from "react";
import story from "../content/story.json";
import { useSeed } from "../app/seed";
import { chapterNumber } from "../app/chapters";
import { NextChapter } from "../app/NextChapter";
import { useSelectedType } from "../app/selectedType";
import { useEngineData } from "../data/engineData";
import { useOffer } from "../engine/offer";
import { useTypesData } from "../data/typesData";
import { useRun } from "../engine/useRun";
import { labelFor } from "../engine/summary";
import { fanData, verdictText } from "./fan";
import { FanChart } from "./FanChart";
import { BenchNote } from "./BenchNote";
import { describeOffer, hasRecordedCall, OfferSwitches } from "./OfferSwitches";
import { WhomToContact } from "./WhomToContact";
import { shownType, TypePicker } from "./TypePicker";

export default function Try() {
  const site = useTypesData();
  const engine = useEngineData();
  const [selected, select] = useSelectedType();
  const doc = engine.data;
  const [seed, runAgain] = useSeed(doc?.constants.seed ?? 0);
  const reducedMotion = useMemo(() => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false, []);
  const [offer, chooseOffer] = useOffer();
  const types = site.data?.types ?? [];
  const type = shownType(selected, types);
  const name = types.find((t) => t.type_id === type)?.name ?? `Type ${type}`;
  const run = useRun(doc, seed);
  const fan = useMemo(() => (doc && run ? fanData(run, doc, type - 1, offer) : null), [doc, run, type, offer]);
  const names = useMemo(() => Object.fromEntries((site.data?.types ?? []).map((t) => [t.type_id, t.name])), [site.data]);
  const error = site.error ?? engine.error;

  return (
    <section className="ch" aria-labelledby="chapter-5">
      <div className="wrap">
        <p className="eyebrow">
          5 · <span className="q">{chapterNumber(5).title}</span>
        </p>
        <h1 id="chapter-5">
          How to reach this type: 200 possible futures <span className="chip syn">◇ Synthetic</span>
        </h1>
        <p className="lede">
          One offer ({describeOffer(offer)}), four channels, and 200 possible futures drawn from the simulated message
          history. Each dot is one future's acceptance rate. The label says how often the leading
          channel stays within 1 point of the best: <b>Robust</b> (160 of 200 futures or more), <b>Leaning</b> (100
          to 159), <b>Depends on assumptions</b> (under 100). The numbers show the method, not real behaviour. Change
          the offer below the chart.
        </p>
        <div className="controls">
          <TypePicker types={types} value={type} onChange={select} />
          <button type="button" className="btn" onClick={runAgain} disabled={!fan}>
            Run again
          </button>
        </div>
        {error ? <p className="note">The data could not load: {error}</p> : null}
        {!fan && !error ? (
          <div className="fanfig" aria-busy="true">
            <p className="note fanwait">Loading the engine…</p>
          </div>
        ) : null}
        {fan && doc ? (
          <>
            <div className="fanfig">
              <FanChart
                fan={fan}
                type={type}
                reducedMotion={reducedMotion}
                label={`${fan.n} possible futures of the acceptance rate on each channel for ${name}. The table below gives the numbers.`}
              />
            </div>
            <p className="verdict" aria-live="polite">
              {verdictText(fan, name)}.
            </p>
            <OfferSwitches offer={offer} onChange={chooseOffer} />
            <p className="note">{hasRecordedCall(offer) ? story.builder.recorded : story.builder.not_recorded}</p>
            <details className="astable">
              <summary>Show as a table</summary>
              <div className="tablewrap" role="region" aria-label="The 200 futures as a table" tabIndex={0}>
                <table>
                  <caption>
                    {name}: acceptance over {fan.n} futures
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">Channel</th>
                      <th scope="col">Median</th>
                      <th scope="col">Middle 80%</th>
                      <th scope="col">Within 1 point of the best</th>
                      <th scope="col">Label</th>
                    </tr>
                  </thead>
                  <tbody>
                    {fan.rows.map((row) => (
                      <tr key={row.channel}>
                        <th scope="row">{row.label}</th>
                        <td>{row.median.toFixed(1)}%</td>
                        <td>
                          {row.p10.toFixed(1)}–{row.p90.toFixed(1)}%
                        </td>
                        <td>
                          {Math.round(row.pWithin * fan.n)} of {fan.n}
                        </td>
                        <td>{labelFor(row.pWithin, doc.constants)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
            <p className="note">
              White ticks are medians; the ring marks the leading channel's middle 80%. Futures from seed {seed}: Run
              again draws 200 new ones, and the link keeps them.
            </p>
          </>
        ) : null}
        {fan && doc ? <WhomToContact block={doc.decision_b} names={names} /> : null}
        <BenchNote doc={doc} />
        {fan ? <NextChapter from={5} /> : null}
      </div>
    </section>
  );
}
