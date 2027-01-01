import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// What a first visitor gets when something is wrong (2026-12-30): the page's script is slow, fails or is not run, or the
// address does not exist. Before, the first three were a blank page, and the last showed the whole study.
const STUDY = "https://github.com/HMotaA/hugo-mota-portfolio/tree/main/projects/guatemala-emigration";

async function saysWhatIsWrong(page: Page) {
  await expect(page.getByText("This page needs its script")).toBeVisible();
  await expect(page.getByRole("link", { name: "read the study on GitHub" })).toHaveAttribute("href", STUDY);
}

test.describe("with no script", () => {
  test.use({ javaScriptEnabled: false });
  test("the page says that it needs one, and links to the study", async ({ page }) => {
    await page.goto("/");
    await saysWhatIsWrong(page);
  });
});

test("when the script does not arrive the page says so, and links to the study", async ({ page }) => {
  await page.route(/\.js$/, (route) => route.abort());
  await page.goto("/");
  await saysWhatIsWrong(page);
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
});

test("a slow script leaves the words up only until the page is there", async ({ page }) => {
  await page.route(/\.js$/, async (route) => {
    await new Promise((r) => setTimeout(r, 2500));
    await route.continue();
  });
  await page.goto("/", { waitUntil: "commit" });
  // Unseen at first, so a normal visit does not flash them.
  await expect(page.getByText("This page needs its script")).toHaveCount(1);
  await expect(page.getByText("This page needs its script")).toBeHidden({ timeout: 1 });
  await saysWhatIsWrong(page);
  await expect(page.locator("table.board tbody tr")).toHaveCount(22);
  await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
  await expect(page.getByText("This page needs its script")).toHaveCount(0);
});

for (const width of [320, 1280]) {
  test(`a missing page says so and leads to the study at ${width} px, with no script of its own`, async ({ page }) => {
    await page.setViewportSize({ width, height: 720 });
    const response = await page.goto("/no-such-page/deeper");
    expect(response?.status()).toBe(404);
    await expect(page.getByRole("heading", { level: 1, name: "Page not found" })).toBeVisible();
    expect((await page.locator("h1").boundingBox())?.y).toBeGreaterThanOrEqual(16);
    await expect(page.locator("script")).toHaveCount(0);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0);
    await page.getByRole("link", { name: "Guatemala emigration, 2008 to 2018" }).click();
    await expect(page.locator("table.board tbody tr")).toHaveCount(22);
    expect(new URL(page.url()).pathname).toBe("/");
  });
}

const HEADINGS = {
  board: "Departures",
  map: "Where and when",
  manifest: "Who left",
  desk: "Ask the study",
  findings: "What the study found, and how sure",
};

test("the headings below are the sections' own", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
  for (const [id, words] of Object.entries(HEADINGS)) await expect(page.locator(`#${id} h2`)).toHaveText(words);
});

// Each data file with JSON of another shape, as when an open page loads a newer version's file.
for (const [file, broken] of [
  ["tablero", ["board", "map"]],
  ["anios", ["map"]],
  ["brecha", ["map"]],
  ["manifiesto", ["manifest"]],
  ["mesa", ["desk"]],
  ["hallazgos", ["findings"]],
] as const) {
  test(`${file}.json of another shape costs its own section, not the page`, async ({ page }) => {
    await page.route(new RegExp(`${file}\\.json$`), (route) => route.fulfill({ json: {} }));
    await page.goto("/");
    await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5 - broken.length);
    await expect(page.locator("#limits")).toBeVisible();
    for (const id of broken) {
      const section = page.locator(`#${id}`);
      await expect(section.getByRole("alert")).toHaveText("This section could not be shown. Reload the page to try again.");
      await expect(section.getByRole("heading", { level: 2 })).toHaveText(HEADINGS[id]);
    }
  });
}

// The same with one field gone (2027-01-01): the section was drawn with "undefined", "NaN" or a count wrongly hidden.
for (const [file, field, broken] of [
  ["tablero", "cerca_puntos", ["board", "map"]],
  ["anios", "departamentos", ["map"]],
  ["brecha", "nivel", ["map"]],
  ["brecha", null, ["map"]],
  ["manifiesto", "departamentos", ["manifest"]],
  ["mesa", "nota", ["desk"]],
  ["hallazgos", "remesas", ["findings"]],
] as const) {
  test(`${file}.json ${field === null ? "that holds nothing" : `without ${field}`} costs its own section, and shows no "undefined"`, async ({ page }) => {
    await page.route(new RegExp(`${file}\\.json$`), async (route) => {
      const json = (await (await route.fetch()).json()) as Record<string, unknown>;
      await route.fulfill({ json: field === null ? null : Object.fromEntries(Object.entries(json).filter(([k]) => k !== field)) });
    });
    await page.goto("/");
    await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5 - broken.length);
    for (const id of broken) await expect(page.locator(`#${id}`).getByRole("alert")).toHaveText("This section could not be shown. Reload the page to try again.");
    await expect(page.locator("body")).not.toContainText(/undefined|NaN/);
  });
}
