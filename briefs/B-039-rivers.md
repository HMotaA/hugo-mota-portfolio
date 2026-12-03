# Brief B-039: the rivers, maths and chart (spec brief + exact CSS)

## Goal
Chapter 4 shows, for one type and the story's example offer, out of 100 contacted on each channel: how many open the
message, how many say yes after opening, and how many say yes on a call-back. Write the maths and the chart. The tests
in `site/tests/rivers.test.tsx` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/rivers.test.tsx`
- `site/src/engine/run.ts` and `site/src/engine/acceptance.ts` (you edit both)
- **Do not open any other file.** What else you use (already written):
  - `site/src/data/schema-types.ts`: `EngineDoc`; `doc.levels` has `channel` (`["app","call","email","sms"]`),
    `timing`, `clarity`, `lock_in_months`, `rate_pct` arrays; `doc.example_offer` has `timing`, `clarity`,
    `lock_in_months`, `rate_pct`.
  - `site/src/engine/acceptance.ts`: `type Dims = { n, T, C, tau, k, l, r }`, `offerCount(d)` (= tau·k·l·r).
  - Don't `cd`. Don't run `npm install`.

## Layouts (flat, row-major, future first; as in engine.json)
- noised R: index `((s·T + t)·C + c)·tau + τ`
- noised B: index `(s·T + t)·C + c`
- noised S and A: index `((s·T + t)·C + c)·O + o`, with O = offerCount(d) and o the offer index below.

## Changes (write exactly these, with no extra conditions)

### 1. `site/src/engine/run.ts`: keep the noised tables
- Replace the `Run` interface line with:
  ```ts
  /** A: acceptance for every future, type, channel and offer. R, B, S: the noised cell tables the run drew (for the
   * rivers in chapter 4), future-major as in engine.json. */
  export interface Run { seed: number; dims: Dims; A: Float64Array; R: Float64Array; B: Float64Array; S: Float64Array }
  ```
- In `runEngine`, return `R`, `B` and `S` as well: the noised R, B and S tables it already computes. Change nothing else.

### 2. `site/src/engine/acceptance.ts`: add `offerIndex`
Add `import type { EngineDoc } from "../data/schema-types";` at the top, and at the end:
```ts
/** An offer's index in engine order (timing, clarity, lock-in, rate) and its timing index; throws for an unknown level. */
export function offerIndex(levels: EngineDoc["levels"], offer: EngineDoc["example_offer"]): { o: number; tau: number }
//   tau, k, l, r = the position of offer.timing, .clarity, .lock_in_months, .rate_pct in the matching levels array
//   if any is -1: throw new Error(`Unknown offer level: ${JSON.stringify(offer)}`)
//   o = ((tau * levels.clarity.length + k) * levels.lock_in_months.length + l) * levels.rate_pct.length + r
//   return { o, tau }
```

### 3. New file `site/src/chapters/rivers.ts` (the maths)
Start with this comment:
```ts
/** Chapter 4's rivers: for one type and the example offer, out of 100 contacted on each channel, how many open the
 * message, how many say yes after opening and how many say yes on a call-back, averaged over the run's futures.
 * Channels are shown in the story's order; the engine keeps them alphabetical. */
```
Exports:
```ts
export const DISPLAY_CHANNELS = ["app", "sms", "email", "call"] as const;   // the story's display order
export type Channel = (typeof DISPLAY_CHANNELS)[number];
export const CHANNEL_LABEL: Record<Channel, string> = { app: "App push", sms: "SMS", email: "Email", call: "Phone call" };

export interface RiverRow {
  channel: Channel;
  label: string;
  opened: number;           // per 100 contacted: opened the message
  yesAfterOpening: number;  // per 100 contacted: R * S
  yesByCallBack: number;    // per 100 contacted: (1 - R) * B
  yes: number;              // yesAfterOpening + yesByCallBack
}

/** The engine's index of a channel; throws if the document has no such channel. */
export function engineChannel(doc: EngineDoc, channel: Channel): number
//   position of channel in doc.levels.channel; if -1: throw new Error(`No channel ${channel} in engine.json`)

/** One row per channel, in display order, for type index t (0-9) and the document's example offer. */
export function riverRows(run: Run, doc: EngineDoc, t: number): RiverRow[]
//   d = run.dims; O = offerCount(d); { o, tau } = offerIndex(doc.levels, doc.example_offer)
//   for each channel of DISPLAY_CHANNELS: c = engineChannel(doc, channel)
//     for s in 0..d.n-1: sc = (s * d.T + t) * d.C + c; r = run.R[sc * d.tau + tau]
//       opened += r; afterOpening += r * run.S[sc * O + o]; callBack += (1 - r) * run.B[sc]
//     yesAfterOpening = 100 * afterOpening / d.n; yesByCallBack = 100 * callBack / d.n
//     row = { channel, label: CHANNEL_LABEL[channel], opened: 100 * opened / d.n, yesAfterOpening, yesByCallBack,
//             yes: yesAfterOpening + yesByCallBack }

