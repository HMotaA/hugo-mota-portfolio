/** Galaxy maths, part 2: the camera orbit with momentum, turning toward a chosen type, the fly-in clock, the yes-rate
 * rings and label anchors. Pure functions on a plain view object; the scene calls them once per frame. Ported from the
 * story preview. With reduced motion there is no spin, no fly-in and no turning: the galaxy rests in its end state. */

export interface View {
  yaw: number;
  pitch: number;
  /** Yaw and pitch velocity, per frame (momentum after a drag). */
  vy: number;
  vp: number;
  dist: number;
  /** Slow automatic spin until the viewer drags or picks a type. */
  auto: boolean;
  /** 0 = all types lit, 1 = only the chosen type lit; eases toward fadeTo. */
  fade: number;
  fadeTo: number;
}

export const PITCH_MIN = -0.1;
export const PITCH_MAX = 1.2;
export const AUTO_SPIN = 0.0018;
export const LOOK_AT: readonly [number, number, number] = [0, -0.12, 0];
export const FLY_IN_MS = 2600;
export const RING_RADIUS = 1.34;
export const RING_RATES: readonly number[] = [0.05, 0.1, 0.2, 0.4];

const clampPitch = (p: number): number => Math.max(PITCH_MIN, Math.min(PITCH_MAX, p));

/** The opening view: spinning unless the viewer prefers reduced motion. */
export function initialView(reducedMotion: boolean): View {
  return { yaw: 0.6, pitch: 0.32, vy: 0, vp: 0, dist: 3.6, auto: !reducedMotion, fade: 0, fadeTo: 0 };
}

/** Camera distance for a canvas width: further out on phones. */
export function viewDistance(width: number): number {
  return width < 640 ? 4.3 : 3.6;
}

/** Camera position on the orbit: (sin yaw cos pitch, sin pitch, cos yaw cos pitch) x dist, raised by 0.1. */
export function cameraPosition(v: View): [number, number, number] {
  const sY = Math.sin(v.yaw);
  const cY = Math.cos(v.yaw);
  const sP = Math.sin(v.pitch);
  const cP = Math.cos(v.pitch);
  return [sY * cP * v.dist, sP * v.dist + 0.1, cY * cP * v.dist];
}

/** One frame: spin and momentum (not while dragging), friction, and the fade easing toward its target. */
export function stepView(v: View, dragging: boolean): View {
  const next = { ...v };
  if (!dragging) {
    if (next.auto) {
      next.yaw += AUTO_SPIN;
    }
    next.yaw += next.vy;
    next.pitch = clampPitch(next.pitch + next.vp);
    next.vy *= 0.95;
    next.vp *= 0.9;
  }
  next.fade += (next.fadeTo - next.fade) * 0.12;
  return next;
}

/** A drag by (dx, dy) pixels over dtFrames frames (at least 1): turns the view and sets the momentum it leaves behind. */
export function dragBy(v: View, dx: number, dy: number, dtFrames: number): View {
  const dt = Math.max(1, dtFrames);
  return {
    ...v,
    yaw: v.yaw - dx * 0.008,
    pitch: clampPitch(v.pitch + dy * 0.005),
    vy: (-dx * 0.008) / dt,
    vp: (dy * 0.005) / dt,
    auto: false,
  };
}

/** Choose a type: light only it, and (unless reduced motion) start turning the shortest way toward its anchor. */
export function selectType(v: View, anchor: readonly number[], reducedMotion: boolean): View {
  const next = { ...v, fadeTo: 1 };
  if (reducedMotion) {
    return { ...next, fade: 1 };
  }
  const raw = Math.atan2(anchor[0] ?? 0, anchor[2] ?? 0) - v.yaw;
  const delta = Math.atan2(Math.sin(raw), Math.cos(raw));
  return { ...next, vy: delta * 0.05, auto: false };
}

/** Clear the choice: every type lit again. */
export function clearType(v: View, reducedMotion: boolean): View {
  if (reducedMotion) {
    return { ...v, fadeTo: 0, fade: 0 };
  }
  return { ...v, fadeTo: 0 };
}

/** How long a type label takes to fade in once its cluster has gathered (M7 A1, F6). */
export const LABEL_FADE_MS = 200;

/** A label's opacity for a fly-in progress: 0 until the fly-in is 90% done, then a LABEL_FADE_MS fade to 1, so a label
 * never floats over a cluster that hasn't gathered yet. With reduced motion the progress is already 1. */
export function labelOpacity(progress: number): number {
  return Math.min(1, Math.max(0, (progress - 0.9) / (LABEL_FADE_MS / FLY_IN_MS)));
}

/** Fly-in progress 0..1 after elapsedMs; always 1 with reduced motion. */
export function flyInProgress(elapsedMs: number, reducedMotion: boolean): number {
  if (reducedMotion) return 1;
  return Math.min(1, Math.max(0, elapsedMs / FLY_IN_MS));
}

/** A closed horizontal ring at height y: segments + 1 points (the last equals the first), x 3 coordinates. */
export function ringPoints(radius: number, y: number, segments = 128): Float32Array {
  const arr = new Float32Array((segments + 1) * 3);
  for (let i = 0; i <= segments; i++) {
    const a = (i / segments) * Math.PI * 2;
    arr[i * 3] = Math.cos(a) * radius;
    arr[i * 3 + 1] = y;
    arr[i * 3 + 2] = Math.sin(a) * radius;
  }
  return arr;
}

/** Where a type's name label sits: just above its anchor. */
export function labelAnchor(anchor: readonly number[]): [number, number, number] {
  return [anchor[0] ?? 0, (anchor[1] ?? 0) + 0.12, anchor[2] ?? 0];
}

/** Where the ring labels (5%, 10%, ...) sit: on the ring radius, turned to stay beside the camera. */
export function tickAnchorAngle(yaw: number): number {
  return Math.atan2(Math.cos(yaw), Math.sin(yaw)) - 0.5;
}
