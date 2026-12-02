# Brief B-025a: the galaxy scene in three.js (exact-code brief)

## Goal
Create `site/src/galaxy/webgl.ts` and `site/src/galaxy/scene.ts` **exactly** as given. The tests in
`site/tests/galaxy-scene.test.ts` and all other tests must pass. **Do not edit any test.**

This is an exact-code brief (M3 plan, section 3): GPU wiring and shaders ported from the story preview, where a
choice is a design decision, not a skill. The maths it calls (`geometry.ts`, `view.ts`) was written by you in B-024a/b.

## Files to read (only these)
- `site/tests/galaxy-scene.test.ts`
- **Do not open any other file.** Don't `cd`. Don't run `npm install` (three.js is installed).

## `site/src/galaxy/webgl.ts` (copy exactly)
```ts
/** True when the browser can give us a WebGL context (kept apart from scene.ts so pages don't load three.js to ask). */
export function hasWebGL(doc: Document = document): boolean {
  try {
    const canvas = doc.createElement("canvas");
    return Boolean(canvas.getContext("webgl2") ?? canvas.getContext("webgl"));
  } catch {
    return false;
  }
}
```

## `site/src/galaxy/scene.ts` (copy exactly)
```ts
/** The galaxy in three.js: one Points draw call for 31,294 customers, the yes-rate rings, the orbit camera, and label
 * positions handed back to the page every frame. All maths lives in geometry.ts and view.ts; this file only wires
 * them to the GPU. Shaders ported from the story preview. Call dispose() when the chapter unmounts. */
import {
  AdditiveBlending, BufferAttribute, BufferGeometry, Color, Line, LineDashedMaterial, PerspectiveCamera, Points, Scene,
  ShaderMaterial, Vector3, WebGLRenderer,
} from "three";
import type { Galaxy } from "../data/load";
import { color } from "../tokens";
import { delays, heightOf, mulberry32, pointColours, startPositions, worldPositions } from "./geometry";
import {
  cameraPosition, clearType, dragBy, flyInProgress, initialView, LOOK_AT, RING_RADIUS, RING_RATES, ringPoints,
  labelAnchor, selectType, stepView, tickAnchorAngle, viewDistance, type View,
} from "./view";

export const FLY_IN_SEED = 20261202;

/** A label's place on the canvas this frame, in CSS pixels; hidden when behind the camera. */
export interface LabelPlace {
  x: number;
  y: number;
  visible: boolean;
}

export interface GalaxyScene {
  /** Light one type (1-10) and turn toward it, or light all (null). */
  setSelected(typeId: number | null): void;
  /** Call on mount and whenever the canvas box changes. */
  resize(width: number, height: number, pixelRatio: number): void;
  dispose(): void;
}

export interface SceneOptions {
  reducedMotion: boolean;
  /** Called every frame: ten type label places (type 1 first), then the ring tick places (5%, 10%, 20%, 40%). */
  onLabels: (types: LabelPlace[], ticks: LabelPlace[]) => void;
}

const VERTEX = `attribute vec3 aStart; attribute vec3 color; attribute float aType; attribute float aYes; attribute float aDelay;
uniform float uProg; uniform float uSel; uniform float uFade; uniform float uPix; varying vec3 vColor; varying float vAlpha;
void main() { float p = clamp((uProg - aDelay * 0.45) / 0.55, 0.0, 1.0); p = 1.0 - pow(1.0 - p, 3.0);
  vec4 mv = modelViewMatrix * vec4(mix(aStart, position, p), 1.0); gl_Position = projectionMatrix * mv;
  float s = mix(1.0, abs(aType - uSel) < 0.5 ? 1.0 : 0.12, uFade);
  gl_PointSize = (aYes > 0.5 ? 5.2 : 2.6) * uPix * (2.6 / -mv.z) * (0.75 + 0.25 * s); vColor = color; vAlpha = (aYes > 0.5 ? 0.95 : 0.5) * s; }`;

const FRAGMENT = `varying vec3 vColor; varying float vAlpha;
void main() { float d = length(gl_PointCoord - 0.5); if (d > 0.5) discard; gl_FragColor = vec4(vColor, vAlpha * smoothstep(0.5, 0.05, d)); }`;

export function createGalaxyScene(canvas: HTMLCanvasElement, galaxy: Galaxy, options: SceneOptions): GalaxyScene {
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true });
  const scene = new Scene();
  const camera = new PerspectiveCamera(38, 1, 0.05, 50);

  const random = mulberry32(FLY_IN_SEED);
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new BufferAttribute(worldPositions(galaxy), 3));
  geometry.setAttribute("aStart", new BufferAttribute(startPositions(galaxy.n, random), 3));
  geometry.setAttribute("aDelay", new BufferAttribute(delays(galaxy.n, random), 1));
  geometry.setAttribute("color", new BufferAttribute(pointColours(galaxy), 3));
  geometry.setAttribute("aType", new BufferAttribute(Float32Array.from(galaxy.typeId, (t) => t - 1), 1));
  geometry.setAttribute("aYes", new BufferAttribute(Float32Array.from(galaxy.saidYes), 1));
  const uniforms = { uProg: { value: options.reducedMotion ? 1 : 0 }, uSel: { value: -1 }, uFade: { value: 0 }, uPix: { value: 1 } };
  const material = new ShaderMaterial({
    uniforms, vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthWrite: false, blending: AdditiveBlending,
  });
  scene.add(new Points(geometry, material));

  const ringMaterial = new LineDashedMaterial({ color: new Color(color.rule), dashSize: 0.035, gapSize: 0.03, transparent: true, opacity: 0.75 });
  const ringGeometries = RING_RATES.map((rate) => {
    const ringGeometry = new BufferGeometry();
    ringGeometry.setAttribute("position", new BufferAttribute(ringPoints(RING_RADIUS, heightOf(rate, galaxy.layout.height)), 3));
    const ring = new Line(ringGeometry, ringMaterial);
    ring.computeLineDistances();
    scene.add(ring);
    return ringGeometry;
  });

  let view: View = initialView(options.reducedMotion);
  let size = { width: 1, height: 1 };
  let dragId: number | null = null;
  let last = { x: 0, y: 0, t: 0 };
  let started = 0;
  let frameId = 0;
  const point = new Vector3();

  const place = (x: number, y: number, z: number): LabelPlace => {
    point.set(x, y, z).project(camera);
    return { x: ((point.x + 1) / 2) * size.width, y: ((1 - point.y) / 2) * size.height, visible: point.z <= 1 };
  };

  const onDown = (e: PointerEvent) => {
    dragId = e.pointerId;
    last = { x: e.clientX, y: e.clientY, t: performance.now() };
    view = { ...view, vy: 0, vp: 0, auto: false };
    canvas.setPointerCapture(e.pointerId);
  };
  const onMove = (e: PointerEvent) => {
    if (dragId !== e.pointerId) return;
    const now = performance.now();
    view = dragBy(view, e.clientX - last.x, e.clientY - last.y, (now - last.t) / 16);
    last = { x: e.clientX, y: e.clientY, t: now };
  };
  const onUp = () => {
    dragId = null;
  };
  canvas.addEventListener("pointerdown", onDown);
  canvas.addEventListener("pointermove", onMove);
  canvas.addEventListener("pointerup", onUp);
  canvas.addEventListener("pointercancel", onUp);

  const frame = (now: number) => {
    if (!started) started = now;
    uniforms.uProg.value = flyInProgress(now - started, options.reducedMotion);
    view = stepView(view, dragId !== null);
    uniforms.uFade.value = view.fade;
    camera.position.set(...cameraPosition(view));
    camera.lookAt(...LOOK_AT);
    renderer.render(scene, camera);
    const angle = tickAnchorAngle(view.yaw);
    options.onLabels(
      galaxy.layout.anchors.map((a) => place(...labelAnchor(a))),
      RING_RATES.map((rate) => place(Math.cos(angle) * RING_RADIUS, heightOf(rate, galaxy.layout.height), Math.sin(angle) * RING_RADIUS)),
    );
    frameId = requestAnimationFrame(frame);
  };
  frameId = requestAnimationFrame(frame);

  return {
    setSelected(typeId) {
      uniforms.uSel.value = typeId === null ? -1 : typeId - 1;
      const anchor = typeId === null ? undefined : galaxy.layout.anchors[typeId - 1];
      view = anchor ? selectType(view, anchor, options.reducedMotion) : clearType(view, options.reducedMotion);
    },
    resize(width, height, pixelRatio) {
      size = { width: Math.max(1, width), height: Math.max(1, height) };
      renderer.setPixelRatio(Math.min(2, pixelRatio));
      renderer.setSize(size.width, size.height, false);
      camera.aspect = size.width / size.height;
      if (size.width >= 900) camera.setViewOffset(size.width, size.height, -size.width * 0.12, 0, size.width, size.height);
      else camera.clearViewOffset();
      camera.updateProjectionMatrix();
      uniforms.uPix.value = (size.height / 520) * Math.min(2, pixelRatio);
      view = { ...view, dist: viewDistance(size.width) };
    },
    dispose() {
      cancelAnimationFrame(frameId);
      canvas.removeEventListener("pointerdown", onDown);
      canvas.removeEventListener("pointermove", onMove);
      canvas.removeEventListener("pointerup", onUp);
      canvas.removeEventListener("pointercancel", onUp);
      geometry.dispose();
      material.dispose();
      ringGeometries.forEach((g) => g.dispose());
      ringMaterial.dispose();
      renderer.dispose();
    },
  };
}
```

## How to work
- Write both files with the write tool, copying the content exactly; run commands from the current folder; don't `cd`.
- If a check fails, report the error in one line; never change the given code to make it pass.

## Rules
- Only these two files. No new dependencies.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`.
