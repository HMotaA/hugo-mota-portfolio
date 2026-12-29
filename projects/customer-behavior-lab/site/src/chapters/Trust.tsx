/** Chapter 6, Did the algorithm hold up a year later?: the algorithm on 2010 by the locked rules, type by type; what the AI layer adds, as a
 * separate layer (the owner's framing); the 2008-09 checks, with E1; what it means. Loaded lazily. */
import { chapterNumber } from "../app/chapters";
import { NextChapter } from "../app/NextChapter";
import story from "../content/story.json";
import { useEvidenceData } from "../data/evidenceData";
import { useTypesData } from "../data/typesData";
import { CalibrationChart, LevelChart, PerTypeChart, SystemKey } from "./TrustCharts";
import {
  cellRows, combinedLine, e1Lines, pct, ruleLines, secondLookLine, systemName, SYSTEM_ORDER, WORDS, type RuleLine,
} from "./trustView";

const STOPPED: Record<string, string> = story.persona.stopped;

function Rules({ lines }: { lines: readonly RuleLine[] }) {
  return (
    <ul className="rules">
      {lines.map((line) => (
        <li key={line.rule}>
          <span className={`rbadge ${line.passes === null ? "result" : line.passes ? "pass" : "miss"}`}>
            {line.passes === null ? "Result" : line.passes ? "Pass" : "Miss"}
          </span>
          <b>{line.rule}.</b> {line.text}
        </li>
      ))}
    </ul>
  );
}

const yesNo = (passes: boolean) => (passes ? "pass" : "miss");

type Example = NonNullable<ReturnType<typeof useEvidenceData>["data"]>["ai_layer"]["examples"][number];

/** One persona answer the algorithm got wrong or right: the algorithm's chance, what really happened, the persona's words. */
function example(e: Example) {
  return (
    <li key={e.thought}>
      <p className="meta">
        The algorithm: {pct(e.forest_p)} chance · really: {e.cell === "likely-no" ? "said no" : "said yes"} · the
        persona: {STOPPED[e.stopped_at]}
      </p>
      <blockquote>“{e.thought}”</blockquote>
    </li>
  );
}

/** The three locked rules at a glance, before the detail: what each rule tested, and pass or miss. */
function Scoreboard({ lines }: { lines: readonly RuleLine[] }) {
  return (
    <ul className="scoreboard" aria-label="The 2010 test at a glance">
      {lines
        .filter((line) => line.passes !== null)
        .map((line) => (
          <li key={line.rule}>
            <span className="what">{line.rule}</span>
            <span className="verdict6">{line.passes ? "Pass" : "Miss"}</span>
            <span className="why6">{WORDS.glance[line.rule as keyof typeof WORDS.glance]}</span>
          </li>
        ))}
    </ul>
  );
}

