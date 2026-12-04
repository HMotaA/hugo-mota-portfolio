import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { quantile, fanGeometry, type Fan } from "../src/chapters/fan";
import { FanChart, DURATION_MS, START_WHEN_VISIBLE } from "../src/chapters/FanChart";
import { dotProgress, drawFan, ease, FONT, STAGGER } from "../src/chapters/fanDraw";
import { color, typeColor } from "../src/tokens";

interface Call {
  name: string;
  args: unknown[];
  fill: string;
  stroke: string;
}

/** A 2D context that records every call with the colours in force at that moment. */
function recorder() {
  const calls: Call[] = [];
  const state = { fillStyle: "", strokeStyle: "", font: "", textAlign: "", textBaseline: "", lineWidth: 0 };
  const ctx = new Proxy(state, {
    get(target, key: string) {
      if (key in target) return target[key as keyof typeof target];
      return (...args: unknown[]) => calls.push({ name: key, args, fill: target.fillStyle, stroke: target.strokeStyle });
    },
    set(target, key: string, value) {
      (target as Record<string, unknown>)[key] = value;
      return true;
    },
  });
  return { ctx: ctx as unknown as CanvasRenderingContext2D, calls, state };
}

function row(channel: "app" | "sms" | "email" | "call", label: string, values: number[]) {
  return { channel, label, values, mean: 0, median: quantile(values, 0.5), p10: quantile(values, 0.1), p90: quantile(values, 0.9), pWithin: 0.5 };
}

const fan: Fan = {
  rows: [row("app", "App push", [4, 6, 5]), row("sms", "SMS", [3, 5, 4]), row("email", "Email", [1, 2, 3]), row("call", "Phone call", [8, 9, 10])],
  n: 3,
  leader: 3,
  label: "Robust",
  equivalents: [],
  max: 11,
};
const g = fanGeometry(fan, 600, 240);
const draw = (progress: number, type = 4) => {
  const r = recorder();
  drawFan(r.ctx, fan, g, { type, progress, width: 600, height: 240 });
  return r;
};

describe("timing of the wave", () => {
  test("ease-out cubic", () => {
    expect([ease(0), ease(0.5), ease(1)]).toEqual([0, 0.875, 1]);
  });

  test("every dot starts at 0 and ends at 1; later futures start later", () => {
    for (let s = 0; s < 200; s += 37) {
      expect(dotProgress(0, s, 200)).toBe(0);
      expect(dotProgress(1, s, 200)).toBe(1);
    }
    expect(dotProgress(0.3, 0, 200)).toBeGreaterThan(dotProgress(0.3, 199, 200));
    expect(dotProgress(0.3 * STAGGER, 199, 200)).toBe(0);
    expect(dotProgress(0.5, 0, 200)).toBeCloseTo(ease(0.5 / (1 - STAGGER)), 12);
  });
});

