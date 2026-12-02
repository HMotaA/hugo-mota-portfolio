# Brief B-025b: shared data loading and the type list (spec brief, TypeScript + React)

## Goal
1. Create `site/src/data/useSiteData.ts` (spec below).
2. Create `site/src/chapters/TypeList.tsx` (spec below).
3. Append the CSS block below to the end of `site/src/styles.css` (one blank line before it), exactly.

The tests in `site/tests/typelist.test.tsx` and all other tests must pass. **Do not edit any test.**

## Files to read (only these)
- `site/tests/typelist.test.tsx`
- `site/src/data/load.ts` (read only: `loadSiteData(): Promise<SiteData>` and `type SiteData`)
- `site/src/data/schema-types.ts` (read only: `TypesDoc`; `TypesDoc["types"]` is the array of ten types with
  `type_id`, `name`, `size`, `yes_rate`, `customers`)
- **Do not open any other file.** Don't `cd`. Don't run `npm install`.

## Context
Every chapter needs the same three data files; they must be fetched once per visit and shared. Chapter 1 also shows
the ten types as a plain list of buttons: the keyboard and no-3D way to pick a type.

## 1. `site/src/data/useSiteData.ts` (write exactly these exports and steps)
The reference shape (write it like this, no extra conditions):
```ts
/** The site data, loaded once per page visit and shared by every chapter. */
import { useEffect, useState } from "react";
import { loadSiteData, type SiteData } from "./load";

let pending: Promise<SiteData> | null = null;

/** The shared load (started on first use). resetSiteData() is for tests. */
export function siteData(): Promise<SiteData> {
  pending ??= loadSiteData();
  return pending;
}

export function resetSiteData(): void {
  pending = null;
}

export interface SiteDataState {
  data: SiteData | null;
  error: string | null;
}

/** { data, error }: both null while loading. */
export function useSiteData(): SiteDataState {
  const [state, setState] = useState<SiteDataState>({ data: null, error: null });
  useEffect(() => {
    let live = true;
    siteData().then(
      (data) => live && setState({ data, error: null }),
      (error: unknown) => live && setState({ data: null, error: error instanceof Error ? error.message : String(error) }),
    );
    return () => {
      live = false;
    };
  }, []);
  return state;
}
```

## 2. `site/src/chapters/TypeList.tsx`
```tsx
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
    <ul className="typelist" aria-label="The ten persona types">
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
```
(Write it as above: an unordered list labelled "The ten persona types", one `<button type="button">` per type with
`aria-pressed`, the numeral chip `<span className="num" data-type=… aria-hidden="true">`, the name and the meta line
"N in 100 said yes · 3,517 people". Clicking the chosen type clears the choice.)

## 3. CSS to append to `site/src/styles.css` (exactly)
```css
/* the type list (chapter 1) and the numeral chips */
.typelist { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 8px }
.typelist button { width: 100%; display: grid; grid-template-columns: auto 1fr; gap: 2px 10px; align-items: center; text-align: left; color: inherit; font: inherit; background: none; border: 1px solid var(--rule); border-radius: 14px; padding: 10px 12px; cursor: pointer }
.typelist button:hover { background: var(--panel) }
.typelist button[aria-pressed="true"] { background: var(--panel); border-color: var(--accent) }
.typelist .num { grid-row: span 2 }
.tname { font-weight: 600; font-size: 0.95rem; line-height: 1.25 }
.tmeta { font: 500 12px var(--font-data); color: var(--dust) }
.num { width: 26px; height: 26px; border-radius: 999px; display: inline-grid; place-items: center; font: 600 12px var(--font-data); color: var(--night); font-variant-numeric: tabular-nums }
.num[data-type="1"] { background: var(--type-1) } .num[data-type="2"] { background: var(--type-2) }
.num[data-type="3"] { background: var(--type-3) } .num[data-type="4"] { background: var(--type-4) }
.num[data-type="5"] { background: var(--type-5) } .num[data-type="6"] { background: var(--type-6) }
.num[data-type="7"] { background: var(--type-7) } .num[data-type="8"] { background: var(--type-8) }
.num[data-type="9"] { background: var(--type-9) } .num[data-type="10"] { background: var(--type-10) }
```

## How to work
- Write the two new files with the write tool. Append the CSS with one targeted edit at the end of `styles.css`;
  never rewrite the stylesheet. Run commands from the current folder; don't `cd`.
- If a check fails, fix your own new files with small targeted edits.

## Rules
- Only these three files. No new dependencies. No colour literals, no `console`, no inline styles.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`.
