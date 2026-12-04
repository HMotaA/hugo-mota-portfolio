# Brief B-041: the fan chart (exact-code brief; drawing ported from the story preview)

## Goal
Draw chapter 5's fan on a canvas: dots arriving in a wave, then the medians and an ellipse around the leading channel;
with reduced motion, the end state at once. The tests in `site/tests/fan-chart.test.tsx` must pass, and all other
tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/fan-chart.test.tsx`. **Do not open any other file**: everything you need is below. Don't `cd`.

## Write exactly these files

### 1. New file `site/src/chapters/fanDraw.ts`
```ts
/** Draws chapter 5's fan on a 2D canvas (ported from the story preview): axis ticks, channel names, one dot per future
 * in the type's colour, then, once every dot has arrived, the median ticks and an ellipse around the leading channel's
 * middle 80%. progress runs 0..1; each future starts a little later than the one before, so the dots arrive in a wave. */
import { color, typeColor } from "../tokens";
import type { Fan, FanGeometry } from "./fan";

export interface DrawOptions {
  /** 1-10. */
  type: number;
  /** 0 (every dot at the left edge) to 1 (the end state). */
  progress: number;
  width: number;
  height: number;
}

/** The share of the run over which the futures' starts are spread. */
export const STAGGER = 0.35;
export const FONT = '12px "IBM Plex Mono", ui-monospace, Menlo, monospace';

/** Ease-out cubic on 0..1. */
export function ease(t: number): number {
  return 1 - (1 - t) ** 3;
}

/** How far future s of n has travelled (0..1, eased) when the whole run is at progress. */
export function dotProgress(progress: number, s: number, n: number): number {
  const local = (progress - (s / n) * STAGGER) / (1 - STAGGER);
  return ease(Math.min(1, Math.max(0, local)));
}

export function drawFan(ctx: CanvasRenderingContext2D, fan: Fan, g: FanGeometry, o: DrawOptions): void {
  const done = o.progress >= 1;
  ctx.clearRect(0, 0, o.width, o.height);
  ctx.font = FONT;
  ctx.textBaseline = "middle";
  ctx.lineWidth = 1;
  ctx.textAlign = "center";
  for (const tick of g.ticks) {
    ctx.strokeStyle = color.grid;
    ctx.beginPath();
    ctx.moveTo(tick.x, 6);
    ctx.lineTo(tick.x, o.height - 26);
    ctx.stroke();
    ctx.fillStyle = color.faint;
    ctx.fillText(`${tick.v}%`, tick.x, o.height - 10);
  }
  ctx.textAlign = "left";
  fan.rows.forEach((row, i) => {
    ctx.fillStyle = done && i === fan.leader ? color.accent : color.star;
    ctx.fillText(row.label, 0, g.rowY[i] ?? 0);
  });
  ctx.fillStyle = typeColor[o.type - 1] ?? color.star;
  g.dots.forEach((row) => {
    row.forEach((dot, s) => {
      const p = dotProgress(o.progress, s, row.length);
      ctx.beginPath();
      ctx.arc(g.left + (dot.x - g.left) * p, dot.y, 1.8, 0, 2 * Math.PI);
      ctx.fill();
    });
  });
  if (!done) return;
  ctx.lineWidth = 2;
  ctx.strokeStyle = color.star;
  for (const m of g.medians) {
    ctx.beginPath();
    ctx.moveTo(m.x, m.y - g.rowH * 0.32);
    ctx.lineTo(m.x, m.y + g.rowH * 0.32);
    ctx.stroke();
  }
  ctx.strokeStyle = color.accent;
  ctx.beginPath();
  ctx.ellipse(g.ellipse.cx, g.ellipse.cy, g.ellipse.rx, g.ellipse.ry, 0, 0, 2 * Math.PI);
  ctx.stroke();
}
```

### 2. New file `site/src/chapters/FanChart.tsx`
```tsx
/** Chapter 5's fan on a canvas: sized for the screen's pixel density, redrawn when its box changes, and animated once
 * per new fan (the futures arrive in a wave). With reduced motion it draws the end state at once. data-done is "true"
 * once the end state is on screen. */
import { useEffect, useRef } from "react";
import { fanGeometry, type Fan } from "./fan";
import { drawFan } from "./fanDraw";

export const DURATION_MS = 900;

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
    if (progress < 1) frame = requestAnimationFrame(step);
    const observer = new ResizeObserver(paint);
    observer.observe(el);
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
    };
  }, [fan, type, reducedMotion]);

  return <canvas ref={canvas} className="fan" role="img" aria-label={label} data-done="false" />;
}
```

### 3. `site/src/styles.css`: append exactly this block at the end
```css
/* chapter 5: the fan */
.fanfig { background: var(--panel); border-radius: 14px; padding: 12px 12px 4px; max-width: 860px; margin-bottom: 14px }
canvas.fan { width: 100%; height: 300px; display: block }
@media (max-width: 640px) { canvas.fan { height: 280px } }
```

## How to work
- Create the files with the write tool, exactly as given; append the CSS with one edit. Run commands from the current
  folder.
- If a check fails, re-read the brief's code and fix the difference with a small targeted edit; never rewrite a file.

## Rules
- Only these three files. No new dependencies. No `console`, no non-null assertions.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
