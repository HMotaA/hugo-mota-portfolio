# Brief B-025c: chapter 1, the galaxy page (spec brief for the page, exact code for the canvas and styles)

## Goal
1. Create `site/src/chapters/GalaxyCanvas.tsx` exactly as given.
2. Create `site/src/chapters/MeetThem.tsx` from the code below.
3. Append the CSS block below to the end of `site/src/styles.css` (one blank line before it), exactly.
4. In `site/src/App.tsx`, make `/` show chapter 1 (two small edits, below).

The tests in `site/tests/chapter1.test.tsx`, `site/tests/app.test.tsx` and all other tests must pass. **Do not edit any
test.**

## Files to read (only these)
- `site/tests/chapter1.test.tsx`
- `site/src/App.tsx` (you edit it)
- **Do not open any other file.** Everything else the new files import already exists:
  `../app/selectedType` (`useSelectedType`), `../data/useSiteData` (`useSiteData`), `../galaxy/webgl` (`hasWebGL`),
  `../galaxy/scene` (`GalaxyScene`, `LabelPlace`, `createGalaxyScene`), `./TypeList` (`TypeList`, `inHundred`).
  Don't `cd`. Don't run `npm install`.

## Context
Chapter 1 opens the story: 31,294 real customers as a 3D galaxy, a sentence that reads out the chosen type, and the
type list as its keyboard and no-3D twin. three.js is loaded on demand (`import("../galaxy/scene")`), so the first page
load stays small; the labels follow the galaxy every frame through refs, without re-rendering React.

## 1. `site/src/chapters/GalaxyCanvas.tsx` (copy exactly)
```tsx
/** The 3D galaxy: loads three.js on its own (a separate chunk), mounts the scene on a canvas, and keeps the ten
 * type labels pinned to their groups every frame without re-rendering React. */
import { useEffect, useRef } from "react";
import type { Galaxy } from "../data/load";
import type { GalaxyScene, LabelPlace } from "../galaxy/scene";

interface Props {
  galaxy: Galaxy;
  names: string[];
  selected: number | null;
  onSelect: (typeId: number | null) => void;
  reducedMotion: boolean;
}

const TICKS = ["5%", "10%", "20%", "40%"];

export function GalaxyCanvas({ galaxy, names, selected, onSelect, reducedMotion }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const typeLabels = useRef<(HTMLButtonElement | null)[]>([]);
  const tickLabels = useRef<(HTMLSpanElement | null)[]>([]);
  const scene = useRef<GalaxyScene | null>(null);
  const selectedNow = useRef(selected);

  useEffect(() => {
    const el = canvas.current;
    if (!el) return;
    let live = true;
    let observer: ResizeObserver | null = null;
    const move = (node: HTMLElement | null | undefined, p: LabelPlace | undefined) => {
      if (!node || !p) return;
      node.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px)`;
      node.hidden = !p.visible;
    };
    void import("../galaxy/scene").then(({ createGalaxyScene }) => {
      if (!live) return;
      const s = createGalaxyScene(el, galaxy, {
        reducedMotion,
        onLabels: (types, ticks) => {
          types.forEach((p, i) => move(typeLabels.current[i], p));
          ticks.forEach((p, i) => move(tickLabels.current[i], p));
        },
      });
      scene.current = s;
      s.setSelected(selectedNow.current);
      const fit = () => s.resize(el.clientWidth, el.clientHeight, window.devicePixelRatio || 1);
      fit();
      observer = new ResizeObserver(fit);
      observer.observe(el);
    });
    return () => {
      live = false;
      observer?.disconnect();
      scene.current?.dispose();
      scene.current = null;
    };
  }, [galaxy, reducedMotion]);

  useEffect(() => {
    selectedNow.current = selected;
    scene.current?.setSelected(selected);
  }, [selected]);

  return (
    <div className="sky">
      <canvas
        ref={canvas}
        role="img"
        aria-label="31,294 real bank customers as points, gathered into ten persona types. Height shows how likely each type is to say yes."
      />
      <div className="labels">
        {names.map((name, i) => (
          <button
            key={name}
            type="button"
            tabIndex={-1}
            aria-hidden="true"
            className={selected === i + 1 ? "sel" : undefined}
            ref={(node) => {
              typeLabels.current[i] = node;
            }}
            onClick={() => onSelect(selected === i + 1 ? null : i + 1)}
          >
            {name}
          </button>
        ))}
        {TICKS.map((text, i) => (
          <span
            key={text}
            className="tick"
            aria-hidden="true"
            ref={(node) => {
              tickLabels.current[i] = node;
            }}
          >
            {text}
          </span>
        ))}
      </div>
    </div>
  );
}
```

## 2. `site/src/chapters/MeetThem.tsx` (write it like this, no extra elements or conditions)
```tsx
/** Chapter 1, Meet them: the galaxy of 31,294 real customers, with the type list as its keyboard and no-3D twin. */
import { useMemo, useState } from "react";
import { useSelectedType } from "../app/selectedType";
import { useSiteData } from "../data/useSiteData";
import { hasWebGL } from "../galaxy/webgl";
import { GalaxyCanvas } from "./GalaxyCanvas";
import { inHundred, TypeList } from "./TypeList";

