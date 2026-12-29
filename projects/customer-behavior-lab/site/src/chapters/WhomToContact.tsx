/** Whom to contact (decision B, chapter 5): a value-to-cost slider, and for each type contact or not, how many of the
 * 20 forests agree and the type's break-even ratio (no Robust/Leaning label here: on this page that word means the
 * futures of the chart above, M7 A2). Real data (standardized); the ratio is illustrative. */
import { useMemo, useState } from "react";
import story from "../content/story.json";
import type { EngineDoc } from "../data/schema-types";
import { decide, positionOf, ratioAt } from "../engine/decisionB";

const WORDS = story.contact;
/** 10: inside the types' break-even range (3 to 16), so the default shows a real split; 20 would contact everyone. */
const DEFAULT_RATIO = 10;

export function WhomToContact({ block, names }: { block: EngineDoc["decision_b"]; names: Record<number, string> }) {
  const [position, setPosition] = useState(positionOf(DEFAULT_RATIO));
  const ratio = ratioAt(position);
  const rows = useMemo(() => decide(block.rates, ratio, block.robust, block.leaning), [block, ratio]);
  return (
    <section className="contact" aria-labelledby="whom">
      <h2 className="sub" id="whom">
        {WORDS.title}{" "}
        <span className="chip" data-source="real">
          ● Real model, standardized
        </span>
      </h2>
      <p className="note">{WORDS.lede}</p>
      <label className="ratio">
        <span>{WORDS.slider.replace("{r}", String(ratio))}</span>
        <input type="range" min={0} max={1000} step={1} value={position} onChange={(e) => setPosition(Number(e.target.value))} />
        <span className="note">{WORDS.illustrative}</span>
      </label>
      <ul className="decisions">
        {rows.map((row) => (
          <li key={row.type_id} className={row.contact ? "yes" : "no"}>
            <span className="num" style={{ background: `var(--type-${row.type_id})` }}>{row.type_id}</span>
            <span className="tname">{names[row.type_id] ?? `Type ${row.type_id}`}</span>
            <b>{row.contact ? WORDS.contact : WORDS.skip}</b>
            <span className="meta">
              {WORDS.agree.replace("{n}", String(Math.round(row.agree * 20)))} ·{" "}
              {WORDS.break_even.replace("{r}", row.breakEven.toFixed(1))}
            </span>
          </li>
        ))}
      </ul>
      <p className="honest">{WORDS.caveat}</p>
    </section>
  );
}
