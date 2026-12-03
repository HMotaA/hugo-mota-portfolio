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
