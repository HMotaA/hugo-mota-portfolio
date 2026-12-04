/** A speed meter for checking the galaxy on a phone, where there is no console: open any page with ?fps and, after a
 * 2-second settle, it counts frames for 5 seconds and shows the result in a corner. Invisible without ?fps. */
import { useEffect, useState } from "react";
import { useLocation } from "react-router";

export const SETTLE_MS = 2000;
export const MEASURE_MS = 5000;

/** Frames per second over a run of requestAnimationFrame timestamps (ms): (frames - 1) / elapsed seconds. */
export function fpsFrom(timestamps: readonly number[]): number {
  if (timestamps.length < 2) return 0;
  const first = timestamps[0] ?? 0;
  const last = timestamps[timestamps.length - 1] ?? first;
  if (last <= first) return 0;
  return (timestamps.length - 1) * 1000 / (last - first);
}

/** True when the query string asks for the meter (?fps, ?fps=1, ...). */
export function wantsMeter(search: string): boolean {
  return new URLSearchParams(search).has("fps");
}

export function FpsMeter() {
  const on = wantsMeter(useLocation().search);
  const [text, setText] = useState("Measuring speed\u2026");

  useEffect(() => {
    if (!on) return;

    const stamps: number[] = [];
    let start = 0;
    let frameId: number | null = null;

    function loop(now: number) {
      if (start === 0) start = now;
      if (now - start >= SETTLE_MS) stamps.push(now);
      if (now - start < SETTLE_MS + MEASURE_MS) {
        frameId = requestAnimationFrame(loop);
      } else {
        setText(`${fpsFrom(stamps).toFixed(1)} fps over ${MEASURE_MS / 1000} s`);
      }
    }

    frameId = requestAnimationFrame(loop);
    return () => { if (frameId != null) cancelAnimationFrame(frameId); };
  }, [on]);

  if (!on) return null;
  return <p className="fps" role="status">{text}</p>;
}
