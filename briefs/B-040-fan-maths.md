# Brief B-040: the fan maths (spec brief)

## Goal
Chapter 5 shows, for one type and the story's example offer, each channel's acceptance in every one of the run's
futures as a dot, with the median, the middle 80% of the leading channel, and the engine's verdict. Write the maths and
the chart geometry (no drawing; that is the next brief). The tests in `site/tests/fan.test.ts` must pass, and all other
tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/fan.test.ts`
- **Do not open any other file**, and not the fixtures (large). What you use (all already written):
  - `../data/schema-types`: `EngineDoc` (`doc.levels`, `doc.example_offer`, `doc.constants`).
  - `../engine/acceptance`: `offerIndex(levels, offer): { o, tau }`, `fanSlice(A, dims, t, o): Float64Array` (n futures
    x C channels, row-major, channels in engine order).
  - `../engine/run`: `type Run = { seed, dims: { n, T, C, tau, k, l, r }, A, R, B, S }`.
  - `../engine/summary`: `type Label`; `summarize(v, n, m, constants)` returns `{ mean: number[] (per option),
    best: number (option index), label: Label, equivalent: number[] (option indices), p_within_all: number[] }`.
  - `./rivers`: `DISPLAY_CHANNELS` (`["app", "sms", "email", "call"]`), `type Channel`, `CHANNEL_LABEL`,
    `engineChannel(doc, channel): number` (the engine index of a channel).
  - Don't `cd`. Don't run `npm install`.

## The file `site/src/chapters/fan.ts` (write exactly these exports, with no extra conditions)
Start with this comment:
```ts
/** Chapter 5's fan: for one type and the example offer, each channel's acceptance in every future of the run (in
 * percent), its median and middle 80%, and the engine's verdict (leading channel by mean, p_within, label, equivalents),
 * plus the chart's geometry. Channels are shown in the story's order. */
```

### Types
```ts
export interface FanRow {
  channel: Channel; label: string;
  values: number[];   // acceptance in percent, one per future, in future order
  mean: number;       // percent
  median: number; p10: number; p90: number;   // percent, from quantile()
  pWithin: number;    // 0-1
}
export interface Fan {
  rows: FanRow[];        // display order
  n: number;             // number of futures
  leader: number;        // DISPLAY index of the leading channel
  label: Label;
  equivalents: number[]; // DISPLAY indices, in display order
  max: number;           // axis ceiling in percent
}
export interface Point { x: number; y: number }
export interface FanGeometry {
  left: number; right: number; rowH: number;
  x: (v: number) => number;  // pixels for a value in percent
  rowY: number[];            // centre line of each row
  dots: Point[][];           // per row, one per future
  medians: Point[];          // per row
  ellipse: { cx: number; cy: number; rx: number; ry: number };
  ticks: { v: number; x: number }[];
}
```

### Functions
```ts
/** The q-quantile (0-1) of values, with numpy's default linear interpolation. */
export function quantile(values: readonly number[], q: number): number
//   sorted = a sorted COPY (ascending, numeric); h = (length - 1) * q; lo = floor(h)
//   a = sorted[lo]; b = sorted[min(lo + 1, length - 1)]; return a + (h - lo) * (b - a)

/** The fan for type index t (0-9) and the document's example offer. */
export function fanData(run: Run, doc: EngineDoc, t: number): Fan
//   d = run.dims; { o } = offerIndex(doc.levels, doc.example_offer); slice = fanSlice(run.A, d, t, o)
//   summary = summarize(slice, d.n, d.C, doc.constants)            (engine order)
//   engineIndex[i] = engineChannel(doc, DISPLAY_CHANNELS[i])       (display i -> engine c)
//   rows[i]: channel, label = CHANNEL_LABEL[channel], values[s] = 100 * slice[s * d.C + c],
//            mean = 100 * summary.mean[c], median/p10/p90 = quantile(values, 0.5 / 0.1 / 0.9),
//            pWithin = summary.p_within_all[c]
//   leader = the display index i whose engineIndex[i] === summary.best   (the engine's rule: highest MEAN)
//   equivalents = the display indices i, in display order, whose engineIndex[i] is in summary.equivalent
//   max = ceil(the largest value over all rows + 1)
//   return { rows, n: d.n, leader, label: summary.label, equivalents, max }

/** The verdict sentence for a type's name. */
export function verdictText(fan: Fan, typeName: string): string
//   lead = fan.rows[fan.leader]; p = Math.round(lead.pWithin * 100)
//   `${lead.label} leads for ${typeName}: within 1 point of the best in ${p}% of ${fan.n} futures (${fan.label})`
//   then, only if there are equivalents: `, as good: ` + their labels joined with ", "

/** The fixed jitter of future i, in -0.5..0.5: a future keeps its place in the row. */
export function jitter(i: number): number
//   ((i * 9301 + 49297) % 233280) / 233280 - 0.5

/** The chart's layout for a canvas of width x height CSS pixels (as the story preview). */
export function fanGeometry(fan: Fan, width: number, height: number): FanGeometry
//   left = width < 480 ? 78 : 92; right = width - 12; rowH = (height - 40) / number of rows
//   x(v) = left + (v / fan.max) * (right - left)
//   rowY[i] = 14 + rowH * i + rowH / 2
//   dots[i][s] = { x: x(values[s]), y: rowY[i] + jitter(s) * rowH * 0.55 }
//   medians[i] = { x: x(median), y: rowY[i] }
//   ellipse around the leader: lo = x(leader p10), hi = x(leader p90);
//     { cx: (lo + hi) / 2, cy: rowY[leader], rx: (hi - lo) / 2 + 6, ry: rowH * 0.42 }
//   step = fan.max > 24 ? 5 : (width < 480 ? 4 : 2); ticks = { v, x: x(v) } for v = 0, step, 2·step, … while v <= max
//   return { left, right, rowH, x, rowY, dots, medians, ellipse, ticks }
```
With `noUncheckedIndexedAccess`, read array values as `arr[i] ?? 0` (or `?? fallback`).

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `site/src/chapters/fan.ts`. No new dependencies. No `Math.random`, no `console`, no non-null assertions.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
