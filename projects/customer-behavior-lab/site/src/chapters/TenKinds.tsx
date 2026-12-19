/** Chapter 2, Who says yes?: each type as 100 real customers, a filled figure for each who said yes. Picking a
 * card chooses the type for every chapter (?type=). A table gives the same numbers for screen readers and keyboards. */
import { chapterNumber } from "../app/chapters";
import { NextChapter } from "../app/NextChapter";
import { useSelectedType } from "../app/selectedType";
import { useSiteData } from "../data/useSiteData";
import { figures, galleryOrder, timesAsOften } from "./gallery";
import { inHundred } from "./TypeList";

export function TenKinds() {
  const { data, error } = useSiteData();
  const [selected, select] = useSelectedType();
  const types = data ? galleryOrder(data.types.types) : [];

  return (
    <section className="ch" aria-labelledby="chapter-2">
      <div className="wrap">
        <p className="eyebrow">
          2 · <span className="q">{chapterNumber(2).title}</span>
        </p>
        <h1 id="chapter-2">
          {data ? `Some types say yes ${timesAsOften(data.types.types)} times as often as others.` : "Who says yes?"}
        </h1>
        <p className="lede">
          Each type as 100 of its real customers; a filled figure said yes. <span className="chip">● Real</span> Types
          are found in the data (latent class analysis on age, job, family, education, loans and past campaigns). Pick
          one: it stays picked in every chapter.
        </p>
        {error ? <p className="note">The data could not load: {error}</p> : null}
        {!data && !error ? <p className="note">Loading the customers…</p> : null}
        <div className="gallery">
          {types.map((t) => (
            <button
              key={t.type_id}
              type="button"
              className="tcard"
              data-type={t.type_id}
              aria-pressed={selected === t.type_id}
              onClick={() => select(selected === t.type_id ? null : t.type_id)}
            >
              <span className="figs" aria-hidden="true">
                {figures(t.customers).map((c) => (
                  <i key={c.customer_id} className={c.real.said_yes ? "fig yes" : "fig no"} />
                ))}
              </span>
              <span className="tname">
                <span className="num" data-type={t.type_id} aria-hidden="true">
                  {t.type_id}
                </span>{" "}
                {t.name}
              </span>
              <span className="tmeta">
                {inHundred(t.yes_rate)} in 100 said yes · {t.size.toLocaleString("en")} people
              </span>
            </button>
          ))}
        </div>
        {data ? (
          <details className="astable">
            <summary>Show as a table</summary>
            <table>
              <caption>The ten customer types, real customers of 2008–09</caption>
              <thead>
                <tr>
                  <th scope="col">Type</th>
                  <th scope="col">People</th>
                  <th scope="col">Said yes, in 100</th>
                </tr>
              </thead>
              <tbody>
                {types.map((t) => (
                  <tr key={t.type_id}>
                    <th scope="row">
                      {t.type_id} · {t.name}
                    </th>
                    <td>{t.size.toLocaleString("en")}</td>
                    <td>{inHundred(t.yes_rate)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="note">{data.types.sampling.rule}</p>
          </details>
        ) : null}
        {data ? <NextChapter from={2} /> : null}
      </div>
    </section>
  );
}
