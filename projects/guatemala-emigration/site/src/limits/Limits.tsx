// Limits and method (M8, B-107): what the study cannot say, and where each part of the method is written down.
import { DOCS } from "../findings/words";
import "./limits.css";

export const PROJECT = DOCS.slice(0, -"/docs".length);

export const LIMITS: readonly string[] = [
  "It describes municipal patterns, not facts about any person or household.",
  "It shows associations, not causes: no design here isolates what made people leave.",
  "It counts households that still had someone at home in 2018. Households that left whole are not counted, so every share of households with someone who left is probably too low. Set against one US survey, the dated records miss 37% to 57% of the matching arrivals of 2010–2018, or 17% to 44% if emigrants with no declared year or not listed are counted. These are ranges over assumptions.",
  "Small places are hidden: a municipal figure needs at least 1,000 households and 10 with someone who left.",
  "The models were fitted on 18 departments; 4 more were kept apart to test them, but those were opened once for the prediction and once for the yearly rates, so they are not a clean test of anything shown here.",
  "Reading errors in the scanned 2002 report were simulated 200 times and none changed a model input, which the method made likely: it could draw only misreads that keep a column's total; the simulation does not cover the department totals, the earlier-emigration table or readings not on record.",
];

export const METHOD: readonly { path: string; text: string }[] = [
  { path: "docs/checks/rules-audit/README.md", text: "The audit of the study's own rules, and where it did not follow them" },
  { path: "docs/checks/open_fails.json", text: "The audit checks that stay failed, and what may not be claimed because of each" },
  { path: "docs/data-decisions.md", text: "Every data decision, with the number behind it" },
  { path: "docs/results-part2.md", text: "The 2002 conditions that went with leaving, and how firm each is" },
  { path: "docs/results-part3-municipios.md", text: "Why the municipalities fall into no stable types" },
  { path: "docs/results-part3-households.md", text: "Household types, and how their shares depend on the way emigrants are counted" },
  { path: "docs/results-prediction.md", text: "Predicting where people left, against the baseline" },
  { path: "docs/results-part4.md", text: "Who left, year by year" },
  { path: "docs/results-extraction.md", text: "Reading the printed tables of the 2002 census report from its scans" },
  { path: "docs/results-error-budget.md", text: "How much reading errors could move the results" },
  { path: "docs/results-agent.md", text: "The assistant's one run on closed questions, and its scores" },
  { path: "docs/how-the-coder-was-judged.md", text: "Who wrote the code, and how the local model's part was judged" },
  { path: "src/suppress.py", text: "The publication rule, as code" },
];

// Who did what, in the words of docs/how-the-coder-was-judged.md.
export const ROLE =
  "Qwen, an AI model run locally, wrote most of the study's main code until 26 December 2026. Claude Code, another AI, wrote the plans and the tests, judged every Qwen result, and has written all new code since, including most of the check scripts.";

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
        The study&apos;s own audit of 26 December 2026 found each rule it checked committed before its results, and lists
        the exceptions. The order of commits (saved versions) cannot show a run that was made and never saved. For
        11 later checks (26 to 29 December) and those since then, the public history cannot show which came first, the
        rule or the result. Later changes are dated
        amendments, and results computed afterwards are labelled as such.
      </p>
      <p className="limits-fails">
        Six audit checks stay failed, five because a log is missing or proves nothing. So no log proves that the 4 test
        departments were opened only once for the yearly rates, or the assistant&apos;s closed questions only once.
      </p>
      <ul className="limits-method">
        {METHOD.map((m) => (
          <li key={m.path}>
            <a href={`${PROJECT}/${m.path}`}>{m.text}</a>
          </li>
        ))}
      </ul>
      <p className="limits-role">{ROLE}</p>
    </section>
  );
}
