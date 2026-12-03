/** Chapter 4's rivers: for one type and the example offer, out of 100 contacted on each channel, how many open the
 * message, how many say yes after opening and how many say yes on a call-back, averaged over the run's futures.
 * Channels are shown in the story's order; the engine keeps them alphabetical. */

import type { EngineDoc } from "../data/schema-types";
import type { Offer } from "../engine/offer";
import type { Run } from "../engine/run";
import { offerCount, offerIndex } from "../engine/acceptance";

export const DISPLAY_CHANNELS = ["app", "sms", "email", "call"] as const;
export type Channel = (typeof DISPLAY_CHANNELS)[number];
export const CHANNEL_LABEL: Record<Channel, string> = { app: "App push", sms: "SMS", email: "Email", call: "Phone call" };

export interface RiverRow {
  channel: Channel;
  label: string;
  opened: number;
  yesAfterOpening: number;
  yesByCallBack: number;
  yes: number;
}

/** The engine's index of a channel; throws if the document has no such channel. */
export function engineChannel(doc: EngineDoc, channel: Channel): number {
  const c = doc.levels.channel.indexOf(channel);
  if (c === -1) throw new Error(`No channel ${channel} in engine.json`);
  return c;
}

/** One row per channel, in display order, for type index t (0-9) and an offer (the example offer when none is given). */
export function riverRows(run: Run, doc: EngineDoc, t: number, offer: Offer = doc.example_offer): RiverRow[] {
  const d = run.dims;
  const O = offerCount(d);
  const { o, tau } = offerIndex(doc.levels, offer);

  const result: RiverRow[] = [];

  for (const channel of DISPLAY_CHANNELS) {
    const c = engineChannel(doc, channel);
    let opened = 0;
    let afterOpening = 0;
    let callBack = 0;

    for (let s = 0; s < d.n; s++) {
      const sc = (s * d.T + t) * d.C + c;
      const r = run.R[sc * d.tau + tau] ?? 0;
      opened += r;
      afterOpening += r * (run.S[sc * O + o] ?? 0);
      callBack += (1 - r) * (run.B[sc] ?? 0);
    }

    const yesAfterOpening = 100 * afterOpening / d.n;
    const yesByCallBack = 100 * callBack / d.n;

    result.push({
      channel,
      label: CHANNEL_LABEL[channel],
      opened: 100 * opened / d.n,
      yesAfterOpening,
      yesByCallBack,
      yes: yesAfterOpening + yesByCallBack,
    });
  }

  return result;
}

/** The row as one sentence, for screen readers. */
export function riverText(row: RiverRow): string {
  return `${row.label}: ${row.opened.toFixed(1)} in 100 open the message; ${row.yesAfterOpening.toFixed(1)} say yes after opening and ${row.yesByCallBack.toFixed(1)} on a call-back, ${row.yes.toFixed(1)} in all.`;
}
