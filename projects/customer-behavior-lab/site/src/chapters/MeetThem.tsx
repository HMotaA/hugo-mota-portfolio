/** Chapter 1, Who are the customers?: the galaxy of 31,294 real customers, with the type list as its keyboard and no-3D twin. */
import { useMemo, useState } from "react";
import { Link } from "react-router";
import { chapterNumber } from "../app/chapters";
import { NextChapter } from "../app/NextChapter";
import { useSelectedType, withType } from "../app/selectedType";
import story from "../content/story.json";
import { useSiteData } from "../data/useSiteData";
import { hasWebGL } from "../galaxy/webgl";
import { GalaxyCanvas } from "./GalaxyCanvas";
import { inHundred, TypeList } from "./TypeList";

/** The sentence under the galaxy: all types, or the chosen one's size and yes-rate. */
export function readout(types: { type_id: number; name: string; size: number; yes_rate: number }[], selected: number | null): string {
  const t = types.find((x) => x.type_id === selected);
  if (!t) return "Ten customer types from real data. Pick one to light it up.";
  return `${t.name}: ${t.size.toLocaleString("en")} customers; ${inHundred(t.yes_rate)} in 100 said yes.`;
}

export function MeetThem() {
  const { data, error } = useSiteData();
  const [selected, select] = useSelectedType();
  const [webgl] = useState(() => hasWebGL());
  const reducedMotion = useMemo(() => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false, []);
  const names = useMemo(() => data?.types.types.map((t) => t.name) ?? [], [data]);

  return (
    <section className="meet" aria-labelledby="chapter-1">
      <div className="stage">
        {data && webgl ? (
          <GalaxyCanvas galaxy={data.galaxy} names={names} selected={selected} onSelect={select} reducedMotion={reducedMotion} />
        ) : null}
        <div className="copy">
          <div className="inner">
            <p className="eyebrow">
              1 · <span className="q">{chapterNumber(1).title}</span>
            </p>
            <h1 id="chapter-1">31,294 customers. Ten kinds of people.</h1>
            <p className="lede">
              Each point in this galaxy is one customer of a Portuguese bank, <span className="nowrap">2008–09</span>. The higher a type floats, the more
              likely its people were to say yes to a savings offer. The bright ones did. <span className="chip">● Real</span>
            </p>
          </div>
        </div>
      </div>
      <div className="wrap dock">
        <p className="result1">
          {story.meet.result} <Link to={`/trust${withType("", selected)}`}>{story.meet.to_trust}</Link> ·{" "}
          <Link to={`/try${withType("", selected)}`}>{story.meet.to_contact}</Link>
        </p>
        <p className="readout" aria-live="polite">
          {data ? readout(data.types.types, selected) : error ? `The data could not load: ${error}` : "Loading the customers…"}
        </p>
        {!webgl ? <p className="note">This browser can't show the 3D view; the list below has the same ten types.</p> : null}
        {data ? <TypeList types={data.types.types} selected={selected} onSelect={select} /> : null}
        {data ? <NextChapter from={1} /> : null}
      </div>
    </section>
  );
}
