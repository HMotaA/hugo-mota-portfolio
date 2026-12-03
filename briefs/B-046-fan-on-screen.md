# Brief B-046: the fan waits until it is on screen (exact-code brief; from the ui-audit)

## Goal
On a phone the fan sits below the fold, so its wave played before anyone saw it. Start the wave when at least 35% of
the chart is on screen. The tests in `site/tests/fan-chart.test.tsx` must pass, and all other tests keep passing.
**Do not edit any test.**

## Files to read (only these)
- `site/tests/fan-chart.test.tsx` and `site/src/chapters/FanChart.tsx`. **Do not open any other file.** Don't `cd`.

## Change: `site/src/chapters/FanChart.tsx` becomes exactly this
Make the changes with small edits (the top comment, the new constant, and the effect's last lines), not a rewrite:
```tsx
/** Chapter 5's fan on a canvas: sized for the screen's pixel density, redrawn when its box changes, and animated once
 * per new fan (the futures arrive in a wave) when at least a third of it is on screen, so a phone reader who scrolls
 * down still sees the wave. With reduced motion it draws the end state at once. data-done is "true" once the end state
 * is on screen. */
import { useEffect, useRef } from "react";
import { fanGeometry, type Fan } from "./fan";
import { drawFan } from "./fanDraw";

export const DURATION_MS = 900;
/** The share of the canvas that must be on screen before the wave starts. */
export const START_WHEN_VISIBLE = 0.35;

interface Props {
  fan: Fan;
  /** 1-10. */
  type: number;
  reducedMotion: boolean;
  /** What the picture shows, for screen readers. */
  label: string;
}

export function FanChart({ fan, type, reducedMotion, label }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const el = canvas.current;
    const ctx = el?.getContext("2d");
    if (!el || !ctx) return;
    let progress = reducedMotion ? 1 : 0;
    let start: number | null = null;
    let frame = 0;
    const paint = () => {
      const width = el.clientWidth;
      const height = el.clientHeight;
      const dpr = window.devicePixelRatio || 1;
      el.width = Math.round(width * dpr);
      el.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      drawFan(ctx, fan, fanGeometry(fan, width, height), { type, progress, width, height });
      el.dataset.done = progress >= 1 ? "true" : "false";
    };
    const step = (now: number) => {
      start ??= now;
      progress = Math.min(1, (now - start) / DURATION_MS);
      paint();
      if (progress < 1) frame = requestAnimationFrame(step);
    };
    paint();
    const view = new IntersectionObserver(
      (entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) return;
        view.disconnect();
        frame = requestAnimationFrame(step);
      },
      { threshold: START_WHEN_VISIBLE },
    );
    if (progress < 1) view.observe(el);
    const observer = new ResizeObserver(paint);
    observer.observe(el);
    return () => {
      cancelAnimationFrame(frame);
      view.disconnect();
      observer.disconnect();
    };
  }, [fan, type, reducedMotion]);

  return <canvas ref={canvas} className="fan" role="img" aria-label={label} data-done="false" />;
}
```

## Rules
- Only this file. No new dependencies. No `console`, no non-null assertions, no `as` casts.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
