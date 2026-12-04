/** Chooses the customer type for chapters 3, 4 and 5. The choice is the same ?type= every chapter uses; without one, the
 * page shows the type with the highest real yes-rate. */
import type { TypesDoc } from "../data/schema-types";

export type TypeSummary = Pick<TypesDoc["types"][number], "type_id" | "name" | "yes_rate">;

/** The chosen type, or the one with the highest yes-rate (the lowest type_id on a tie). */
export function shownType(selected: number | null, types: readonly TypeSummary[]): number {
  if (selected !== null) return selected;
  if (types.length === 0) return 1;
  const best = types.reduce((a, b) =>
    b.yes_rate > a.yes_rate || (b.yes_rate === a.yes_rate && b.type_id < a.type_id) ? b : a,
  );
  return best.type_id;
}

export function TypePicker({ types, value, onChange }:
  { types: readonly TypeSummary[]; value: number; onChange: (type: number) => void }) {
  const sorted = [...types].sort((a, b) => a.type_id - b.type_id);
  return (
    <label className="picker">
      <span className="eyebrow">Type</span>
      {/* While the types load, the same control, disabled, holds its place so nothing below moves (M6d). */}
      <select value={value} disabled={sorted.length === 0} onChange={(event) => onChange(Number(event.target.value))}>
        {sorted.length === 0 ? <option value={value}>Loading…</option> : null}
        {sorted.map((t) => (
          <option key={t.type_id} value={t.type_id}>
            {t.type_id} · {t.name}
          </option>
        ))}
      </select>
    </label>
  );
}
