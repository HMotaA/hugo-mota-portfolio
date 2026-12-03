# Brief B-043: chapter 7 page, the model card (exact-code brief: the text is the judge's)

## Goal
Replace chapter 7's placeholder with the page that renders the judge's model card
(`site/src/content/model-card.json`, already written; you never edit it). The tests in `site/tests/chapter7.test.tsx`
and `site/tests/app-state.test.tsx` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/chapter7.test.tsx`. **Do not open any other file**: everything you need is below. Don't `cd`.

## 1. Replace the whole of `site/src/chapters/Built.tsx` with exactly this
(It is an 8-line placeholder now; replacing it whole is intended here.)
```tsx
/** Chapter 7, How it's built: the judge's data and model card (src/content/model-card.json). Three layers kept apart,
 * every number with the file it comes from, how the work was done, and its limits. The 2010 result is left to
 * chapter 6, which frames it. Loaded lazily. */
import { Link } from "react-router";
import card from "../content/model-card.json";

const MARK: Record<string, string> = Object.fromEntries(card.layers.map((layer) => [layer.source, `${layer.mark} ${layer.name}`]));

export default function Built() {
  return (
    <section className="ch" aria-labelledby="chapter-7">
      <div className="wrap">
        <p className="eyebrow">
          7 · <span className="q">What's real, what's synthetic?</span>
        </p>
        <h1 id="chapter-7">How it's built</h1>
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
                  <td className="val">{fact.display}</td>
                  <td>{MARK[fact.layer]}</td>
                  <td>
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
        <h2 className="sub">Limits</h2>
        <ul className="limits">
          {card.limits.map((limit) => (
            <li key={limit}>{limit}</li>
          ))}
        </ul>
        <p className="next">
          {card.next} <Link to="/trust">Chapter 6, coming in M6</Link>.
        </p>
      </div>
    </section>
  );
}
```

## 2. `site/src/app/chapters.ts`: chapter 7 is built
In the `CHAPTERS` list, change chapter 7's `arrives: "v0.1"` to `arrives: null`. Change nothing else.

## 3. `site/src/styles.css`: append exactly this block at the end
```css

/* chapter 7: the model card */
.layers { list-style: none; margin: 0 0 36px; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px }
.layer { background: var(--panel); border-radius: 14px; padding: 16px 18px; display: grid; gap: 8px; align-content: start }
.layer h2 { margin: 0; font-size: 1rem }
.layer p { margin: 0; max-width: 60ch }
.chip[data-source="real"] { border-style: solid } .chip[data-source="synthetic"] { border-style: dashed } .chip[data-source="ai-inferred"] { border-style: dotted }
.sub { font: 700 1.25rem/1.2 var(--font-display); letter-spacing: -0.01em; margin: 32px 0 12px }
.tablewrap { overflow-x: auto; max-width: 900px }
.facts { border-collapse: collapse; font-variant-numeric: tabular-nums; width: 100% }
.facts caption { text-align: left; color: var(--dust); padding-bottom: 8px }
.facts th, .facts td { text-align: left; vertical-align: top; padding: 6px 14px 6px 0; border-bottom: 1px solid var(--rule) }
.facts thead th { color: var(--dust); font: 500 12px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em }
.facts tbody th { font-weight: 400 }
.facts .val { font: 500 14px var(--font-data); white-space: nowrap }
.facts td { white-space: nowrap; color: var(--dust) }
.facts code { font: 12px var(--font-data) }
.steps, .limits { max-width: 72ch; padding-left: 1.3em; display: grid; gap: 8px; margin: 0 }
.next { font-family: var(--font-display); font-size: 1.1rem; max-width: 60ch; margin: 36px 0 0 }
.next a { color: var(--accent) }
```

## How to work
- Write the page with the write tool, exactly as given; make the other two changes with small edits. Run commands
  from the current folder.
- If a check fails, compare your file with the brief and fix the difference with a small targeted edit.

## Rules
- Only these three files. No new dependencies. No `console`, no non-null assertions.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
