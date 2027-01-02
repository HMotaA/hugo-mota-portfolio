// The short findings after the desk (M8, B-105): six findings in story order, each with its source document.
import { ScrollCaption, TableScroll } from "../data/TableScroll";
import type { Findings } from "../data/types";
import {
  DOCS,
  everyCheckLine,
  HOLDS_WORDS,
  HOLM_LEVEL,
  oddsWords,
  part4Lines,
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

// The table's headings; on phones each cell carries its own, because the rows stack.
const COLUMNS = ["Condition", "Odds ratio (95% interval)", "Corrected for 12 tests", "Allowing for neighbours, two ways", "Misread scans"] as const;

/** The six short findings, in story order. */
export function FindingsList({ data }: { data: Findings }) {
  return (
    <div className="findings-list">
      <Finding title={typesTitle(data.tipos)} lines={typesLines(data.tipos)} doc="results-part3-municipios.md" />
      <Finding
        title="Urban share: the firmest link, still only suggestive"
        lines={[
          "More urban municipalities had less emigration. This is only suggestive: part of it rests on one of the 18 departments, and it is an association, not a cause.",
          "Four 2002 conditions met the rule written before the results: an interval that does not reach “no effect” (an odds ratio of 1; below 1 means lower odds that someone left), and the same sign in at least 80% of 200 refits that each leave out 3 departments. Checks run after the results narrow them.",
          "The table corrects for testing 12 conditions at once (Holm's method), but false alarms remain. If associations differ by department, or neighbouring municipalities are alike, its intervals still gave a false alarm in 22% to 46% of simulations where the average association is zero. The rate depends on how much of each is assumed.",
          "Passing the check that lets neighbours resemble each other is weak support. We simulated places where something unmeasured was behind the whole urban association. Urban share still passed in 91% to 100% of those simulations for two kinds of unmeasured condition, and in 59% for a third, checked with only one of the two ways of choosing neighbours (computed after).",
          "The check on misread scans is weak: a simulated misread has to keep each column's printed total, and none of them changed a number the models use.",
        ]}
        doc="results-part2.md"
      >
        <TableScroll labelledBy="findings-table-caption">
          <table className="findings-table" role="table">
            <ScrollCaption id="findings-table-caption">
              The four associations, per standard deviation of each condition: 58.8 km for the border distance, 26.7
              points for urban share. Within a department both usually differ by less. The intervals assume the same
              association in every department; where it differs they are too narrow.
            </ScrollCaption>
            <thead role="rowgroup">
              <tr role="row">
                {COLUMNS.map((c) => (
                  <th scope="col" role="columnheader" key={c}>
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody role="rowgroup">
              {data.se_sostiene.map((r) => (
                <tr key={r.termino} role="row">
                  <th scope="row" role="rowheader">
                    {HOLDS_WORDS[r.termino] ?? r.termino}
                  </th>
                  {[oddsWords(r), r.holm < HOLM_LEVEL ? "holds" : "does not hold", spatialWords(r), readingWords(r)].map(
                    (words, i) => (
                      <td key={COLUMNS[i + 1]} role="cell" data-label={COLUMNS[i + 1]}>
                        {words}
                      </td>
                    ),
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </TableScroll>
        <p className="findings-verdict">{everyCheckLine(data.se_sostiene)}</p>
        <p>
          A later check, not in this table, is stricter: when each department is left out in turn, all four intervals widen and none passes
          the correction for many tests. Allowing for alike neighbours in the intervals too, no condition passes the
          correction for 12 tests (exploratory, computed after).
        </p>
        <p>
          In the table's model, 20 points more urban goes with about 20% lower odds. If the association may differ by department, 20 points more urban goes with about 15% lower odds (1% to 27%). Even that assumes that
          town and country report emigrants equally: if 20 points more urban meant 1% fewer recorded, the interval would reach “no
          association”. Two rough outside sources suggest 3% to 8% (exploratory, computed after).
        </p>
        <p>
          No row is adjusted for a municipality's own past. With its 2002–2007 record held fixed, urban share keeps its association (20 points more urban: 13% lower odds, 8% to 17%),
          the association with border distance is about half as strong on the log scale (odds ratio 0.769 instead of 0.596 per standard deviation) and the one with education changes sign (exploratory, from the same 2018 census).
        </p>
        <p>{urbanPeopleLine(data.parte4)}</p>
      </Finding>
      <Finding
        title="None of the main models predicted detectably better than earlier emigration"
        lines={[
          ...predictionLines(data.prediccion),
          "The department's own 1992–2002 emigration did not itself detectably beat one national rate: 0.56 points better, 95% interval −0.02 to 1.11.",
          "A municipality's own record of 2002–2007 does better than its department's of 1992–2002: 2.04 points of error against 3.45 (exploratory, computed after). It comes from the same 2018 census, so it is not a forecast, and uneven reporting could explain part of the gain: roughly a fifth, if reporting is as uneven as the census suggests.",
          "The finding that no model did detectably better is fragile: without one of the 18 departments, gradient boosting, refitted, gains 0.73 points (0.1 to 1.2) and passes the rule. That shows too little data, not a winner (exploratory, computed after). Gradient boosting adds up many small decision trees.",
          "With all 18 departments, no later model built on the same 2002 conditions passed the 0.5-point rule for this outcome (the best gained about 0.5, with an interval that includes zero); one passes when either of two departments is left out (exploratory, computed after).",
          "The 4 test departments, opened once afterwards, question this finding, but only weakly. There gradient boosting did better by 0.79 points, over the 0.5 set in advance. By chance alone some model would pass in 30% to 63% of groups of 4 (computed after), so this names no winner.",
          "With a municipality's own record known, the 2002 conditions do add: over the 18 departments, a model with both does 0.64 points better than the record alone (0.35 to 0.94), over the bar set in advance. It is still not a forecast, and reporting that is uneven along those conditions could look the same (exploratory, computed after).",
        ]}
        doc="results-prediction.md"
      />
      <Finding title="Who left, year by year" lines={part4Lines(data.parte4)} doc="results-part4.md" />
      <Finding title="The money home" lines={[remittanceLine(data.remesas)]} doc="results-part3-municipios.md" />
      <Finding title="Reading the printed tables of the 2002 census report" lines={readerLines(data.lectores)} doc="results-extraction.md" />
    </div>
  );
}
