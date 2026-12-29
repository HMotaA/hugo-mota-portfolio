import { describe, expect, test } from "vitest";
import {
  AUTO_SPIN, cameraPosition, clearType, dragBy, flyInProgress, initialView, labelAnchor, labelOpacity, PITCH_MAX, PITCH_MIN,
  ringPoints, selectType, stepView, tickAnchorAngle, viewDistance,
} from "../src/galaxy/view";

describe("initialView and viewDistance", () => {
  test("opening view, spinning unless reduced motion", () => {
    expect(initialView(false)).toEqual({ yaw: 0.6, pitch: 0.32, vy: 0, vp: 0, dist: 3.6, auto: true, fade: 0, fadeTo: 0 });
    expect(initialView(true).auto).toBe(false);
  });
  test("further out under 640 px", () => {
    expect(viewDistance(375)).toBe(4.3);
    expect(viewDistance(639)).toBe(4.3);
    expect(viewDistance(640)).toBe(3.6);
  });
});

describe("cameraPosition", () => {
  test("orbit formula, raised by 0.1", () => {
    const v = { ...initialView(false), yaw: 0.6, pitch: 0.32, dist: 3.6 };
    const [x, y, z] = cameraPosition(v);
    expect(x).toBeCloseTo(Math.sin(0.6) * Math.cos(0.32) * 3.6, 12);
    expect(y).toBeCloseTo(Math.sin(0.32) * 3.6 + 0.1, 12);
    expect(z).toBeCloseTo(Math.cos(0.6) * Math.cos(0.32) * 3.6, 12);
    expect(Math.hypot(x, y - 0.1, z)).toBeCloseTo(3.6, 12);
  });
});

describe("stepView", () => {
  test("spins, applies momentum and friction, eases the fade; returns a new object", () => {
    const v = { ...initialView(false), vy: 0.01, vp: 0.02, fadeTo: 1 };
    const n = stepView(v, false);
    expect(n).not.toBe(v);
    expect(v.yaw).toBe(0.6);
    expect(n.yaw).toBeCloseTo(0.6 + AUTO_SPIN + 0.01, 12);
    expect(n.pitch).toBeCloseTo(0.34, 12);
    expect(n.vy).toBeCloseTo(0.0095, 12);
    expect(n.vp).toBeCloseTo(0.018, 12);
    expect(n.fade).toBeCloseTo(0.12, 12);
  });
  test("while dragging only the fade moves", () => {
    const v = { ...initialView(false), vy: 0.01, fadeTo: 1 };
    const n = stepView(v, true);
    expect(n.yaw).toBe(v.yaw);
    expect(n.vy).toBe(0.01);
    expect(n.fade).toBeCloseTo(0.12, 12);
  });
  test("pitch stays within its limits", () => {
    expect(stepView({ ...initialView(true), pitch: 1.19, vp: 0.5 }, false).pitch).toBe(PITCH_MAX);
    expect(stepView({ ...initialView(true), pitch: -0.05, vp: -0.5 }, false).pitch).toBe(PITCH_MIN);
  });
  test("with no spin and no momentum, a reduced-motion view rests", () => {
    const v = initialView(true);
    expect(stepView(v, false)).toEqual(v);
  });
});

describe("dragBy", () => {
  test("turns the view, stops the spin and leaves momentum per frame", () => {
    const n = dragBy(initialView(false), 10, -20, 2);
    expect(n.yaw).toBeCloseTo(0.6 - 0.08, 12);
    expect(n.pitch).toBeCloseTo(0.32 - 0.1, 12);
    expect(n.vy).toBeCloseTo(-0.04, 12);
    expect(n.vp).toBeCloseTo(-0.05, 12);
    expect(n.auto).toBe(false);
  });
  test("a time step under one frame counts as one; pitch is clamped", () => {
    expect(dragBy(initialView(false), 10, 0, 0.2).vy).toBeCloseTo(-0.08, 12);
    expect(dragBy(initialView(false), 0, 1000, 1).pitch).toBe(PITCH_MAX);
  });
});

