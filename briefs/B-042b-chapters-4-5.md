# Brief B-042b: chapters 4 and 5 pages (exact-code brief: the wording is the judge's)

## Goal
Replace the placeholders of chapters 4 and 5 with their pages: the rivers (chapter 4) and the 200 futures with the
verdict, a table and Run again (chapter 5). The tests in `site/tests/chapters45.test.tsx`, `site/tests/app.test.tsx`
and `site/tests/app-state.test.tsx` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/chapters45.test.tsx`. **Do not open any other file**: everything you need is below. Don't `cd`.

## 1. Replace the whole of `site/src/chapters/Why.tsx` with exactly this
(This file is an 8-line placeholder now; replacing it whole is intended here.)
```tsx
/** Chapter 4, Why they say yes or no: for the chosen type and the story's example offer, out of 100 contacted on each
 * channel, how many open the message and how many say yes (the rivers), averaged over the engine's 200 futures.
 * Loaded lazily with the engine data. */
import { useMemo } from "react";
import { useSelectedType } from "../app/selectedType";
import { useEngineData } from "../data/engineData";
import { useSiteData } from "../data/useSiteData";
import { runCached } from "../engine/run";
import { riverRows } from "./rivers";
import { RiversChart } from "./RiversChart";
import { shownType, TypePicker } from "./TypePicker";

