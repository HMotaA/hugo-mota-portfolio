// The short findings after the desk (M8, B-105): six findings in story order, each with its source document.
import { ScrollCaption, TableScroll } from "../data/TableScroll";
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
  readingWords,
  remittanceLine,
  spatialWords,
  typesLines,
  typesTitle,
  urbanPeopleLine,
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
      <Finding title={typesTitle(data.tipos)} lines={typesLines(data.tipos)} doc="results-part3-municipios.md" />
      <Finding
        title="What holds"
        lines={[
          "Four 2002 conditions met the pre-registered rule: an interval that excludes no effect (an odds ratio of 1), and the same sign in at least 80% of 200 refits that each leave out 3 departments. Checks run after the results narrow them.",
          "Holm corrects for testing 12 conditions at once. The spatial term lets neighbouring municipalities resemble each other, with neighbours drawn in two ways.",
          "The reading-error check is weak: a simulated misread has to keep each column's printed total, and none of them changed a number the models use.",
        ]}
        doc="results-part2.md"
      >
        <TableScroll labelledBy="findings-table-caption">
          <table className="findings-table">
            <ScrollCaption id="findings-table-caption">
              The four associations, per standard deviation of each condition: 58.8 km for the border distance, 26.7
              points for urban share. Within a department both usually differ by less.
            </ScrollCaption>
            <thead>
              <tr>
                <th scope="col">Condition</th>
                <th scope="col">Odds ratio (95% interval)</th>
                <th scope="col">Holm, 12 coefficients</th>
                <th scope="col">With a spatial term, twice</th>
                <th scope="col">Reading error</th>
              </tr>
            </thead>
            <tbody>
              {data.se_sostiene.map((r) => (
                <tr key={r.termino}>
                  <th scope="row">{HOLDS_WORDS[r.termino] ?? r.termino}</th>
                  <td>{oddsWords(r)}</td>
                  <td>{r.holm < HOLM_LEVEL ? "holds" : "does not hold"}</td>
                  <td>{spatialWords(r)}</td>
                  <td>{readingWords(r)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableScroll>
        <p className="findings-verdict">{everyCheckLine(data.se_sostiene)}</p>
        <p>
          A later check, not in this table, is stricter: when each department is left out in turn, all four intervals widen and none survives
          Holm. So urban share is the firmest of the four, and still only suggestive.
        </p>
        <p>{urbanPeopleLine(data.parte4)}</p>
      </Finding>
      <Finding
        title="No model beat the department's earlier emigration"
        lines={[
          ...predictionLines(data.prediccion),
          "Earlier emigration itself did not detectably beat one national rate: 0.56 points better, 95% interval −0.02 to 1.11.",
          "A municipality's own record of 2002–2007 does better: 2.04 points of error against 3.45 (exploratory, computed after). It comes from the same 2018 census, so it is not a forecast, and uneven reporting could explain part of the gain, roughly a fifth at the unevenness the census suggests.",
          "The 4 test departments, opened once afterwards and not a clean holdout, question this finding.",
        ]}
        doc="results-prediction.md"
      />
      <Finding title="Who left, year by year" lines={[part4Line(data.parte4)]} doc="results-part4.md" />
      <Finding title="The money home" lines={[remittanceLine(data.remesas)]} doc="results-part3-municipios.md" />
      <Finding title="Rebuilding the 2002 census" lines={readerLines(data.lectores)} doc="results-extraction.md" />
    </div>
  );
}