describe("selectType and clearType", () => {
  test("turns the shortest way toward the anchor and lights only the chosen type", () => {
    const v = { ...initialView(false), yaw: 3.0 };
    const n = selectType(v, [-0.8, 0, -0.6], false);
    const raw = Math.atan2(-0.8, -0.6) - 3.0;
    const delta = Math.atan2(Math.sin(raw), Math.cos(raw));
    expect(Math.abs(delta)).toBeLessThan(Math.PI);
    expect(n.vy).toBeCloseTo(delta * 0.05, 12);
    expect(n.fadeTo).toBe(1);
    expect(n.auto).toBe(false);
  });
  test("with reduced motion: no turn, fade jumps to its end", () => {
    const v = initialView(true);
    const n = selectType(v, [1, 0, 0], true);
    expect(n.vy).toBe(0);
    expect(n.fade).toBe(1);
    expect(n.fadeTo).toBe(1);
    expect(clearType(n, true)).toMatchObject({ fade: 0, fadeTo: 0 });
  });
  test("clearType eases back without motion preference", () => {
    const n = clearType({ ...initialView(false), fade: 1, fadeTo: 1 }, false);
    expect(n.fadeTo).toBe(0);
    expect(n.fade).toBe(1);
  });
});

describe("flyInProgress", () => {
  test("0 to 1 over 2.6 s, clamped; always 1 with reduced motion", () => {
    expect(flyInProgress(0, false)).toBe(0);
    expect(flyInProgress(1300, false)).toBeCloseTo(0.5, 12);
    expect(flyInProgress(5000, false)).toBe(1);
    expect(flyInProgress(-10, false)).toBe(0);
    expect(flyInProgress(0, true)).toBe(1);
  });
});

describe("rings and labels", () => {
  test("a closed ring of segments + 1 points at one height", () => {
    const r = ringPoints(1.34, 0.2, 4);
    expect(r).toHaveLength(15);
    expect(Array.from(r.slice(0, 3))).toEqual([1.34, 0.2, 0].map(Math.fround));
    expect(r[12]).toBeCloseTo(1.34, 6);
    expect(r[14]).toBeCloseTo(0, 6);
    for (let i = 0; i < 5; i++) {
      expect(Math.hypot(r[i * 3] ?? 0, r[i * 3 + 2] ?? 0)).toBeCloseTo(1.34, 6);
      expect(r[i * 3 + 1]).toBeCloseTo(0.2, 6);
    }
    expect(ringPoints(1, 0)).toHaveLength(129 * 3);
  });
  test("labels sit 0.12 above their anchor; tick labels follow the camera", () => {
    expect(labelAnchor([0.5, -0.3, 0.2])).toEqual([0.5, -0.3 + 0.12, 0.2]);
    expect(tickAnchorAngle(0.6)).toBeCloseTo(Math.atan2(Math.cos(0.6), Math.sin(0.6)) - 0.5, 12);
  });
});

describe("labelOpacity (M7 A1, F6: a label never shows before its cluster has gathered)", () => {
  test("0 until the fly-in is 90% done, then a 200 ms fade to 1", () => {
    expect(labelOpacity(0)).toBe(0);
    expect(labelOpacity(0.5)).toBe(0);
    expect(labelOpacity(0.9)).toBe(0);
    const mid = labelOpacity(0.9 + 100 / 2600);
    expect(mid).toBeGreaterThan(0.45);
    expect(mid).toBeLessThan(0.55);
    expect(labelOpacity(0.9 + 200 / 2600)).toBeCloseTo(1, 9);
    expect(labelOpacity(1)).toBe(1);
  });

  test("with reduced motion the fly-in is already done, so labels show at once", () => {
    expect(labelOpacity(flyInProgress(0, true))).toBe(1);
  });

  test("never decreases as the fly-in goes on", () => {
    let last = 0;
    for (let p = 0; p <= 1.0001; p += 0.01) {
      const o = labelOpacity(Math.min(1, p));
      expect(o).toBeGreaterThanOrEqual(last);
      last = o;
    }
  });
});
