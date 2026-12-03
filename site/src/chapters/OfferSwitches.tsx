/** The offer builder's four switches (chapters 4 and 5): each lever a pair of radio buttons. The chosen offer lives in
 * the URL (?offer=), so chapters 4 and 5 and a shared link show the same offer. */
import story from "../content/story.json";
import { EXAMPLE_OFFER, sameOffer, type Offer } from "../engine/offer";

const WORDS = story.builder;
type Lever = keyof Offer;
const LEVERS: { key: Lever; values: readonly (string | number)[] }[] = [
  { key: "timing", values: ["after_payday", "before_payday"] },
  { key: "clarity", values: ["plain", "jargon"] },
  { key: "lock_in_months", values: [3, 12] },
  { key: "rate_pct", values: [2, 3] },
];

export function OfferSwitches({ offer, onChange }: { offer: Offer; onChange: (offer: Offer) => void }) {
  return (
    <fieldset className="switches">
      <legend>
        {WORDS.title}
        {sameOffer(offer, EXAMPLE_OFFER) ? <span className="chip">{WORDS.example}</span> : null}
      </legend>
      {LEVERS.map(({ key, values }) => {
        const words: Record<string, string> = WORDS.levers[key];
        return (
          <div key={key} className="lever" role="radiogroup" aria-label={words.label}>
            <span className="eyebrow">{words.label}</span>
            {values.map((value) => (
              <label key={String(value)} className={offer[key] === value ? "on" : ""}>
                <input
                  type="radio"
                  name={key}
                  checked={offer[key] === value}
                  onChange={() => onChange({ ...offer, [key]: value } as Offer)}
                />
                {words[String(value)]}
              </label>
            ))}
          </div>
        );
      })}
      <p className="note">{WORDS.assumptions}</p>
    </fieldset>
  );
}

/** Whether chapter 3 holds recorded AI answers for this offer's call (the example and its three one-change calls). */
export function hasRecordedCall(offer: Offer): boolean {
  if (offer.timing !== "after_payday") return false;
  const changes = [offer.clarity !== "plain", offer.lock_in_months !== 3, offer.rate_pct !== 2].filter(Boolean).length;
  return changes <= 1;
}

/** The offer in words: "a plain 3-month offer at 2%, sent after payday". */
export function describeOffer(offer: Offer): string {
  return `a ${offer.clarity === "plain" ? "plain" : "jargon"} ${offer.lock_in_months}-month offer at ${offer.rate_pct}%, ` +
    `sent ${offer.timing === "after_payday" ? "after" : "before"} payday`;
}
