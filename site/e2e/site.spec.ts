import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const CHAPTERS = [
  ["/", "Meet them"], ["/types", "Ten kinds of people"], ["/persona", "What the numbers can't see"],
  ["/why", "Why they say yes or no"], ["/try", "Try it"], ["/trust", "Can we trust it?"], ["/built", "How it's built"],
] as const;

test.describe("cold links", () => {
  for (const [path, title] of CHAPTERS) {
    for (const query of ["", "?type=3"]) {
      test(`${path}${query} opens its chapter`, async ({ page }) => {
        const response = await page.goto(`${path}${query}`);
        expect(response?.status()).toBe(200);
        await expect(page).toHaveTitle(`${title} · Customer Behavior Lab`);
        await expect(page.getByRole("navigation", { name: "Chapters" }).getByRole("link", { name: new RegExp(title.replace(/[?']/g, ".")) }))
          .toHaveAttribute("aria-current", "page");
        if (query) await expect(page.getByRole("navigation", { name: "Chapters" }).getByRole("link").first()).toHaveAttribute("href", "/?type=3");
      });
    }
  }

  test("an unknown path gets the 404 page with status 404", async ({ page }) => {
    const response = await page.goto("/no-such-chapter");
    expect(response?.status()).toBe(404);
    await expect(page.getByRole("heading", { level: 1, name: "Page not found" })).toBeVisible();
  });
});

test.describe("accessibility", () => {
  for (const [path] of CHAPTERS) {
    test(`${path} has no serious or critical axe issue`, async ({ page }) => {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      const results = await new AxeBuilder({ page }).analyze();
      const bad = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
      expect(bad.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([]);
    });
  }
});

test.describe("the galaxy", () => {
  test("draws with WebGL and pins the ten labels", async ({ page }) => {
    await page.goto("/");
    const canvas = page.locator(".sky canvas");
    await expect(canvas).toBeVisible();
    await expect.poll(() => page.locator(".labels button[style*='translate']").count(), { timeout: 15_000 }).toBe(10);
    const drawn = await canvas.evaluate((c: HTMLCanvasElement) => {
      const gl = c.getContext("webgl2") ?? c.getContext("webgl");
      return gl !== null && !gl.isContextLost();
    });
    expect(drawn).toBe(true);
  });

  test("memory stays flat over 300 frames", async ({ page }) => {
    await page.goto("/");
    await expect.poll(() => page.locator(".labels button[style*='translate']").count(), { timeout: 15_000 }).toBe(10);
    const frames = (n: number) => page.evaluate((count) => new Promise<void>((done) => {
      let left = count;
      const tick = () => (--left <= 0 ? done() : requestAnimationFrame(tick));
      requestAnimationFrame(tick);
    }), n);
    const heap = () => page.evaluate(() => (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize ?? 0);
    await frames(60);
    const before = await heap();
    await frames(300);
    const after = await heap();
    expect(after - before).toBeLessThan(5 * 1024 * 1024);
  });

  test("picking a type in the list lights it and writes the URL", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /Retirees/ }).click();
    await expect(page).toHaveURL(/\?type=9$/);
    await expect(page.locator(".labels button.sel")).toHaveText("Retirees");
    await expect(page.getByText("Retirees: 1,025 customers; 19 in 100 said yes.")).toBeVisible();
  });

  test("without WebGL the list still works", async ({ browser }) => {
    const context = await browser.newContext();
    const page = await context.newPage();
    await page.addInitScript(() => {
      const original = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, kind: string, ...rest: unknown[]) {
        return kind.startsWith("webgl") ? null : (original as (...a: unknown[]) => unknown).call(this, kind, ...rest);
      } as typeof original;
    });
    await page.goto("/");
    await expect(page.getByText(/can't show the 3D view/)).toBeVisible();
    await expect(page.locator(".sky canvas")).toHaveCount(0);
    await page.getByRole("button", { name: /Technicians/ }).click();
    await expect(page).toHaveURL(/\?type=4$/);
    await context.close();
  });
});

test.describe("galaxy labels", () => {
  for (const [width, height] of [[1440, 900], [768, 1024], [375, 812]] as const) {
    test(`at ${width} px the shown labels stay inside the canvas, apart and off the text`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.goto("/?type=10");
      await expect.poll(() => page.locator(".labels button[style*='translate']").count(), { timeout: 15_000 }).toBe(10);
      await page.waitForTimeout(500);
      const check = await page.evaluate(() => {
        const canvas = document.querySelector(".sky canvas")?.getBoundingClientRect();
        const texts = [...document.querySelectorAll(".copy .inner > *")].map((t) => t.getBoundingClientRect());
        const shown = [...document.querySelectorAll<HTMLElement>(".labels button")]
          .filter((b) => getComputedStyle(b).visibility === "visible")
          .map((b) => b.getBoundingClientRect());
        const apart = (a: DOMRect, b: DOMRect) => a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top;
        const pairs = shown.flatMap((a, i) => shown.slice(i + 1).map((b) => apart(a, b)));
        return {
          shown: shown.length,
          inside: canvas ? shown.every((r) => r.left >= canvas.left && r.right <= canvas.right + 0.5 && r.top >= canvas.top && r.bottom <= canvas.bottom + 0.5) : false,
          apart: pairs.every(Boolean),
          offText: shown.every((r) => texts.every((t) => apart(r, t) || t.bottom <= (canvas?.top ?? 0))),
          chosenShown: [...document.querySelectorAll<HTMLElement>(".labels button.sel")].some((b) => getComputedStyle(b).visibility === "visible"),
        };
      });
      expect(check.shown).toBeGreaterThanOrEqual(5);
      expect(check).toMatchObject({ inside: true, apart: true, offText: true, chosenShown: true });
    });
  }

  test("reduced motion shows the end state: no fly-in, no spin", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/");
    await expect.poll(() => page.locator(".labels button[style*='translate']").count(), { timeout: 15_000 }).toBe(10);
    const first = await page.locator(".labels button").first().getAttribute("style");
    await page.waitForTimeout(1000);
    expect(await page.locator(".labels button").first().getAttribute("style")).toBe(first);
  });
});

test.describe("speed meter and icon", () => {
  test("?fps shows a frame rate after about 7 s; without it nothing shows", async ({ page }) => {
    await page.goto("/?fps");
    await expect(page.getByRole("status")).toHaveText(/^\d+\.\d fps over 5 s$/, { timeout: 20_000 });
    await page.goto("/");
    await expect(page.getByRole("status")).toHaveCount(0);
  });

  test("the favicon is served", async ({ request }) => {
    const response = await request.get("/favicon.svg");
    expect(response.status()).toBe(200);
    expect(await response.text()).toContain("<svg");
  });
});

test.describe("chapter 2", () => {
  test("ten cards of 100 figures; the choice travels to chapter 1", async ({ page }) => {
    await page.goto("/types");
    await expect(page.locator(".tcard")).toHaveCount(10);
    await expect(page.locator(".tcard").first().locator(".fig")).toHaveCount(100);
    await page.getByRole("button", { name: /Married graduates/ }).click();
    await page.getByRole("navigation", { name: "Chapters" }).getByRole("link", { name: /Meet them/ }).click();
    await expect(page).toHaveURL(/\/\?type=6$/);
    await expect(page.getByText(/^Married graduates: /)).toBeVisible();
  });
});
