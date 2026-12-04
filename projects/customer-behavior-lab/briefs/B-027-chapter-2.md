# Brief B-027: chapter 2, ten kinds of people (spec brief for the page, exact styles)

## Goal
1. Create `site/src/chapters/TenKinds.tsx` (spec below).
2. Append the CSS block below to the end of `site/src/styles.css` (one blank line before it), exactly.
3. In `site/src/styles.css`, add one rule right after the line `section.ch { padding-block: 72px 24px }`:
   `section.ch h1 { font-size: clamp(1.7rem, 4vw, 2.8rem); line-height: 1.02; max-width: 20ch }`
4. In `site/src/App.tsx`, route `/types` to the new page (two small edits, below).

The tests in `site/tests/chapter2.test.tsx`, `site/tests/app.test.tsx` and all other tests must pass. **Do not edit any
test.**

## Files to read (only these)
- `site/tests/chapter2.test.tsx`
- `site/src/App.tsx` (you edit it)
- **Do not open any other file.** The page uses: `useSelectedType` (`../app/selectedType`, returns
  `[selected: number | null, select: (id: number | null) => void]`), `useSiteData` (`../data/useSiteData`, returns
  `{ data, error }`; `data.types.types` is the ten types and `data.types.sampling.rule` the sampling sentence),
  `figures`, `galleryOrder`, `timesAsOften` (`./gallery`, you wrote them) and `inHundred` (`./TypeList`).
  Don't `cd`. Don't run `npm install`.

## Context
Chapter 2 shows each persona type as 100 of its real customers, a filled figure for each who said yes, so the filled
count equals the printed rate. Picking a card chooses that type for every chapter (`?type=`). A table under a
"Show as a table" toggle gives the same numbers for screen readers and keyboards.

## 1. `site/src/chapters/TenKinds.tsx`
Write the page with this structure and these exact texts (the tests check them):
```tsx
/** Chapter 2, Ten kinds of people: each type as 100 real customers, a filled figure for each who said yes. Picking a
 * card chooses the type for every chapter (?type=). A table gives the same numbers for screen readers and keyboards. */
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
          2 · <span className="q">Who says yes?</span>
        </p>
        <h1 id="chapter-2">
          {data ? `Some groups say yes ${timesAsOften(data.types.types)} times as often as others.` : "Who says yes?"}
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
              <caption>The ten persona types, real customers of 2008–09</caption>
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
          </details>
        ) : null}
        {data ? <p className="note">{data.types.sampling.rule}</p> : null}
      </div>
    </section>
  );
}
```

## 2. CSS to append to `site/src/styles.css` (exactly)
```css
/* chapter 2: 100 real customers per type */
.gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(176px, 1fr)); gap: 22px 18px; margin-bottom: 24px }
.tcard { display: grid; gap: 4px; background: none; border: 0; padding: 10px; border-radius: 14px; text-align: left; color: inherit; font: inherit; cursor: pointer }
.tcard:hover, .tcard[aria-pressed="true"] { background: var(--panel) }
.tcard[aria-pressed="true"] { outline: 1px solid var(--accent) }
.figs { display: grid; grid-template-columns: repeat(10, 1fr); gap: 4px; margin-bottom: 8px; max-width: 150px }
.fig { aspect-ratio: 1; border-radius: 50%; display: block; background: var(--c) }
.fig.no { background: var(--d); transform: scale(0.6) }
.tcard[data-type="1"] { --c: var(--type-1); --d: var(--type-1-dim) } .tcard[data-type="2"] { --c: var(--type-2); --d: var(--type-2-dim) }
.tcard[data-type="3"] { --c: var(--type-3); --d: var(--type-3-dim) } .tcard[data-type="4"] { --c: var(--type-4); --d: var(--type-4-dim) }
.tcard[data-type="5"] { --c: var(--type-5); --d: var(--type-5-dim) } .tcard[data-type="6"] { --c: var(--type-6); --d: var(--type-6-dim) }
.tcard[data-type="7"] { --c: var(--type-7); --d: var(--type-7-dim) } .tcard[data-type="8"] { --c: var(--type-8); --d: var(--type-8-dim) }
.tcard[data-type="9"] { --c: var(--type-9); --d: var(--type-9-dim) } .tcard[data-type="10"] { --c: var(--type-10); --d: var(--type-10-dim) }
.tcard .num { width: 18px; height: 18px; font-size: 10px; vertical-align: 1px }
.astable { margin-bottom: 16px } .astable summary { cursor: pointer; color: var(--dust); font: 500 13px var(--font-data) }
.astable table { border-collapse: collapse; margin-top: 10px; font-variant-numeric: tabular-nums }
.astable caption { text-align: left; color: var(--dust); padding-bottom: 6px }
.astable th, .astable td { text-align: left; padding: 4px 16px 4px 0; border-bottom: 1px solid var(--rule) }
```

## 4. `site/src/App.tsx`: two targeted edits
- Add `import { TenKinds } from "./chapters/TenKinds";` after the `MeetThem` import.
- Replace
  ```tsx
        {CHAPTERS.filter((chapter) => chapter.n > 1).map((chapter) => (
  ```
  with
  ```tsx
        <Route path="/types" element={<TenKinds />} />
        {CHAPTERS.filter((chapter) => chapter.n > 2).map((chapter) => (
  ```

## How to work
- Write the new file with the write tool; edit `styles.css` and `App.tsx` with small targeted edits only.
- Run commands from the current folder; don't `cd`. If a check fails, fix `TenKinds.tsx` with small targeted edits.

## Rules
- Only these three files. No new dependencies. No colour literals, no `console`, no inline styles.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`.
