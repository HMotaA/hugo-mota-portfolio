// Limits and method (M8, B-107): what the study cannot say, and where each part of the method is written down.
import { DOCS } from "../findings/words";
import "./limits.css";

export const PROJECT = DOCS.slice(0, -"/docs".length);

export const LIMITS: readonly string[] = [
  "It describes municipal patterns, not facts about any person or household.",
  "It shows associations, not causes: no design here isolates what made people leave.",
  "It counts households that still had someone at home in 2018. Households that left whole are not counted, so every share of households with someone who left is probably too low. Set against US survey data, the dated records miss 37% to 57% of the matching arrivals of 2010–2018, or 17% to 44% if emigrants with no declared year or not listed are counted. These are ranges over assumptions.",
  "Small places are hidden: a municipal figure needs at least 1,000 households and 10 with someone who left.",
  "The models were fitted on 18 development departments; 4 test departments were kept apart, but they were opened once for the prediction and once for Part 4, so they are not a clean holdout for anything shown here.",
  "Reading errors in the scanned 2002 report were simulated 200 times and none changed a model input, which the method made likely: it could draw only misreads that keep a column's total; the simulation does not cover the department totals, the earlier-emigration table or readings not on record.",
];

export const METHOD: readonly { path: string; text: string }[] = [
  { path: "docs/data-decisions.md", text: "Every data decision, with the number behind it" },
  { path: "docs/results-part2.md", text: "The 2002 conditions that went with leaving, and how firm each is" },
  { path: "docs/results-part3-municipios.md", text: "Why the municipalities fall into no stable types" },
  { path: "docs/results-part3-households.md", text: "Household types, and how their shares depend on the way emigrants are counted" },
  { path: "docs/results-prediction.md", text: "Predicting where people left, against the baseline" },
  { path: "docs/results-part4.md", text: "Who left, year by year" },
  { path: "docs/results-extraction.md", text: "Rebuilding the 2002 census from its scans" },
  { path: "docs/results-error-budget.md", text: "How much reading errors could move the results" },
  { path: "docs/results-agent.md", text: "The assistant's sealed run and its scores" },
  { path: "docs/how-the-coder-was-judged.md", text: "How the code written by a local model was judged" },
  { path: "src/suppress.py", text: "The publication rule, as code" },
];

/** The closing section: the study's limits as a list, then one link per method document. */
export function Limits() {
  return (
    <section id="limits" className="limits" aria-labelledby="limits-heading">
      <h2 id="limits-heading">Limits and method</h2>
      <h3>What the study cannot say</h3>
      <ul className="limits-list">
        {LIMITS.map((l) => (
          <li key={l}>{l}</li>
        ))}
      </ul>
      <h3>How it was built</h3>
      <p className="limits-lead">
        The rules for each test were committed before its results were read, with the exceptions disclosed in the
        documents below; later changes are dated amendments, and results computed afterwards are labelled as such.
      </p>
      <ul className="limits-method">
        {METHOD.map((m) => (
          <li key={m.path}>
            <a href={`${PROJECT}/${m.path}`}>{m.text}</a>
          </li>
        ))}
      </ul>
    </section>
  );
}