/** The row as one sentence, for screen readers. */
export function riverText(row: RiverRow): string
//   every number with toFixed(1):
//   `${label}: ${opened} in 100 open the message; ${yesAfterOpening} say yes after opening and ${yesByCallBack} on a
//    call-back, ${yes} in all.`   (one line; see the test for the exact text)
```
(With `noUncheckedIndexedAccess`, read typed-array values as `run.R[i] ?? 0`.)

### 4. New file `site/src/chapters/RiversChart.tsx` (the chart)
Comment: `/** Chapter 4's rivers chart: per channel, a track of 100 contacted, the share who opened (outlined), and the yeses
in two segments (after opening, solid; on a call-back, striped). A table gives the same numbers. */`

`export function RiversChart({ rows, type }: { rows: RiverRow[]; type: number })`, with a private
``const pct = (v: number): string => `${v.toFixed(2)}%`;``. It renders, in this order:
1. `<div className="rivers tc" data-type={type}>` containing everything below.
2. `<ul className="riverlist">` with one `<li className="river" key={row.channel}>` per row, each holding:
   - `<span className="lab">{row.label}</span>`
   - `<span className="track" role="img" aria-label={riverText(row)}>` holding three empty spans:
     `className="open"` with `style={{ width: pct(row.opened) }}`; `className="yes-open"` with width
     `pct(row.yesAfterOpening)`; `className="yes-call"` with `left: pct(row.yesAfterOpening)` and width
     `pct(row.yesByCallBack)`.
   - `<span className="rnum">{row.yes.toFixed(1)}%</span>`
3. `<p className="legend" aria-hidden="true">` with three spans, each `<i className="key …" />` then text:
   `key open` "Opened", `key yes-open` "Said yes after opening", `key yes-call` "Said yes on a call-back".
4. `<details className="astable"><summary>Show as a table</summary><table>` with caption
   "Out of 100 contacted on each channel"; header cells (`<th scope="col">`): Channel, Opened, Yes after opening,
   Yes on a call-back, Yes in all; one body row per row: `<th scope="row">{row.label}</th>` then four `<td>` with
   `toFixed(1)` of opened, yesAfterOpening, yesByCallBack, yes.

### 5. `site/src/styles.css`: append exactly this block at the end
```css

/* type hue for any block: --c (the type), --d (its dim) */
.tc[data-type="1"] { --c: var(--type-1); --d: var(--type-1-dim) } .tc[data-type="2"] { --c: var(--type-2); --d: var(--type-2-dim) }
.tc[data-type="3"] { --c: var(--type-3); --d: var(--type-3-dim) } .tc[data-type="4"] { --c: var(--type-4); --d: var(--type-4-dim) }
.tc[data-type="5"] { --c: var(--type-5); --d: var(--type-5-dim) } .tc[data-type="6"] { --c: var(--type-6); --d: var(--type-6-dim) }
.tc[data-type="7"] { --c: var(--type-7); --d: var(--type-7-dim) } .tc[data-type="8"] { --c: var(--type-8); --d: var(--type-8-dim) }
.tc[data-type="9"] { --c: var(--type-9); --d: var(--type-9-dim) } .tc[data-type="10"] { --c: var(--type-10); --d: var(--type-10-dim) }

/* chapter 4: the rivers */
.rivers { max-width: 760px; margin-bottom: 24px }
.riverlist { list-style: none; margin: 0; padding: 0; display: grid; gap: 14px }
.river { display: grid; grid-template-columns: 84px minmax(0, 1fr) 56px; gap: 10px; align-items: center }
.river .lab { color: var(--dust); font: 500 12px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em }
.track { position: relative; height: 26px; border-radius: 6px; background: var(--panel); overflow: hidden; display: block }
.track > span { position: absolute; top: 0; bottom: 0; left: 0 }
.track .open { background: var(--d); border: 1.5px solid var(--c); border-radius: 6px; box-sizing: border-box }
.track .yes-open { background: var(--c); min-width: 2px }
.track .yes-call { background: repeating-linear-gradient(135deg, var(--c) 0 3px, var(--d) 3px 6px) }
.rnum { font: 500 14px var(--font-data); text-align: right; font-variant-numeric: tabular-nums }
.legend { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 13px; color: var(--dust); margin: 12px 0 14px }
.legend .key { display: inline-block; width: 14px; height: 10px; border-radius: 2px; margin-right: 6px; vertical-align: -1px }
.legend .key.open { background: var(--d); border: 1.5px solid var(--c); box-sizing: border-box }
.legend .key.yes-open { background: var(--c) }
.legend .key.yes-call { background: repeating-linear-gradient(135deg, var(--c) 0 3px, var(--d) 3px 6px) }
@media (max-width: 480px) { .river { grid-template-columns: 64px minmax(0, 1fr) 48px; gap: 8px } }
```

## How to work
- Create new files with the write tool and change existing ones with small edits; run commands from the current folder.
- If a check fails, fix your own code with small targeted edits; never rewrite a file whole.

## Rules
- Only change the files named above: 2 new, 3 edited. No new dependencies. No `console`, no non-null assertions.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
