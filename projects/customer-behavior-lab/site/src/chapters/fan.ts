/** Chapter 5's fan: for one type and the example offer, each channel's acceptance in every future of the run (in
 * percent), its median and middle 80%, and the engine's verdict (leading channel by mean, p_within, label, equivalents),
 * plus the chart's geometry. Channels are shown in the story's order. */

import type { EngineDoc } from "../data/schema-types";
import { fanSlice, offerIndex } from "../engine/acceptance";
import { summarize, type Label } from "../engine/summary";
import type { Offer } from "../engine/offer";
import type { Run } from "../engine/run";
import { CHANNEL_LABEL, DISPLAY_CHANNELS, type Channel, engineChannel } from "./rivers";

/* ------------------------------------------------------------------ */
/*  Types                                                              */
/* ------------------------------------------------------------------ */

export interface FanRow {
  channel: Channel;
  label: string;
  values: number[];   // acceptance in percent, one per future, in future order
  mean: number;       // percent
  median: number;
  p10: number;
  p90: number;        // percent, from quantile()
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

export interface Point {
  x: number;
  y: number;
}

export interface FanGeometry {
  left: number;
  right: number;
  rowH: number;
  x: (v: number) => number;  // pixels for a value in percent
  rowY: number[];            // centre line of each row
  dots: Point[][];           // per row, one per future
  medians: Point[];          // per row
  ellipse: {
    cx: number;
    cy: number;
    rx: number;
    ry: number;
  };
  ticks: { v: number; x: number }[];
}

/* ------------------------------------------------------------------ */
/*  quantile — numpy's linear interpolation                            */
/* ------------------------------------------------------------------ */

export function quantile(values: readonly number[], q: number): number {
  const sorted = [...values].sort((a, b) => a - b);
  const len = sorted.length;
  const h = (len - 1) * q;
  const lo = Math.floor(h);
  const a = sorted[lo] ?? 0;
  const b = sorted[Math.min(lo + 1, len - 1)] ?? 0;
  return a + (h - lo) * (b - a);
}

/* ------------------------------------------------------------------ */
/*  fanData                                                            */
/* ------------------------------------------------------------------ */

/** The fan for type index t (0-9) and an offer (the document's example offer when none is given). */
export function fanData(run: Run, doc: EngineDoc, t: number, offer: Offer = doc.example_offer): Fan {
  const d = run.dims;
  const { o } = offerIndex(doc.levels, offer);
  const slice = fanSlice(run.A, d, t, o);
  const summary = summarize(slice, d.n, d.C, doc.constants);

  // Map each display index to its engine channel index
  const engineIndex = DISPLAY_CHANNELS.map((ch) => engineChannel(doc, ch));

  // Build rows in display order
  const rows: FanRow[] = [];
  for (let i = 0; i < DISPLAY_CHANNELS.length; i++) {
    const c = engineIndex[i] ?? 0;
    const channel = DISPLAY_CHANNELS[i] ?? "app";
    const values: number[] = [];
    for (let s = 0; s < d.n; s++) {
      values.push(100 * (slice[s * d.C + c] ?? 0));
    }
    rows.push({
      channel,
      label: CHANNEL_LABEL[channel],
      values,
      mean: 100 * (summary.mean[c] ?? 0),
      median: quantile(values, 0.5),
      p10: quantile(values, 0.1),
      p90: quantile(values, 0.9),
      pWithin: summary.p_within_all[c] ?? 0,
    });
  }

  // Leader: display index whose engine index equals summary.best
  const leader = rows.findIndex((_, i) => (engineIndex[i] ?? 0) === summary.best);

  // Equivalents: display indices whose engine index is in summary.equivalent, in display order
  const equivalents: number[] = [];
  for (let i = 0; i < rows.length; i++) {
    if (summary.equivalent.includes(engineIndex[i] ?? 0)) {
      equivalents.push(i);
    }
  }

  // max = ceil(largest value over all rows + 1)
  const allValues = rows.flatMap((r) => r.values);
  const max = Math.ceil(Math.max(...allValues) + 1);

  return { rows, n: d.n, leader, label: summary.label, equivalents, max };
}

/* ------------------------------------------------------------------ */
/*  verdictText                                                        */
/* ------------------------------------------------------------------ */

export function verdictText(fan: Fan, typeName: string): string {
  const lead = fan.rows[fan.leader];
  // The exact count of futures (M6c): a rounded percentage could cross the label's threshold (159 of 200 showed as 80%).
  const k = Math.round((lead?.pWithin ?? 0) * fan.n);
  let text = `${lead?.label ?? ""} leads for ${typeName}: within 1 point of the best in ${k} of ${fan.n} futures (${fan.label})`;
  if (fan.equivalents.length > 0) {
    const eqLabels = fan.equivalents.map((i) => fan.rows[i]?.label ?? "");
    text += `, as good: ${eqLabels.join(", ")}`;
  }
  return text;
}

/* ------------------------------------------------------------------ */
/*  jitter — fixed per-future offset                                   */
/* ------------------------------------------------------------------ */

export function jitter(i: number): number {
  return ((i * 9301 + 49297) % 233280) / 233280 - 0.5;
}

/* ------------------------------------------------------------------ */
/*  fanGeometry                                                        */
/* ------------------------------------------------------------------ */

export function fanGeometry(fan: Fan, width: number, height: number): FanGeometry {
  const left = width < 480 ? 78 : 92;
  const right = width - 12;
  const rowH = (height - 40) / fan.rows.length;

  const x = (v: number) => left + (v / fan.max) * (right - left);

  const rowY: number[] = [];
  for (let i = 0; i < fan.rows.length; i++) {
    rowY.push(14 + rowH * i + rowH / 2);
  }

  // Dots: one per future, jittered
  const dots: Point[][] = [];
  for (let i = 0; i < fan.rows.length; i++) {
    const row = fan.rows[i] ?? { values: [], median: 0 };
    const rowDots: Point[] = [];
    for (let s = 0; s < row.values.length; s++) {
      rowDots.push({
        x: x(row.values[s] ?? 0),
        y: (rowY[i] ?? 0) + jitter(s) * rowH * 0.55,
      });
    }
    dots.push(rowDots);
  }

  // Medians
  const medians: Point[] = [];
  for (let i = 0; i < fan.rows.length; i++) {
    medians.push({
      x: x(fan.rows[i]?.median ?? 0),
      y: rowY[i] ?? 0,
    });
  }

  // Ellipse around the leader's 10th–90th percentile
  const leaderIdx = fan.leader;
  const leaderRow = fan.rows[leaderIdx] ?? { p10: 0, p90: 0 };
  const lo = x(leaderRow.p10);
  const hi = x(leaderRow.p90);
  const ellipse = {
    cx: (lo + hi) / 2,
    cy: rowY[leaderIdx] ?? 0,
    rx: (hi - lo) / 2 + 6,
    ry: rowH * 0.42,
  };

  // Ticks
  const step = fan.max > 24 ? 5 : width < 480 ? 4 : 2;
  const ticks: { v: number; x: number }[] = [];
  for (let v = 0; v <= fan.max; v += step) {
    ticks.push({ v, x: x(v) });
  }

  return { left, right, rowH, x, rowY, dots, medians, ellipse, ticks };
}
