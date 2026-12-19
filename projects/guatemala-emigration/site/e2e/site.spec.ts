import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("the shell loads with no axe violations", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("navigation", { name: "Sections" })).toBeAttached();
  await expect(page.getByText("Guatemala emigration, 2008 to 2018")).toBeVisible();
  const result = await new AxeBuilder({ page }).analyze();
  expect(result.violations).toEqual([]);
});

test("a missing page answers 404", async ({ page }) => {
  const response = await page.goto("/no-such-page");
  expect(response?.status()).toBe(404);
});
