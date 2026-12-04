/** Chapter 3's call switch (M5b): the example call, the same call asked again, and three calls that each change one
 * thing. The choice lives in the URL (?call=); the cards and moments never change, only the call's words. */
import { useCallback } from "react";
import { useSearchParams } from "react-router";
import story from "../content/story.json";
import type { PersonaDoc } from "../data/schema-types";

export const CALL_IDS = ["example", "same", "jargon", "12-months", "3-percent"] as const;
export type CallId = (typeof CALL_IDS)[number];
type Summary = PersonaDoc["calls"]["refusals"]["example"];

const NAMES: Record<CallId, string> = story.calls.names;
const FAMILY: Record<string, string> = story.refusals.families;

/** The call for a ?call= value; the example for anything else. */
export function parseCall(value: string | null): CallId {
  return (CALL_IDS as readonly string[]).includes(value ?? "") ? (value as CallId) : "example";
}

/** [the chosen call, a setter that writes ?call= (removed for the example)]. */
export function useCall(): [CallId, (call: CallId) => void] {
  const [params, setParams] = useSearchParams();
  const call = parseCall(params.get("call"));
  const choose = useCallback((next: CallId) => setParams((current) => {
    const copy = new URLSearchParams(current);
    if (next === "example") copy.delete("call");
    else copy.set("call", next);
    return copy;
  }), [setParams]);
  return [call, choose];
}

/** A refusal summary's families in words: "Money right now 74% · The message 15% · The offer doesn't fit 11%". */
export function familiesLine(summary: Summary): string {
  const parts = Object.entries(summary.families).map(([f, share]) => `${FAMILY[f] ?? f} ${Math.round(share * 100)}%`);
  return parts.length ? `${parts.join(" · ")} (${summary.total} refusals)` : "no refusals";
}

export function CallSwitch({ call, onChange }: { call: CallId; onChange: (call: CallId) => void }) {
  return (
    <div className="lever calls" role="radiogroup" aria-label={story.calls.label}>
      <span className="eyebrow">{story.calls.label}</span>
      {CALL_IDS.map((id) => (
        <label key={id} className={call === id ? "on" : ""}>
          <input type="radio" name="call" checked={call === id} onChange={() => onChange(id)} />
          {NAMES[id]}
        </label>
      ))}
    </div>
  );
}
