/** Decision B, whom to contact, in the browser: the same rule as spike/src/simulator/decision_b.py, parity-tested on a
 * fixture the Python code wrote. rates[forest][type]: each forest's standardized chance of a yes per type (real data). */
export type Label = "Robust" | "Leaning" | "Depends on assumptions";

export interface Decision {
  type_id: number;
  rate: number;
  contact: boolean;
  /** Share of forests that agree with the decision. */
  agree: number;
  label: Label;
  /** The value-to-cost ratio above which contacting this type pays (1 / its mean rate). */
  breakEven: number;
}

/** Per type (1-10): contact or not at this value-to-cost ratio, how many forests agree, and the label. */
export function decide(rates: readonly (readonly number[])[], ratio: number, robust: number, leaning: number): Decision[] {
  const forests = rates.length;
  const types = rates[0]?.length ?? 0;
  const out: Decision[] = [];
  for (let t = 0; t < types; t++) {
    let pays = 0;
    let sum = 0;
    for (const row of rates) {
      const r = row[t] ?? 0;
      sum += r;
      if (r * ratio > 1) pays += 1;
    }
    const share = pays / forests;
    const contact = share >= 0.5;
    const agree = contact ? share : 1 - share;
    const label: Label = agree >= robust ? "Robust" : agree >= leaning ? "Leaning" : "Depends on assumptions";
    const rate = sum / forests;
    out.push({ type_id: t + 1, rate, contact, agree, label, breakEven: 1 / rate });
  }
  return out;
}

/** The slider's position (0-1000) as a ratio from 1 to 100 on a log scale, rounded to a whole number. */
export function ratioAt(position: number): number {
  return Math.round(10 ** ((Math.min(1000, Math.max(0, position)) / 1000) * 2));
}

/** The slider position for a ratio (the inverse of ratioAt, before rounding). */
export function positionOf(ratio: number): number {
  return Math.round((Math.log10(Math.min(100, Math.max(1, ratio))) / 2) * 1000);
}
