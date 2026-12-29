import { expect, test } from "@playwright/test";
import type { Desk } from "../src/data/types";

// No query, no field name and no section id in any example answer (M10, proposal D), and the recorded text one link away.
test("every open ticket reads in plain words, and the data file with the recorded text opens", async ({ page }) => {
  await page.goto("/");
  const tickets = page.locator(".desk-ticket");
  await expect(tickets).toHaveCount(12);
  for (const ticket of await tickets.all()) {
    await ticket.getByRole("button").click();
    await expect(ticket.locator(".desk-answer")).toBeVisible();
    expect(await ticket.innerText()).not.toMatch(/\bSELECT\b|\b\w+_\w+\b|\bverificado\b/);
    // A section id is a heading turned into a slug: a number and words joined by hyphens.
    expect(await ticket.innerText()).not.toMatch(/\b\d+-[a-z]+(?:-[a-z0-9]+)+/);
  }
  const href = await page.locator("#desk").getByRole("link", { name: "the data file" }).getAttribute("href");
  const file = await page.request.get(href ?? "/missing");
  expect(file.status()).toBe(200);
  expect(await file.text()).toContain("SELECT ");
});

// The page says that every answer not shown as recorded is marked "Reworded". Each piece of text on the page, source
// lines included, is held against the served record, so the mark can be neither missing nor given for nothing.
test("the Reworded mark is on exactly the tickets whose text differs from the record", async ({ page }) => {
  await page.goto("/");
  const desk = (await (await page.request.get("/data/mesa.json")).json()) as Desk;
  const tickets = page.locator(".desk-ticket");
  await expect(tickets).toHaveCount(desk.respuestas.length);
  const flat = (s: string) => s.replace(/\s+/g, " ").trim();
  const seen: { qid: string; differs: string[]; marked: boolean }[] = [];
  for (const [i, a] of desk.respuestas.entries()) {
    const ticket = tickets.nth(i);
    await ticket.getByRole("button").click();
    await expect(ticket.locator(`#answer-${a.qid}`)).toBeVisible();
    const texts = async (selector: string) => (await ticket.locator(selector).allTextContents()).map(flat);
    const paragraphs = await texts(".desk-answer > p:not(.desk-badges, .desk-reworded)");
    const pairs: [piece: string, shown: string[], recorded: string[]][] = [
      ["question", await texts(".desk-question"), [a.question]],
      ["answer", paragraphs.slice(0, 1), [a.answer_short]],
      ["claims", await texts(".desk-claims li"), a.refused ? [] : a.claims.map((c) => `${c.text} [${c.citation_ids.join(", ")}]`)],
      // A printed cell is shown by its page and check status, any other source by its recorded place.
      ["sources", await texts(".desk-sources dd"), a.citations.map((c) => (c.kind === "scan_cell" ? `page ${c.page}, ${c.status}` : c.locator))],
    ];
    const differs = pairs.filter(([, shown, recorded]) => JSON.stringify(shown) !== JSON.stringify(recorded.map(flat))).map(([piece]) => piece);
    const closest = a.refused ? a.closest_honest_answer : null;
    if (closest && !paragraphs.some((p) => p.endsWith(flat(closest)))) differs.push("closest answer");
    seen.push({ qid: a.qid, differs, marked: (await ticket.locator(".desk-reworded").count()) === 1 });
  }
  expect(seen.filter((t) => t.marked !== t.differs.length > 0)).toEqual([]);
  // Both kinds are in the record, so the comparison can fail either way.
  expect(new Set(seen.map((t) => t.marked)).size).toBe(2);
});
