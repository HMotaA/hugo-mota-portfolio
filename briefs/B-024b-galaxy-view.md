# Brief B-024b: galaxy maths, part 2, camera and rings (spec brief, TypeScript)

## Goal
Create `site/src/galaxy/view.ts` with the header below (copy exactly) and the functions after it. The tests in
`site/tests/galaxy-view.test.ts` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/galaxy-view.test.ts`
- **Do not open any other file.** Don't `cd`. Don't run `npm install`.

## Context
The galaxy turns slowly until the viewer drags it; a drag leaves momentum that fades. Choosing a type dims the others
and turns the camera toward that type. Rings mark yes-rates of 5%, 10%, 20% and 40%. All of this is pure maths on a
plain `View` object, returned as a **new** object (never mutate the argument). With reduced motion there is no spin,
no fly-in and no turning: the galaxy rests in its end state.

## Header (copy exactly)
```ts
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
```

## Functions (exact signatures and steps; no extra conditions)
```ts
const clampPitch = (p: number): number => Math.max(PITCH_MIN, Math.min(PITCH_MAX, p));   // not exported

/** The opening view: spinning unless the viewer prefers reduced motion. */
export function initialView(reducedMotion: boolean): View
//   { yaw: 0.6, pitch: 0.32, vy: 0, vp: 0, dist: 3.6, auto: !reducedMotion, fade: 0, fadeTo: 0 }

/** Camera distance for a canvas width: further out on phones. */
export function viewDistance(width: number): number            // width < 640 ? 4.3 : 3.6

/** Camera position on the orbit: (sin yaw cos pitch, sin pitch, cos yaw cos pitch) x dist, raised by 0.1. */
export function cameraPosition(v: View): [number, number, number]
//   [sin(yaw)*cos(pitch)*dist, sin(pitch)*dist + 0.1, cos(yaw)*cos(pitch)*dist]

/** One frame: spin and momentum (not while dragging), friction, and the fade easing toward its target. */
export function stepView(v: View, dragging: boolean): View
//   next = { ...v }
//   if !dragging: (if next.auto: next.yaw += AUTO_SPIN); next.yaw += next.vy; next.pitch = clampPitch(next.pitch + next.vp);
//                 next.vy *= 0.95; next.vp *= 0.9
//   always: next.fade += (next.fadeTo - next.fade) * 0.12;  return next

/** A drag by (dx, dy) pixels over dtFrames frames (at least 1): turns the view and sets the momentum it leaves behind. */
export function dragBy(v: View, dx: number, dy: number, dtFrames: number): View
//   dt = Math.max(1, dtFrames)
//   { ...v, yaw: v.yaw - dx*0.008, pitch: clampPitch(v.pitch + dy*0.005), vy: (-dx*0.008)/dt, vp: (dy*0.005)/dt, auto: false }

/** Choose a type: light only it, and (unless reduced motion) start turning the shortest way toward its anchor. */
export function selectType(v: View, anchor: readonly number[], reducedMotion: boolean): View
//   next = { ...v, fadeTo: 1 }
//   if reducedMotion: return { ...next, fade: 1 }
//   raw = Math.atan2(anchor[0] ?? 0, anchor[2] ?? 0) - v.yaw;  delta = Math.atan2(Math.sin(raw), Math.cos(raw))
//   return { ...next, vy: delta * 0.05, auto: false }

/** Clear the choice: every type lit again. */
export function clearType(v: View, reducedMotion: boolean): View
//   reducedMotion ? { ...v, fadeTo: 0, fade: 0 } : { ...v, fadeTo: 0 }

/** Fly-in progress 0..1 after elapsedMs; always 1 with reduced motion. */
export function flyInProgress(elapsedMs: number, reducedMotion: boolean): number
//   reducedMotion ? 1 : Math.min(1, Math.max(0, elapsedMs / FLY_IN_MS))

/** A closed horizontal ring at height y: segments + 1 points (the last equals the first), x 3 coordinates. */
export function ringPoints(radius: number, y: number, segments = 128): Float32Array
//   for i in 0..segments (inclusive): a = (i / segments) * Math.PI * 2; point i = (cos(a)*radius, y, sin(a)*radius)

/** Where a type's name label sits: just above its anchor. */
export function labelAnchor(anchor: readonly number[]): [number, number, number]
//   [anchor[0] ?? 0, (anchor[1] ?? 0) + 0.12, anchor[2] ?? 0]

/** Where the ring labels (5%, 10%, ...) sit: on the ring radius, turned to stay beside the camera. */
export function tickAnchorAngle(yaw: number): number             // Math.atan2(Math.cos(yaw), Math.sin(yaw)) - 0.5
```

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `site/src/galaxy/view.ts`. No new dependencies. No colour literals, no `console`, no `Math.random`.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