/** The sentence under the galaxy: all types, or the chosen one's size and yes-rate. */
export function readout(types: { type_id: number; name: string; size: number; yes_rate: number }[], selected: number | null): string {
  const t = types.find((x) => x.type_id === selected);
  if (!t) return "Ten persona types from real data. Pick one to light it up.";
  return `${t.name}: ${t.size.toLocaleString("en")} customers; ${inHundred(t.yes_rate)} in 100 said yes.`;
}

export function MeetThem() {
  const { data, error } = useSiteData();
  const [selected, select] = useSelectedType();
  const [webgl] = useState(() => hasWebGL());
  const reducedMotion = useMemo(() => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false, []);
  const names = useMemo(() => data?.types.types.map((t) => t.name) ?? [], [data]);

  return (
    <section className="meet" aria-labelledby="chapter-1">
      <div className="stage">
        {data && webgl ? (
          <GalaxyCanvas galaxy={data.galaxy} names={names} selected={selected} onSelect={select} reducedMotion={reducedMotion} />
        ) : null}
        <div className="copy">
          <div className="inner">
            <p className="eyebrow">
              1 · <span className="q">Who are the bank's customers?</span>
            </p>
            <h1 id="chapter-1">31,294 real customers. Ten kinds of people.</h1>
            <p className="lede">
              Each point is one customer of a Portuguese bank, 2008–09. The higher a group floats, the more likely people
              like them were to say yes to a savings offer. The bright ones did. <span className="chip">● Real</span>
            </p>
          </div>
        </div>
      </div>
      <div className="wrap dock">
        <p className="readout" aria-live="polite">
          {data ? readout(data.types.types, selected) : error ? `The data could not load: ${error}` : "Loading the customers…"}
        </p>
        {!webgl ? <p className="note">This browser can't show the 3D view; the list below has the same ten types.</p> : null}
        {data ? <TypeList types={data.types.types} selected={selected} onSelect={select} /> : null}
      </div>
    </section>
  );
}
```

## 3. CSS to append to `site/src/styles.css` (exactly)
```css
/* chapter 1: the galaxy (stage, labels, readout) */
.stage { position: relative; height: min(84vh, 760px); min-height: 520px; overflow: hidden; background: radial-gradient(120% 80% at 60% 40%, var(--night-2), var(--night) 70%) }
.stage::after { content: ""; position: absolute; inset: 0 auto 0 0; width: 46%; pointer-events: none; background: linear-gradient(90deg, var(--night) 0%, var(--veil-mid) 55%, var(--veil-0) 100%) }
.sky { position: absolute; inset: 0 }
.sky canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; cursor: grab; touch-action: pan-y }
.labels { position: absolute; inset: 0; pointer-events: none }
.labels button, .labels span { position: absolute; left: 0; top: 0; white-space: nowrap }
.labels button { pointer-events: auto; font: 600 12px var(--font-body); color: var(--star); border: 0; padding: 2px 6px; border-radius: 999px; background: var(--veil-soft); cursor: pointer; margin: -22px 0 0 -40px }
.labels button.sel { color: var(--night); background: var(--accent) }
.labels span.tick { font: 500 11px var(--font-data); color: var(--dust); margin: -8px 0 0 8px }
.copy { position: absolute; top: 0; left: 0; right: 0; z-index: 2; pointer-events: none; padding-block: 40px 0; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)) }
.copy .inner { max-width: 1080px; margin: 0 auto }
.copy .lede { max-width: 44ch; margin: 0 }
.q { color: var(--accent) }
.dock { padding-block: 20px 56px; display: grid; gap: 14px }
.readout { font-family: var(--font-display); font-size: clamp(1.05rem, 2vw, 1.3rem); max-width: 44ch; line-height: 1.3; margin: 0; text-wrap: balance }
.note { color: var(--dust); margin: 0 }
@media (max-width: 640px) {
  .stage::after { display: none }
  .stage { height: auto; min-height: 0; display: flex; flex-direction: column }
  .copy { position: static; padding-bottom: 8px }
  .sky { position: relative; height: 420px; order: 1 }
}
```

## 4. `site/src/App.tsx`: two targeted edits
- Add the import line `import { MeetThem } from "./chapters/MeetThem";` after the `Shell` import.
- Replace
  ```tsx
        {CHAPTERS.map((chapter) => (
  ```
  with
  ```tsx
        <Route path="/" element={<MeetThem />} />
        {CHAPTERS.filter((chapter) => chapter.n > 1).map((chapter) => (
  ```
  (the rest of that block stays as it is).

## How to work
- Write the new files with the write tool; edit `styles.css` and `App.tsx` with small targeted edits only.
- Run commands from the current folder; don't `cd`. If a check fails, fix `MeetThem.tsx` with small targeted edits.

## Rules
- Only these four files. No new dependencies. No colour literals, no `console`, no inline styles in the new files
  (GalaxyCanvas sets `style.transform` on label nodes from code: that is given, keep it).
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`.
