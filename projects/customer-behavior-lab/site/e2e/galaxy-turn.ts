import { expect, type Page } from "@playwright/test";

/** Helpers for the tests that measure the galaxy frame by frame (F2 and F7). A frame is measured only when the galaxy
 * has stopped: a drag leaves momentum that decays 5% a frame (src/galaxy/view.ts), and on a slow machine (CI's software
 * WebGL) that drift lasts seconds, so a box read before the screenshot no longer matched the picture (PR #21, CI run
 * 50436485120: a label measured 35.7% under 4.5:1 on bare points, its pill having moved on). */

export const EIGHTH_PX = Math.round((2 * Math.PI) / 8 / 0.008);

/** Where every galaxy label sits now (its inline transform and visibility), as one string to compare. */
const pose = (page: Page) =>
  page.evaluate(() => [...document.querySelectorAll<HTMLElement>(".labels > *")].map((n) => `${n.style.transform}|${n.style.visibility}`).join(";"));

/** Wait until the labels have not moved for 400 ms (the galaxy has stopped), up to 20 s. */
export async function settle(page: Page): Promise<void> {
  let before = await pose(page);
  await expect
    .poll(async () => {
      await page.waitForTimeout(400);
      const now = await pose(page);
      const still = now === before;
      before = now;
      return still;
    }, { timeout: 20_000, intervals: [0] })
    .toBe(true);
}

/** Turn the galaxy an eighth of a turn by dragging across an empty corner of the stage. The last move is straight
 * down by one pixel, so the drag leaves no sideways momentum; then wait until it has stopped. */
export async function turnEighth(page: Page, width: number): Promise<void> {
  const x0 = width - 80, y = 760;
  await page.mouse.move(x0, y);
  await page.mouse.down();
  await page.mouse.move(x0 - EIGHTH_PX, y, { steps: 40 });
  await page.mouse.move(x0 - EIGHTH_PX, y + 1);
  await page.mouse.up();
  await settle(page);
}

/** Take a screenshot of a still frame: the labels' pose must be the same before and after it, or the frame is taken
 * again (at most 3 times). */
export async function stillShot(page: Page): Promise<Buffer> {
  for (let i = 0; i < 3; i++) {
    const before = await pose(page);
    const png = await page.screenshot();
    if ((await pose(page)) === before) return png;
    await settle(page);
  }
  throw new Error("the galaxy kept moving: no still frame in 3 tries");
}