export default function Why() {
  const site = useSiteData();
  const engine = useEngineData();
  const [selected, select] = useSelectedType();
  const types = site.data?.types.types ?? [];
  const type = shownType(selected, types);
  const name = types.find((t) => t.type_id === type)?.name ?? `Type ${type}`;
  const doc = engine.data;
  const rows = useMemo(() => (doc ? riverRows(runCached(doc, doc.constants.seed), doc, type - 1) : null), [doc, type]);
  const error = site.error ?? engine.error;

  return (
    <section className="ch" aria-labelledby="chapter-4">
      <div className="wrap">
        <p className="eyebrow">
          4 · <span className="q">Where does the offer lose people?</span>
        </p>
        <h1 id="chapter-4">
          Who opens the message, and who says yes <span className="chip syn">◇ Synthetic</span>
        </h1>
        <p className="lede">
          <b>{name}</b>
          {selected === null ? " (the type that says yes most often; pick another below)" : ""}: out of 100 contacted on
          each channel with a plain 3-month offer at 2%, sent after payday, how many open the message and how many say
          yes. The message history is simulated, so these numbers show the method, not real behaviour.
        </p>
        {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
        {error ? <p className="note">The data could not load: {error}</p> : null}
        {!rows && !error ? <p className="note">Loading the engine…</p> : null}
        {rows ? <RiversChart rows={rows} type={type} /> : null}
        {rows ? (
          <p className="note">
            Averages over the engine's 200 possible futures. Yes on a call-back counts people who never opened the
            message but said yes when the bank called. What the AI personas say about this offer, and why some refuse,
            arrives in M5.
          </p>
        ) : null}
      </div>
    </section>
  );
}
```

## 2. Replace the whole of `site/src/chapters/Try.tsx` with exactly this
(Also an 8-line placeholder now.)
```tsx
/** Chapter 5, Try it: decision A for the chosen type and the story's example offer. 200 possible futures per channel
 * (one dot each), the medians, the leading channel and how sure it is. Run again draws 200 new futures and keeps them
 * in the link (?seed=). Loaded lazily with the engine data. */
import { useMemo } from "react";
import { useSeed } from "../app/seed";
import { useSelectedType } from "../app/selectedType";
import { useEngineData } from "../data/engineData";
import { useSiteData } from "../data/useSiteData";
import { runCached } from "../engine/run";
import { labelFor } from "../engine/summary";
import { fanData, verdictText } from "./fan";
import { FanChart } from "./FanChart";
import { shownType, TypePicker } from "./TypePicker";

export default function Try() {
  const site = useSiteData();
  const engine = useEngineData();
  const [selected, select] = useSelectedType();
  const doc = engine.data;
  const [seed, runAgain] = useSeed(doc?.constants.seed ?? 0);
  const reducedMotion = useMemo(() => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false, []);
  const types = site.data?.types.types ?? [];
  const type = shownType(selected, types);
  const name = types.find((t) => t.type_id === type)?.name ?? `Type ${type}`;
  const fan = useMemo(() => (doc ? fanData(runCached(doc, seed), doc, type - 1) : null), [doc, seed, type]);
  const error = site.error ?? engine.error;

  return (
    <section className="ch" aria-labelledby="chapter-5">
      <div className="wrap">
        <p className="eyebrow">
          5 · <span className="q">What would my offer do?</span>
        </p>
        <h1 id="chapter-5">
          How to reach this type: 200 possible futures <span className="chip syn">◇ Synthetic</span>
        </h1>
        <p className="lede">
          One offer (plain, 3 months, 2%, sent after payday), four channels, and 200 possible futures drawn from the
          simulated message history. Each dot is one future's acceptance rate. The label says how often the leading
          channel stays within 1 point of the best: <b>Robust</b> (80% of futures or more), <b>Leaning</b> (50–80%),
          <b> Depends on assumptions</b> (under 50%). The numbers show the method, not real behaviour. Whom to call
          (decision B) and building your own offer arrive in M5.
        </p>
        <div className="controls">
          {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
          <button type="button" className="btn" onClick={runAgain} disabled={!fan}>
            Run again
          </button>
        </div>
        {error ? <p className="note">The data could not load: {error}</p> : null}
        {!fan && !error ? <p className="note">Loading the engine…</p> : null}
        {fan && doc ? (
          <>
            <div className="fanfig">
              <FanChart
                fan={fan}
                type={type}
                reducedMotion={reducedMotion}
                label={`${fan.n} possible futures of the acceptance rate on each channel for ${name}. The table below gives the numbers.`}
              />
            </div>
            <p className="verdict" aria-live="polite">
              {verdictText(fan, name)}.
            </p>
            <details className="astable">
              <summary>Show as a table</summary>
              <table>
                <caption>
                  {name}: acceptance over {fan.n} futures
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Channel</th>
                    <th scope="col">Median</th>
                    <th scope="col">Middle 80%</th>
                    <th scope="col">Within 1 point of the best</th>
                    <th scope="col">Label</th>
                  </tr>
                </thead>
                <tbody>
                  {fan.rows.map((row) => (
                    <tr key={row.channel}>
                      <th scope="row">{row.label}</th>
                      <td>{row.median.toFixed(1)}%</td>
                      <td>
                        {row.p10.toFixed(1)}–{row.p90.toFixed(1)}%
                      </td>
                      <td>{Math.round(row.pWithin * 100)}% of futures</td>
                      <td>{labelFor(row.pWithin, doc.constants)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
            <p className="note">
              White ticks are medians; the ring marks the leading channel's middle 80%. Futures from seed {seed}: Run
              again draws 200 new ones, and the link keeps them.
            </p>
          </>
        ) : null}
      </div>
    </section>
  );
}
```

## 3. `site/src/app/chapters.ts`: chapters 4 and 5 are built
In the `CHAPTERS` list, change `arrives: "M4"` (chapter 4) and `arrives: "M4–M5"` (chapter 5) to `arrives: null`.
Change nothing else.

## 4. `site/src/styles.css`: two edits and one appended block
- In the line starting `.river .lab {`, add `; white-space: nowrap` before the closing ` }`, so it ends
  `letter-spacing: 0.04em; white-space: nowrap }`.
- Replace the line
  `@media (max-width: 480px) { .river { grid-template-columns: 64px minmax(0, 1fr) 48px; gap: 8px } }` with
  `@media (max-width: 480px) { .river { grid-template-columns: 80px minmax(0, 1fr) 44px; gap: 8px } }`
- Append exactly this block at the end of the file:
```css

/* chapters 4 and 5: badges in headings, controls, the verdict */
h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
.chip.syn { border-style: dashed }
.controls { display: flex; flex-wrap: wrap; align-items: end; gap: 12px 16px; margin: 0 0 16px }
.picker { display: grid; justify-items: start; gap: 6px; margin: 0 0 16px }
.controls .picker { margin: 0 }
.picker select { font: 500 14px var(--font-body); color: var(--star); background: var(--panel); border: 1px solid var(--rule); border-radius: 10px; padding: 8px 10px; max-width: 100% }
.btn { font: 600 14px var(--font-body); color: var(--night); background: var(--accent); border: 0; border-radius: 999px; padding: 9px 18px; cursor: pointer }
.btn:disabled { opacity: 0.5; cursor: default }
.verdict { font-family: var(--font-display); font-size: clamp(1.05rem, 2vw, 1.3rem); line-height: 1.3; max-width: 52ch; margin: 0 0 14px; text-wrap: balance }
.ch .note { max-width: 72ch }
```

## How to work
- Write the two pages with the write tool, exactly as given; make the other changes with small edits. Run commands
  from the current folder.
- If a check fails, compare your file with the brief and fix the difference with a small targeted edit.

## Rules
- Only these four files. No new dependencies. No `console`, no non-null assertions.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
