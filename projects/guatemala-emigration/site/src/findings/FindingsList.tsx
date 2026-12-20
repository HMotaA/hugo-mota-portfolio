// The short findings after the desk (M8, B-105): six findings in story order, each with its source document.
import type { Findings } from "../data/types";
import {
  DOCS,
  everyCheckLine,
  HOLDS_WORDS,
  HOLM_LEVEL,
  oddsWords,
  part4Line,
  predictionLines,
  readerLines,
  remittanceLine,
  typesLines,
  Z_95,
} from "./words";

/** One finding: its title, its lines, and the results document it comes from. */
function Finding({ title, lines, doc, children }: { title: string; lines: string[]; doc: string; children?: React.ReactNode }) {
  return (
    <article className="finding">
      <h3>{title}</h3>
      {lines.map((l) => (
        <p key={l}>{l}</p>
      ))}
      {children}
      <p className="finding-source">
        <a href={`${DOCS}/${doc}`}>Source: {doc}</a>
      </p>
    </article>
  );
}

/** The six short findings, in story order. */
export function FindingsList({ data }: { data: Findings }) {
  return (
    <div className="findings-list">
      <Finding title="Two kinds of municipality" lines={typesLines(data.tipos)} doc="results-part3-municipios.md" />
      <Finding
        title="What holds"
        lines={[
          "Four 2002 conditions met the pre-registered rule: an interval that excludes zero, and the same sign in at least 80% of 200 refits that each leave out 3 departments. Two later checks narrow them.",
        ]}
        doc="results-part2.md"
      >
        <table className="findings-table">
          <caption>The four associations, per standard deviation of each condition</caption>
          <thead>
            <tr>
              <th scope="col">Condition</th>
              <th scope="col">Odds ratio (95% interval)</th>
              <th scope="col">Holm, 12 coefficients</th>
              <th scope="col">With a spatial term</th>
              <th scope="col">Reading error</th>
            </tr>
          </thead>
          <tbody>
            {data.se_sostiene.map((r) => (
              <tr key={r.termino}>
                <th scope="row">{HOLDS_WORDS[r.termino] ?? r.termino}</th>
                <td>{oddsWords(r)}</td>
                <td>{r.holm < HOLM_LEVEL ? "holds" : "does not hold"}</td>
                <td>{Math.abs(r.z_espacial) >= Z_95 ? "holds" : "loses its signal"}</td>
                <td>
                  held in {r.lecturas[0]} of {r.lecturas[1]} readings
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="findings-verdict">{everyCheckLine(data.se_sostiene)}</p>
      </Finding>
      <Finding
        title="Earlier emigration predicts as well as any model"
        lines={[
          ...predictionLines(data.prediccion),
          "The 4 test departments, opened once afterwards and not a clean holdout, question this finding.",
        ]}
        doc="results-prediction.md"
      />
      <Finding title="Who left, year by year" lines={[part4Line(data.parte4)]} doc="results-part4.md" />
      <Finding title="The money home" lines={[remittanceLine(data.remesas)]} doc="data-decisions.md" />
      <Finding title="Rebuilding the 2002 census" lines={readerLines(data.lectores)} doc="results-extraction.md" />
    </div>
  );
}
