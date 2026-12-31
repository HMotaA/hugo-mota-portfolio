import { expect, test } from "@playwright/test";

// Self-hosted fonts (M8 finishing, B-111): every family the tokens name loads from this site, none from elsewhere.
test("the three web fonts load from the site itself", async ({ page, baseURL }) => {
  const site = new URL(baseURL ?? "").host;
  const outside: string[] = [];
  page.on("request", (r) => {
    const u = new URL(r.url());
    if (u.host !== site && u.protocol.startsWith("http")) outside.push(u.host);
  });
  await page.goto("/");
  await page.evaluate(() => document.fonts.ready);
  const loaded = await page.evaluate(() =>
    [...document.fonts].filter((f) => f.status === "loaded").map((f) => f.family.replaceAll('"', "")),
  );
  expect(new Set(loaded)).toEqual(new Set(["Epilogue", "Inter", "IBM Plex Mono"]));
  expect(outside).toEqual([]);
  const h1 = await page.evaluate(async () => {
    await document.fonts.load('800 32px "Epilogue"');
    return document.fonts.check('800 32px "Epilogue"');
  });
  expect(h1).toBe(true);
});

test("the preloaded display face is served as a font", async ({ page, request }) => {
  await page.goto("/");
  const href = await page.getAttribute('link[rel="preload"][as="font"]', "href");
  expect(href).toMatch(/\/assets\/epilogue-latin-[\w-]+\.woff2$/);
  const res = await request.get(href ?? "");
  expect(res.status()).toBe(200);
  expect((await res.body()).subarray(0, 4).toString("latin1")).toBe("wOF2");
});
