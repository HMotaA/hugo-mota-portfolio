import type { Page } from "@playwright/test";

/** Helpers for the tests that measure the galaxy frame by frame (F2 and F7). A frame is measured only when the galaxy
 * has stopped: a drag leaves momentum that decays 5% a frame (src/galaxy/view.ts), and on a slow machine (CI's software
 * WebGL) that drift lasts seconds, so a box read before the screenshot no longer matched the picture (PR #21, CI run
 * 50436485120: a label measured 35.7% under 4.5:1 on bare points, its pill having moved on).
 *
 * The galaxy is frozen with Playwright's fake clock (F-GALAXY-STILL, 2026-12-19): waiting for it to stop in real time
 * gave up under load ("no still frame in 3 tries", load average about 16). The galaxy draws only from
 * requestAnimationFrame and times drags with performance.now(), both of which the clock controls, so with the clock
 * paused nothing moves; each turn then runs the clock forward a fixed time, so every frame is the same on any machine.
 * The site's code is unchanged. */

/** Time run after each turn: 60 frames. A drag ends with a 1 px move straight down, so it leaves no sideways momentum,
 * and the pitch momentum decays 10% a frame; after 60 frames it is under 0.2% of its start. */
const REST_MS = 1000;

/** Install the fake clock. Call before page.goto. */
export const installClock = (page: Page) => page.clock.install();

/** Pause the clock and run it forward until the galaxy has come to rest: the fly-in, then any momentum. */
export async function freeze(page: Page): Promise<void> {
  const now = await page.evaluate(() => Date.now());
  await page.clock.pauseAt(now + 50);
  await page.clock.runFor(REST_MS);
}

export const EIGHTH_PX = Math.round((2 * Math.PI) / 8 / 0.008);

/** Where every galaxy label sits now (its inline transform and visibility), as one string to compare. */
const pose = (page: Page) =>
  page.evaluate(() => [...document.querySelectorAll<HTMLElement>(".labels > *")].map((n) => `${n.style.transform}|${n.style.visibility}`).join(";"));

/** Turn the galaxy by px pixels of drag across an empty corner of the stage. The last move is straight down by one
 * pixel, so the drag leaves no sideways momentum; then run the paused clock until the galaxy is at rest. */
export async function turnBy(page: Page, width: number, px: number): Promise<void> {
  const x0 = width - 80, y = 760;
  await page.mouse.move(x0, y);
  await page.mouse.down();
  await page.mouse.move(x0 - px, y, { steps: 40 });
  await page.mouse.move(x0 - px, y + 1);
  await page.mouse.up();
  await page.clock.runFor(REST_MS);
}

/** An eighth of a turn. */
export const turnEighth = (page: Page, width: number) => turnBy(page, width, EIGHTH_PX);

/** Take a screenshot of a frame. With the clock paused the labels cannot move; the pose is still compared before and
 * after the screenshot, and a difference fails the test at once (the freeze did not hold). */
export async function stillShot(page: Page): Promise<Buffer> {
  const before = await pose(page);
  const png = await page.screenshot();
  if ((await pose(page)) !== before) throw new Error("the galaxy moved while frozen: the fake clock did not hold it");
  return png;
}
