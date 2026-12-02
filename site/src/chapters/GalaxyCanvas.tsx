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