describe("drawFan, end state", () => {
  const { calls, state } = draw(1);
  const texts = calls.filter((c) => c.name === "fillText");

  test("clears the canvas first, in the data font", () => {
    expect(calls[0]).toMatchObject({ name: "clearRect", args: [0, 0, 600, 240] });
    expect(state.font).toBe(FONT);
  });

  test("axis ticks every 2 points with their grid lines", () => {
    const ticks = texts.filter((t) => String(t.args[0]).endsWith("%"));
    expect(ticks.map((t) => t.args[0])).toEqual(["0%", "2%", "4%", "6%", "8%", "10%"]);
    expect(ticks.every((t) => t.fill === color.faint && t.args[2] === 230)).toBe(true);
    const grid = calls.filter((c) => c.name === "lineTo" && c.args[1] === 214);
    expect(grid.map((c) => c.args[0])).toEqual(g.ticks.map((t) => t.x));
    expect(grid.every((c) => c.stroke === color.grid)).toBe(true);
  });

  test("channel names on their rows; the leader in the accent colour", () => {
    const names = texts.filter((t) => !String(t.args[0]).endsWith("%"));
    expect(names.map((t) => [t.args[0], t.args[1], t.args[2]])).toEqual([
      ["App push", 0, 39],
      ["SMS", 0, 89],
      ["Email", 0, 139],
      ["Phone call", 0, 189],
    ]);
    expect(names.map((t) => t.fill)).toEqual([color.star, color.star, color.star, color.accent]);
  });

  test("one dot per future, at its place, in the type's colour", () => {
    const arcs = calls.filter((c) => c.name === "arc");
    expect(arcs).toHaveLength(12);
    expect(arcs.map((a) => [a.args[0], a.args[1], a.args[2]])).toEqual(g.dots.flat().map((d) => [d.x, d.y, 1.8]));
    expect(arcs.every((a) => a.fill === typeColor[3])).toBe(true);
    expect(calls.filter((c) => c.name === "fill")).toHaveLength(12);
  });

  test("a median tick per row and the ellipse around the leader", () => {
    const medianTicks = calls.filter((c) => c.name === "moveTo" && c.stroke === color.star);
    expect(medianTicks.map((c) => c.args)).toEqual(g.medians.map((m) => [m.x, m.y - g.rowH * 0.32]));
    const ellipse = calls.filter((c) => c.name === "ellipse");
    expect(ellipse).toHaveLength(1);
    expect(ellipse[0]?.args).toEqual([g.ellipse.cx, g.ellipse.cy, g.ellipse.rx, g.ellipse.ry, 0, 0, 2 * Math.PI]);
    expect(ellipse[0]?.stroke).toBe(color.accent);
  });
});

describe("drawFan, while running", () => {
  test("at 0 every dot waits at the left edge, and no medians, ellipse or accent yet", () => {
    const { calls } = draw(0);
    const arcs = calls.filter((c) => c.name === "arc");
    expect(arcs.every((a) => a.args[0] === g.left)).toBe(true);
    expect(arcs.map((a) => a.args[1])).toEqual(g.dots.flat().map((d) => d.y));
    expect(calls.some((c) => c.name === "ellipse")).toBe(false);
    expect(calls.filter((c) => c.name === "fillText").every((t) => t.fill !== color.accent)).toBe(true);
  });

  test("half-way, each dot has gone its own eased share of the way", () => {
    const { calls } = draw(0.5);
    const arcs = calls.filter((c) => c.name === "arc");
    const expected = g.dots.flatMap((rowDots) =>
      rowDots.map((d, s) => g.left + (d.x - g.left) * dotProgress(0.5, s, rowDots.length)),
    );
    arcs.forEach((a, i) => expect(a.args[0]).toBeCloseTo(expected[i] ?? NaN, 12));
    expect(calls.some((c) => c.name === "ellipse")).toBe(false);
  });

  test("the dot colour follows the type", () => {
    expect(draw(1, 10).calls.find((c) => c.name === "arc")?.fill).toBe(typeColor[9]);
  });
});

