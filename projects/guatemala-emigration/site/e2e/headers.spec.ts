import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

// The built site under the exact headers that Cloudflare Pages will send (dist/_headers; scripts/serve-dist.mjs sends them
// too): every chapter opened and every control used, with nothing refused by the browser (2026-12-30).
const EXPECTED = {
  "x-robots-tag": "noindex",
  "content-security-policy":
    "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self'; " +
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  "x-content-type-options": "nosniff",
  "referrer-policy": "strict-origin-when-cross-origin",
};

test("the build writes these headers, for every path, and no others", () => {
  const [path, ...lines] = readFileSync("dist/_headers", "utf8").trimEnd().split("\n");
  expect(path).toBe("/*");
  expect(Object.fromEntries(lines.map((l) => [l.slice(0, l.indexOf(":")).trim().toLowerCase(), l.slice(l.indexOf(":") + 1).trim()])))
    .toEqual(EXPECTED);
});

for (const width of [375, 1280]) {
  test(`at ${width} px every chapter works under the headers, with no error in the console`, async ({ page }) => {
    const said: string[] = [];
    page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") said.push(m.text()); });
    page.on("pageerror", (e) => said.push(String(e)));
    page.on("requestfailed", (r) => said.push(`failed: ${r.url()}`));
    await page.setViewportSize({ width, height: 800 });
    const response = await page.goto("/");
    expect(response?.headers()).toMatchObject(EXPECTED);
    await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
    await page.evaluate(() => document.fonts.ready);
    expect(await page.evaluate(() => [...document.fonts].filter((f) => f.status === "error").length)).toBe(0);
    for (const step of [1, 2, 3, 4, 5]) {
      await page.locator(`.map-steps li[data-step="${step}"] > p`).first().scrollIntoViewIfNeeded();
    }
    // The colours that the key gets from the script (inline styles) are there.
    await page.locator('.map-steps li[data-step="1"] > p').first().evaluate((e) => e.scrollIntoView({ block: "center" }));
    const colours = () => page.locator(".map-legend-bands .map-legend-swatch").evaluateAll((all) =>
      new Set(all.map((e) => getComputedStyle(e).backgroundColor)).size);
    await expect.poll(colours).toBe(5);
    await page.getByRole("slider").focus();
    await page.keyboard.press("ArrowRight");
    await expect(page.locator(".map-callout")).toBeVisible();
    await page.getByRole("button", { name: "Show the figures as a table" }).click();
    await expect(page.locator("#map-table table")).toHaveCount(5);
    const tickets = page.locator(".desk-ticket button[aria-expanded]");
    await expect(tickets).toHaveCount(12);
    for (const ticket of await tickets.all()) {
      await ticket.click();
      await expect(ticket).toHaveAttribute("aria-expanded", "true");
    }
    for (const link of await page.locator(".section-nav a").all()) {
      await link.click();
      const href = (await link.getAttribute("href")) ?? "";
      await expect(page.locator(href)).toBeInViewport();
    }
    expect(said).toEqual([]);
  });
}

test("the check sees a page that the policy breaks", async ({ page }) => {
  const said: string[] = [];
  page.on("console", (m) => { if (m.type() === "error") said.push(m.text()); });
  await page.goto("/");
  await page.evaluate(() => {
    const planted = document.createElement("script");
    planted.textContent = "document.title = 'planted'";
    document.head.append(planted);
  });
  await expect.poll(() => said.join(" ")).toContain("Content Security Policy");
  expect(await page.title()).not.toBe("planted");
});
