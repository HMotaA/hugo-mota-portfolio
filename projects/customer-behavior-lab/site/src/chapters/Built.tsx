/** Chapter 7, What's real, what's synthetic?: the judge's data and model card (src/content/model-card.json). Three layers kept apart,
 * every number with the file it comes from, how the work was done, and its limits. The 2010 result is left to
 * chapter 6, which frames it. Loaded lazily. */
import { Link } from "react-router";
import { chapterNumber } from "../app/chapters";
import { useSelectedType, withType } from "../app/selectedType";
import card from "../content/model-card.json";
import story from "../content/story.json";
import E6Section from "./E6";

const MARK: Record<string, string> = Object.fromEntries(card.layers.map((layer) => [layer.source, `${layer.mark} ${layer.name}`]));

export default function Built() {
  const [selected] = useSelectedType();
  return (
    <section className="ch" aria-labelledby="chapter-7">
      <div className="wrap">
        <p className="eyebrow">
          7 · <span className="q">{chapterNumber(7).title}</span>
        </p>
        <h1 id="chapter-7">{story.headlines["7"]}</h1>
        <p className="lede">{card.lede}</p>
        <ul className="layers">
          {card.layers.map((layer) => (
            <li key={layer.source} className="layer" data-source={layer.source}>
              <h2>
                <span className="chip" data-source={layer.source}>
                  {layer.mark} {layer.name}
                </span>
              </h2>
              <p>{layer.what}</p>
              <p className="note">{layer.used_for}</p>
            </li>
          ))}
        </ul>
        <h2 className="sub">The numbers, and where they come from</h2>
        <div className="tablewrap" role="region" aria-label="The numbers and their sources" tabIndex={0}>
          <table className="facts">
            <caption>Every number on this page, with its source file</caption>
            <thead>
              <tr>
                <th scope="col">What</th>
                <th scope="col">Value</th>
                <th scope="col">Layer</th>
                <th scope="col">Source</th>
              </tr>
            </thead>
            <tbody>
              {card.facts.map((fact) => (
                <tr key={fact.label}>
                  <th scope="row">{fact.label}</th>
                  <td className="val" data-label="Value">{fact.display}</td>
                  <td data-label="Layer">{MARK[fact.layer]}</td>
                  <td data-label="Source">
                    <code>{fact.file}</code>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <h2 className="sub">How it was done</h2>
        <ol className="steps">
          {card.protocol.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
        <E6Section />
        <h2 className="sub">Limits</h2>
        <ul className="limits">
          {card.limits.map((limit) => (
            <li key={limit}>{limit}</li>
          ))}
        </ul>
        <p className="next">
          {card.next} <Link to={`/trust${withType("", selected)}`}>Chapter 6: {chapterNumber(6).title}</Link>
        </p>
      </div>
    </section>
  );
}
