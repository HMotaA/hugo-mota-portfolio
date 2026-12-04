/** An offer: its four levers. The chosen offer lives in the URL as ?offer=after-plain-3-2 (timing, clarity, lock-in in
 * months, rate in % a year); the story's example offer writes nothing, so its links stay clean. */
import { useCallback } from "react";
import { useSearchParams } from "react-router";

export interface Offer {
  timing: "after_payday" | "before_payday";
  clarity: "plain" | "jargon";
  lock_in_months: 3 | 12;
  rate_pct: 2 | 3;
}

export const EXAMPLE_OFFER: Offer = { timing: "after_payday", clarity: "plain", lock_in_months: 3, rate_pct: 2 };

/** The offer for "after-plain-3-2" and the like; null for anything else. */
export function parseOfferParam(value: string | null): Offer | null {
  const m = value === null ? null : /^(after|before)-(plain|jargon)-(3|12)-(2|3)$/.exec(value);
  if (!m) return null;
  return {
    timing: m[1] === "after" ? "after_payday" : "before_payday",
    clarity: m[2] as Offer["clarity"],
    lock_in_months: Number(m[3]) as Offer["lock_in_months"],
    rate_pct: Number(m[4]) as Offer["rate_pct"],
  };
}

/** The ?offer= value for an offer. */
export function offerParam(offer: Offer): string {
  return `${offer.timing === "after_payday" ? "after" : "before"}-${offer.clarity}-${offer.lock_in_months}-${offer.rate_pct}`;
}

export function sameOffer(a: Offer, b: Offer): boolean {
  return a.timing === b.timing && a.clarity === b.clarity && a.lock_in_months === b.lock_in_months && a.rate_pct === b.rate_pct;
}

/** The search string with ?offer set to offer (removed for the example offer), other parameters kept in order. */
export function withOffer(search: string, offer: Offer): string {
  const params = new URLSearchParams(search);
  if (sameOffer(offer, EXAMPLE_OFFER)) params.delete("offer");
  else params.set("offer", offerParam(offer));
  const text = params.toString();
  return text ? `?${text}` : "";
}

/** [the chosen offer (the example when none or invalid), a setter that writes it to the URL]. */
export function useOffer(): [Offer, (offer: Offer) => void] {
  const [params, setParams] = useSearchParams();
  const offer = parseOfferParam(params.get("offer")) ?? EXAMPLE_OFFER;
  const choose = useCallback(
    (next: Offer) => setParams((current) => new URLSearchParams(withOffer(current.toString(), next))),
    [setParams],
  );
  return [offer, choose];
}