export default function Trust() {
  const evidence = useEvidenceData();
  const doc = evidence.data;
  const types = useTypesData();
  const names: Record<number, string> = Object.fromEntries((types.data?.types ?? []).map((t) => [t.type_id, t.name]));

  return (
    <section className="ch" aria-labelledby="chapter-6">
      <div className="wrap">
        <p className="eyebrow">
          6 · <span className="q">{chapterNumber(6).title}</span>
        </p>
        <h1 id="chapter-6">
          {WORDS.h1}{" "}
          <span className="chip" data-source="real">
            ● Real
          </span>
        </h1>
        {WORDS.lede.map((text) => (
          <p key={text} className="lede">
            {text}
          </p>
        ))}
        {evidence.error ? <p className="note">The data could not load: {evidence.error}</p> : null}
        {!doc && !evidence.error ? <p className="note">Loading the results…</p> : null}
        {doc ? (
          <>
            <Scoreboard lines={ruleLines(doc)} />
            <h2 className="sub">{WORDS.rules_title}</h2>
            <Rules lines={ruleLines(doc)} />
            <figure className="tfig" tabIndex={0} aria-label={WORDS.chart_title}>
              <figcaption className="eyebrow">{WORDS.chart_title}</figcaption>
              <LevelChart e8={doc.e8} />
            </figure>
            <details className="more">
            <summary>{WORDS.results_more}</summary>
            <div className="tablewrap" role="region" aria-label="The 2010 results by system" tabIndex={0}>
              <table className="results">
                <caption>The 2010 results, {doc.e8.n.toLocaleString("en")} customers</caption>
                <thead>
                  <tr>
                    <th scope="col">System</th>
                    <th scope="col">Predicted</th>
                    <th scope="col">Level</th>
                    <th scope="col">Ranking</th>
                    <th scope="col">Type order</th>
                    <th scope="col">Type error</th>
                    <th scope="col">Log-loss (lower is better)</th>
                  </tr>
                </thead>
                <tbody>
                  {SYSTEM_ORDER.map((id) => {
                    const s = doc.e8.systems.find((x) => x.id === id);
                    if (!s) return null;
                    return (
                      <tr key={id}>
                        <th scope="row">{systemName(id)}</th>
                        <td data-label="Predicted">{pct(s.predicted)}</td>
                        <td data-label="Level">{s.level_label}</td>
                        <td data-label="Ranking">{s.auc.toFixed(3)} ({yesNo(s.auc_passes)})</td>
                        <td data-label="Type order">{s.spearman.toFixed(2)} ({yesNo(s.spearman_passes)})</td>
                        <td data-label="Type error">{(s.median_error * 100).toFixed(1)} pts ({yesNo(s.median_error_passes)})</td>
                        <td data-label="Log-loss (lower is better)">{s.log_loss.toFixed(3)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            </details>

            <h2 className="sub">{WORDS.per_type_title}</h2>
            <p className="note">{WORDS.per_type_note}</p>
            <figure className="tfig" tabIndex={0} aria-label={WORDS.per_type_title}>
              <PerTypeChart e8={doc.e8} names={names} />
              <SystemKey />
            </figure>

            <h2 className="sub">
              {WORDS.ai_title}{" "}
              <span className="chip" data-source="ai-inferred">
                ✦ AI
              </span>
            </h2>
            <p className="lede">{WORDS.ai_lede}</p>
            <details className="more">
            <summary>{WORDS.ai_more}</summary>
            <div className="tablewrap" role="region" aria-label={WORDS.ai_table_title} tabIndex={0}>
              <table className="results cells">
                <caption>{WORDS.ai_table_title}</caption>
                <thead>
                  <tr>
                    <th scope="col">The algorithm called</th>
                    <th scope="col">What happened</th>
                    <th scope="col">Customers</th>
                    <th scope="col">The persona disagreed</th>
                  </tr>
                </thead>
                <tbody>
                  {cellRows(doc.ai_layer.cells).map((row) => (
                    <tr key={`${row.called}-${row.happened}`}>
                      <th scope="row">{row.called}</th>
                      <td data-label="What happened">{row.happened}</td>
                      <td data-label="Customers">{row.n.toLocaleString("en")}</td>
                      <td data-label="The persona disagreed">{row.disagreed}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="note">{WORDS.ai_cuts}</p>
            </details>
            <ul className="value">
              <li>{WORDS.ai_value[0]}</li>
              <li>{secondLookLine(doc.ai_layer.cells)}</li>
              {WORDS.ai_value.slice(1).map((text) => (
                <li key={text}>{text}</li>
              ))}
            </ul>
            <p className="honest">{WORDS.ai_limit}</p>
            <h3 className="sub3">{WORDS.ai_examples_title}</h3>
            <ul className="examples">{doc.ai_layer.examples.slice(0, 2).map(example)}</ul>
            {doc.ai_layer.examples.length > 2 ? (
              <details className="more">
                <summary>{WORDS.more_examples.replace("{n}", String(doc.ai_layer.examples.length - 2))}</summary>
                <ul className="examples">{doc.ai_layer.examples.slice(2).map(example)}</ul>
              </details>
            ) : null}
            <p className="note">{combinedLine(doc.ai_layer.combined)}</p>

            <details className="more">
            <summary>{WORDS.before_title}</summary>
            <p className="note">
              Held out while tuning (5 folds): ranking {doc.held_out.auc.toFixed(3)}. The test block,{" "}
              {doc.e1.n.toLocaleString("en")} customers set aside before any model was built and opened once:
            </p>
            <Rules lines={e1Lines(doc.e1)} />
            <figure className="tfig" tabIndex={0} aria-label={WORDS.calibration_title}>
              <figcaption className="eyebrow">{WORDS.calibration_title}</figcaption>
              <CalibrationChart heldOut={doc.held_out.calibration} testBlock={doc.e1.calibration} />
            </figure>
            <p className="note">{WORDS.simulator}</p>
            <p className="note">{WORDS.answer_key}</p>
            </details>

            <h2 className="sub">What it means</h2>
            <ul className="meaning">
              {WORDS.meaning.map((text) => (
                <li key={text}>{text}</li>
              ))}
            </ul>
          </>
        ) : null}
        {doc ? <NextChapter from={6} /> : null}
      </div>
    </section>
  );
}
