/** The 3D galaxy: loads three.js on its own (a separate chunk), mounts the scene on a canvas, and keeps the ten
 * type labels pinned to their groups every frame without re-rendering React. */
import { useEffect, useRef } from "react";
import type { Galaxy } from "../data/load";
import { layoutLabels, type Box, type LabelSpot } from "../galaxy/labels";
import type { GalaxyScene } from "../galaxy/scene";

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
  const labelBox = useRef<HTMLDivElement>(null);
  const scene = useRef<GalaxyScene | null>(null);
  const selectedNow = useRef(selected);

  useEffect(() => {
    const el = canvas.current;
    if (!el) return;
    let live = true;
    let observer: ResizeObserver | null = null;
    const move = (node: HTMLElement | null | undefined, spot: LabelSpot | undefined) => {
      if (!node || !spot) return;
      node.style.transform = `translate(${spot.left.toFixed(1)}px, ${spot.top.toFixed(1)}px)`;
      node.style.visibility = spot.visible ? "visible" : "hidden";
    };
    /** Each block of page text that floats over the canvas (desktop layout), in canvas pixels; none when the text
     * sits above the canvas (phones). */
    const obstacles = (): Box[] => {
      const blocks = el.closest(".stage")?.querySelectorAll(".copy .inner > *") ?? [];
      const c = el.getBoundingClientRect();
      return [...blocks]
        .map((b) => b.getBoundingClientRect())
        .filter((r) => r.bottom > c.top && r.top < c.bottom)
        .map((r) => ({ left: r.left - c.left, top: r.top - c.top, width: r.width, height: r.height }));
    };
    const size = (node: HTMLElement | null | undefined): readonly [number, number] =>
      node ? [node.offsetWidth, node.offsetHeight] : [0, 0];
    void import("../galaxy/scene").then(({ createGalaxyScene }) => {
      if (!live) return;
      const s = createGalaxyScene(el, galaxy, {
        reducedMotion,
        onLabels: (types, ticks, opacity) => {
          if (labelBox.current) labelBox.current.style.opacity = String(opacity);
          const spots = layoutLabels(
            types,
            typeLabels.current.map(size),
            ticks,
            tickLabels.current.map(size),
            { width: el.clientWidth, height: el.clientHeight },
            selectedNow.current === null ? null : selectedNow.current - 1,
            obstacles(),
          );
          spots.types.forEach((spot, i) => move(typeLabels.current[i], spot));
          spots.ticks.forEach((spot, i) => move(tickLabels.current[i], spot));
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
        aria-label="31,294 bank customers as points, gathered into ten customer types. Height shows how likely each type is to say yes."
      />
      <div className="labels" ref={labelBox}>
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
