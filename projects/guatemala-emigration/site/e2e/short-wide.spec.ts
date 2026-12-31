import { expect, test } from "@playwright/test";

// A short wide window (a laptop at 200% zoom, a phone on its side): at every step the pinned map and its whole key fit on
// the screen, and the year letters read at 11 px or more. Before 2026-12-30 the key's last lines were cut off, by up to
// 115 px. Below 384 px of height both can't hold: there the map scrolls away with its key.
const PINNED = [
  [821, 384], [821, 400], [844, 390], [890, 384], [900, 414], [932, 430], [821, 464], [821, 465], [960, 464], [1280, 465],
  [960, 500], [821, 511], [821, 513], [821, 540], [960, 540], [1024, 540], [1280, 540], [821, 576], [960, 576], [960, 600],
  [1024, 600], [1280, 600], [821, 609], [1000, 612], [821, 660], [1024, 719],
] as const;
const FREE = [[844, 340], [844, 360], [932, 340], [821, 300], [1280, 383]] as const;

for (const [width, height] of [...PINNED, ...FREE]) {
  const pinned = height >= 384;
  test(`at ${width}x${height} the map${pinned ? ", pinned," : ""} and its whole key can be read at every step`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await expect(page.locator("svg.map-stage")).toBeVisible();
    const pin = page.locator(".map-pin");
    expect(await pin.evaluate((e) => getComputedStyle(e).position)).toBe(pinned ? "sticky" : "static");
    for (const step of [1, 2, 3, 4, 5]) {
      const item = page.locator(`.map-steps li[data-step="${step}"]`);
      await item.evaluate((e) => {
        const box = e.getBoundingClientRect();
        window.scrollBy({ top: box.top + box.height / 2 - window.innerHeight / 2, behavior: "instant" });
      });
      if (pinned) {
        await expect(item).toHaveAttribute("aria-current", "step");
        expect((await pin.boundingBox())?.height, `step ${step}`).toBeLessThanOrEqual(height);
      } else {
        // The steps stand close together, so each is brought to the top to become the current one.
        await item.evaluate((e) => window.scrollBy({ top: e.getBoundingClientRect().top, behavior: "instant" }));
        await expect(item).toHaveAttribute("aria-current", "step");
        const map = await page.locator("svg.map-stage").boundingBox();
        expect(map?.height, "the map alone fits on the screen").toBeLessThanOrEqual(height);
      }
      // Steps 2 to 4 draw the rail: eleven years and "No year". A page with none of them must not pass.
      const labels = page.locator(".map-rail-label");
      await expect(labels, `year letters at step ${step}`).toHaveCount(step >= 2 && step <= 4 ? 12 : 0);
      const letters = await labels.evaluateAll((all) =>
        all.map((t) => parseFloat(getComputedStyle(t).fontSize) * ((t as SVGTextElement).getScreenCTM()?.d ?? 0)),
      );
      for (const size of letters) expect(size, `letters at step ${step}`).toBeGreaterThanOrEqual(11);
    }
  });
}
