import { expect, test } from "@playwright/test";

// The page side of tests/figures-data.test.ts: each chapter, as a first-time reader opens it (no type picked, the
// default seed), shows these figures as written. The data test checks each one against the file it comes from.
const SHOWN: Record<string, string[]> = {
  "/persona": [
    "The message 4% (91 refusals)",
    "37, admin, married, high school",
    "The algorithm's estimate: 62% chance of a yes",
    "59, admin, divorced, professional course",
    "The algorithm's estimate: 68% chance of a yes",
  ],
  "/why": ["5.9%", "5.5%", "4.3%", "88 refusals, from every recorded customer of this type"],
  "/try": [
    "App push leads for Previous responders: within 1 point of the best in 142 of 200 futures (Leaning)",
    "worth contacting above 15.9×",
    "worth contacting above 14.5×",
    "worth contacting above 14.2×",
    "worth contacting above 13.8×",
    "worth contacting above 12.2×",
    "worth contacting above 13.5×",
    "worth contacting above 11.3×",
    "17 of 20 versions agree · worth contacting above 9.2×",
    "worth contacting above 3.2×",
  ],
  "/trust": [
    "range −8.9 points to −4.9 points",
    "The ten types alone: missed (26%)",
    "0.689 (with the types, 0.690)",
    "the order of the types (0.19)",
    "middle error per type was 2.4 points",
    "120 of the 169 customers the algorithm wrongly called likely",
    "80 of the 565 it wrongly called unlikely",
    "they doubted 78% of its correct “likely” calls and 71% of its wrong ones",
    "The algorithm: 64% chance · really: said no",
    "The algorithm: 54% chance · really: said no",
    "it predicted 38% against the real 52%",
    "Young manual workers (54)",
    "Service workers (144)",
    "Technicians (117)",
    "Married graduates (216)",
    "Young singles (192)",
    "Retirees (203)",
    "Previous responders (711)",
  ],
  "/built": [
    "Marital: married to single (n=23)",
    "Marital: married to divorced (n=23)",
    "its 95% range excludes 0",
    "allow shifts of up to 15.6 points",
    "passed its hand check at exactly 34 of 40",
  ],
};

// Chapter 7's sources table: the value cell of each row, by its label.
const TABLE: [string, string][] = [
  ["Rows in the bank's file", "41,188"],
  ["Customers held back for testing (2008–09, 20%)", "7,824"],
  ["Customers of 2010, locked until the final test", "2,058"],
  ["Average share of a customer's strongest type", "82%"],
  ["Random forest: ranking quality out of fold (AUC, 5 folds)", "0.73"],
  ["Check 1: largest bias of any cell (logit scale)", "0.058"],
  ["Model-error noise added to every cell (logit scale)", "0.035"],
  ["AI persona answers recorded for 2008–09 customers (three moments each)", "6,174"],
  ["Passed the automated checks (format, gate order, English, figures in the facts)", "5,719"],
  ["Shown in chapter 3 (four customers per type, three moments)", "120"],
];

test("/built: each sources-table row shows its value", async ({ page }) => {
  await page.goto("/built");
  for (const [label, value] of TABLE) {
    const row = page.locator("table.facts tbody tr").filter({ has: page.locator("th, td", { hasText: label }) });
    await expect.soft(row.locator('td[data-label="Value"]'), label).toHaveText(value);
  }
});

for (const [path, figures] of Object.entries(SHOWN)) {
  test(`${path} shows its figures as the data gives them`, async ({ page }) => {
    await page.goto(path);
    const main = page.locator("main");
    for (const figure of figures) await expect.soft(main, figure).toContainText(figure);
  });
}