describe("FanChart", () => {
  let frames: FrameRequestCallback[];
  let rec: ReturnType<typeof recorder>;
  let observed: number;
  let disconnected: number;
  let views: { callback: IntersectionObserverCallback; threshold: unknown; watching: boolean }[];
  /** The page scrolls so the chart is (or is not) on screen. */
  const scroll = (visible: boolean) =>
    act(() => {
      for (const v of views.filter((x) => x.watching)) {
        v.callback([{ isIntersecting: visible } as IntersectionObserverEntry], {} as IntersectionObserver);
      }
    });

  beforeEach(() => {
    frames = [];
    observed = 0;
    disconnected = 0;
    rec = recorder();
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockImplementation((() => rec.ctx) as never);
    vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockReturnValue(600);
    vi.spyOn(HTMLElement.prototype, "clientHeight", "get").mockReturnValue(240);
    vi.stubGlobal("devicePixelRatio", 2);
    vi.stubGlobal("requestAnimationFrame", (cb: FrameRequestCallback) => frames.push(cb));
    vi.stubGlobal("cancelAnimationFrame", vi.fn());
    views = [];
    vi.stubGlobal(
      "IntersectionObserver",
      class {
        view: { callback: IntersectionObserverCallback; threshold: unknown; watching: boolean };
        constructor(callback: IntersectionObserverCallback, options?: IntersectionObserverInit) {
          this.view = { callback, threshold: options?.threshold, watching: false };
          views.push(this.view);
        }
        observe() {
          this.view.watching = true;
        }
        disconnect() {
          this.view.watching = false;
        }
      },
    );
    vi.stubGlobal(
      "ResizeObserver",
      class {
        observe() {
          observed++;
        }
        disconnect() {
          disconnected++;
        }
      },
    );
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  test("a labelled image, drawn at the screen's pixel density", () => {
    render(<FanChart fan={fan} type={2} reducedMotion label="200 futures per channel" />);
    const canvas = screen.getByRole("img", { name: "200 futures per channel" }) as HTMLCanvasElement;
    expect(canvas.classList.contains("fan")).toBe(true);
    expect([canvas.width, canvas.height]).toEqual([1200, 480]);
    expect(rec.calls.find((c) => c.name === "setTransform")?.args).toEqual([2, 0, 0, 2, 0, 0]);
    expect(observed).toBe(1);
  });

  test("reduced motion: the end state at once, no animation frames, nothing to wait for", () => {
    render(<FanChart fan={fan} type={2} reducedMotion label="x" />);
    expect(screen.getByRole("img").dataset.done).toBe("true");
    expect(frames).toHaveLength(0);
    expect(views.some((v) => v.watching)).toBe(false);
    expect(rec.calls.filter((c) => c.name === "ellipse")).toHaveLength(1);
  });

  test("the wave waits until a third of the chart is on screen", () => {
    render(<FanChart fan={fan} type={2} reducedMotion={false} label="x" />);
    expect(screen.getByRole("img").dataset.done).toBe("false");
    expect(views[0]?.threshold).toBe(START_WHEN_VISIBLE);
    expect(START_WHEN_VISIBLE).toBe(0.35);
    expect(frames).toHaveLength(0);
    expect(rec.calls.filter((c) => c.name === "arc").every((a) => a.args[0] === fanGeometry(fan, 600, 240).left)).toBe(true);
    scroll(false);
    expect(frames).toHaveLength(0);
    scroll(true);
    expect(frames).toHaveLength(1);
    expect(views.some((v) => v.watching)).toBe(false);
  });

  test("once on screen, the futures arrive over the duration, then the end state", () => {
    render(<FanChart fan={fan} type={2} reducedMotion={false} label="x" />);
    const canvas = screen.getByRole("img");
    scroll(true);
    expect(canvas.dataset.done).toBe("false");
    act(() => frames.shift()?.(1000));
    act(() => frames.shift()?.(1000 + DURATION_MS / 2));
    expect(canvas.dataset.done).toBe("false");
    expect(rec.calls.some((c) => c.name === "ellipse")).toBe(false);
    act(() => frames.shift()?.(1000 + DURATION_MS));
    expect(canvas.dataset.done).toBe("true");
    expect(rec.calls.filter((c) => c.name === "ellipse")).toHaveLength(1);
    expect(frames).toHaveLength(0);
  });

  test("unmounting stops the animation and both observers", () => {
    const { unmount } = render(<FanChart fan={fan} type={2} reducedMotion={false} label="x" />);
    unmount();
    expect(cancelAnimationFrame).toHaveBeenCalled();
    expect(disconnected).toBe(1);
    expect(views.some((v) => v.watching)).toBe(false);
  });

  test("a new fan runs the wave again (the browser reports the chart on screen at once)", () => {
    const { rerender } = render(<FanChart fan={fan} type={2} reducedMotion={false} label="x" />);
    scroll(true);
    act(() => frames.shift()?.(0));
    act(() => frames.shift()?.(DURATION_MS));
    expect(screen.getByRole("img").dataset.done).toBe("true");
    rerender(<FanChart fan={{ ...fan, leader: 0 }} type={2} reducedMotion={false} label="x" />);
    expect(screen.getByRole("img").dataset.done).toBe("false");
    scroll(true);
    expect(frames).toHaveLength(1);
  });
});
