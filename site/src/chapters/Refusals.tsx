/** Why a type's personas refused the example call (chapter 4): the share of each family of reasons and the top three
 * themes, each with the lever a bank could try (an untested idea). From persona.json; AI-inferred, recorded. */
import story from "../content/story.json";
import type { PersonaDoc } from "../data/schema-types";

const WORDS = story.refusals;
const THEME: Record<string, string> = WORDS.themes;
const FAMILY: Record<string, string> = WORDS.families;

export function pctWhole(share: number): string {
  return `${Math.round(share * 100)}%`;
}

export function Refusals({ summary }: { summary: PersonaDoc["types"][number]["refusals"] }) {
  if (summary.total === 0) return null;
  return (
    <section className="refusals" aria-labelledby="refusals">
      <h2 className="sub" id="refusals">
        {WORDS.title}{" "}
        <span className="chip" data-source="ai-inferred">
          ✦ AI
        </span>
      </h2>
      <p className="note">{WORDS.lede}</p>
      <ul className="families">
        {Object.entries(summary.families).map(([family, share]) => (
          <li key={family}>
            <span className="bar" style={{ width: pctWhole(share) }} aria-hidden="true" />
            <span>
              {FAMILY[family] ?? family}: <b>{pctWhole(share)}</b>
            </span>
          </li>
        ))}
      </ul>
      <p className="note">{WORDS.of.replace("{n}", summary.total.toLocaleString("en"))}</p>
      <ol className="themes">
        {summary.top.map((t) => (
          <li key={t.theme}>
            <b>{THEME[t.theme] ?? t.theme}</b> ({pctWhole(t.share)}) · {WORDS.lever}: {t.lever}
          </li>
        ))}
      </ol>
      <p className="honest">{WORDS.caveat}</p>
    </section>
  );
}
