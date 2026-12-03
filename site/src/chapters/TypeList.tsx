/** The ten persona types as a plain list of buttons: the keyboard and no-3D way to pick a type (chapter 1), shown
 * before the galaxy loads and whenever WebGL is missing. */
import type { TypesDoc } from "../data/schema-types";

/** "5 in 100 said yes": the same rounding (half up) as the 100 figures of chapter 2. */
export function inHundred(rate: number): number {
  return Math.floor(100 * rate + 0.5);
}

interface Props {
  types: TypesDoc["types"];
  selected: number | null;
  onSelect: (typeId: number | null) => void;
}

export function TypeList({ types, selected, onSelect }: Props) {
  return (
    <ul className="typelist" aria-label="The ten customer types">
      {types.map((t) => (
        <li key={t.type_id}>
          <button
            type="button"
            aria-pressed={selected === t.type_id}
            onClick={() => onSelect(selected === t.type_id ? null : t.type_id)}
          >
            <span className="num" data-type={t.type_id} aria-hidden="true">
              {t.type_id}
            </span>
            <span className="tname">{t.name}</span>
            <span className="tmeta">
              {inHundred(t.yes_rate)} in 100 said yes · {t.size.toLocaleString("en")} people
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}
