import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { smallText } from "./text-floor";

const CHAPTERS = [
  ["/", "Who are the customers?"], ["/types", "Who says yes?"], ["/persona", "Why do they say no? AI personas answer"],
  ["/why", "Which channel reaches them?"], ["/try", "What would my offer do?"], ["/trust", "Did the algorithm hold up a year later?"],
  ["/built", "What's real, what's synthetic?"],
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
    await page.getByRole("navigation", { name: "Chapters" }).getByRole("link", { name: /Who are the customers\?/ }).click();
    await expect(page).toHaveURL(/\/\?type=6$/);
    await expect(page.getByText(/^Married graduates: /)).toBeVisible();
  });
});

test.describe("the engine stays out of the home page", () => {
  test("engine.json is fetched by chapters 4 and 5 only", async ({ page }) => {
    const asked: string[] = [];
    page.on("request", (r) => asked.push(new URL(r.url()).pathname));
    for (const path of ["/", "/types", "/built"]) {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
    }
    expect(asked).not.toContain("/data/v1/engine.json");
    await page.goto("/why");
    await page.waitForLoadState("networkidle");
    expect(asked).toContain("/data/v1/engine.json");
  });

  test("chapters 4 and 5 never download the galaxy", async ({ page }) => {
    const asked: string[] = [];
    page.on("request", (r) => asked.push(new URL(r.url()).pathname));
    for (const path of ["/why?type=9", "/try?type=9&seed=42"]) {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
    }
    expect(asked).toContain("/data/v1/types.json");
    expect(asked).not.toContain("/data/v1/galaxy.json");
  });
});

test.describe("chapter 3", () => {
  test("four customers, their AI personas' answers, the honest line first; only types.json and persona.json load", async ({ page }) => {
    const data: string[] = [];
    page.on("request", (request) => {
      if (request.url().includes("/data/v1/")) data.push(new URL(request.url()).pathname);
    });
    await page.goto("/persona?type=9");
    await expect(page.locator(".people > .person")).toHaveCount(4);
    await expect(page.locator(".honest")).toContainText("not the customers' own words");
    await expect(page.locator(".person").first().locator(".answer").first()).toContainText("AI persona of customer #8951");
    await expect(page.getByText("Loading the chapter…")).toHaveCount(0);
    expect([...new Set(data)].sort()).toEqual(["/data/v1/persona.json", "/data/v1/types.json"]);
  });

  test("the moments and the card open on demand", async ({ page }) => {
    await page.goto("/persona?type=9");
    const first = page.locator(".person").first();
    await expect(first.locator(".moments")).toBeHidden();
    await first.getByText("Three moments").click();
    await expect(first.locator(".moments > li")).toHaveCount(3);
    await first.getByText("Show the persona's card").click();
    await expect(first.locator(".card > li").first()).toContainText("You are a real bank customer in Portugal.");
  });
});

test.describe("chapter 4", () => {
  test("the rivers for the chosen type, with the Synthetic badge and a table", async ({ page }) => {
    await page.goto("/why?type=9");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("Synthetic");
    await expect(page.locator(".riverlist .river")).toHaveCount(4);
    await expect(page.locator(".riverlist .river .lab")).toHaveText(["App push", "SMS", "Email", "Phone call"]);
    await expect(page.locator(".lede b").first()).toHaveText("Retirees");
    await page.getByText("Show as a table").click();
    await expect(page.getByRole("table", { name: "Out of 100 contacted on each channel" }).getByRole("row")).toHaveCount(5);
  });

  test("picking a type writes ?type= and survives a reload", async ({ page }) => {
    await page.goto("/why?type=9");
    await expect(page.locator(".riverlist .river")).toHaveCount(4);
    await page.getByRole("combobox", { name: "Type" }).selectOption("3");
    await expect(page).toHaveURL(/\/why\/?\?type=3$/); // live serves /why/ (Pages redirect)
    const numbers = await page.locator(".riverlist .rnum").allTextContents();
    await page.reload();
    await expect(page.locator(".riverlist .rnum")).toHaveText(numbers);
  });
});

test.describe("chapter 5", () => {
  const drawn = (page: import("@playwright/test").Page) =>
    page.locator("canvas.fan").evaluate((c: HTMLCanvasElement) => {
      const data = c.getContext("2d")?.getImageData(0, 0, c.width, c.height).data ?? new Uint8ClampedArray();
      let painted = 0;
      for (let i = 3; i < data.length; i += 4) if ((data[i] ?? 0) > 0) painted++;
      return painted;
    });

  test("the futures are drawn in a Web Worker, so the page stays responsive (B-055)", async ({ page }) => {
    const worker = page.waitForEvent("worker");
    await page.goto("/try?type=9&seed=42");
    expect((await worker).url()).toMatch(/\/assets\/worker-[\w-]+\.js$/);
    await expect(page.locator(".verdict")).toHaveText(/leads for Retirees/);
    await expect(page.getByText("Loading the chapter…")).toHaveCount(0);
  });

  test("200 futures drawn, then the verdict; the table gives the numbers", async ({ page }) => {
    await page.goto("/try?type=9&seed=42");
    await expect(page.locator("canvas.fan")).toHaveAttribute("data-done", "true", { timeout: 10_000 });
    expect(await drawn(page)).toBeGreaterThan(1000);
    await expect(page.locator(".verdict")).toHaveText(/leads for Retirees: within 1 point of the best in \d+ of 200 futures \((Robust|Leaning|Depends on assumptions)\)/);
    await page.getByText("Show as a table").click();
    await expect(page.getByRole("table").getByRole("row")).toHaveCount(5);
  });

  test("Run again writes the next seed; a reload or a shared link shows the same futures", async ({ page }) => {
    await page.goto("/try?type=9&seed=42");
    await expect(page.locator("canvas.fan")).toHaveAttribute("data-done", "true", { timeout: 10_000 });
    await page.getByRole("button", { name: "Run again" }).click();
    await expect(page).toHaveURL(/\/try\/?\?type=9&seed=1083814273$/); // live serves /try/
    await expect(page.getByText(/Futures from seed 1083814273/)).toBeVisible();
    const verdict = await page.locator(".verdict").textContent();
    const table = await page.locator("table td").allTextContents();
    await page.reload();
    await expect(page.locator(".verdict")).toHaveText(verdict ?? "");
    expect(await page.locator("table td").allTextContents()).toEqual(table);
  });

  test("below the fold, the wave waits until the chart is scrolled into view", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 560 });
    await page.goto("/try?type=9&seed=42");
    const canvas = page.locator("canvas.fan");
    await expect(canvas).toBeAttached();
    await page.waitForTimeout(1500);
    expect(await canvas.getAttribute("data-done")).toBe("false");
    await canvas.scrollIntoViewIfNeeded();
    await expect(canvas).toHaveAttribute("data-done", "true", { timeout: 10_000 });
  });

  test("reduced motion: the end state at once", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/try?type=9&seed=42");
    await expect(page.locator("canvas.fan")).toBeVisible();
    expect(await page.locator("canvas.fan").getAttribute("data-done")).toBe("true");
    expect(await drawn(page)).toBeGreaterThan(1000);
  });
});

test.describe("?bench", () => {
  test("chapter 5 times 10 reseeds and shows the median (M4 done-when 5)", async ({ page }) => {
    await page.goto("/try?type=9&bench");
    const status = page.locator(".bench");
    await expect(status).toHaveText(/^Reseed of 200 futures: median \d+ ms over 10 runs, after 2 warm-ups\.$/, { timeout: 30_000 });
    const ms = Number((await status.textContent())?.match(/median (\d+) ms/)?.[1]);
    console.info(`?bench reseed median ${ms} ms (headless Chromium)`);
    expect(ms).toBeLessThanOrEqual(300);
  });

  test("no timing line without ?bench", async ({ page }) => {
    await page.goto("/try?type=9");
    await expect(page.locator("canvas.fan")).toBeVisible();
    await expect(page.locator(".bench")).toHaveCount(0);
  });
});

test.describe("M5b: the offer builder, whom to contact, the calls and the refusals", () => {
  test("chapter 5: a switch changes ?offer= and the next-chapter link keeps it; whom to contact lists ten types", async ({ page }) => {
    await page.goto("/try?type=9&seed=42");
    await expect(page.locator("canvas.fan")).toBeVisible();
    await page.getByText("Bank jargon").first().click();
    await expect(page).toHaveURL(/offer=after-jargon-3-2/);
    await expect(page.locator(".decisions li")).toHaveCount(10);
    await expect(page.locator(".contact .honest")).toContainText("did not hold");
  });

  test("chapter 3: the call switch shows another call's words; chapter 4 shows why the type refuses", async ({ page }) => {
    await page.goto("/persona?type=9");
    await page.getByText("At 3% a year").click();
    await expect(page).toHaveURL(/call=3-percent/);
    await expect(page.locator(".call blockquote")).toContainText("it earns 3% a year");
    await page.goto("/why?type=9");
    await expect(page.locator(".refusals .themes li")).toHaveCount(3);
  });
});

test.describe("chapter 6", () => {
  test("the 2010 rules, the charts, the AI section; only evidence.json loads", async ({ page }) => {
    const data: string[] = [];
    page.on("request", (request) => {
      if (request.url().includes("/data/v1/")) data.push(new URL(request.url()).pathname);
    });
    await page.goto("/trust");
    await expect(page.locator(".rules").first().locator(".rbadge")).toHaveText(["Pass", "Miss", "Miss", "Result"]);
    await expect(page.locator(".chart.level .row")).toHaveCount(3);
    await expect(page.locator(".chart.pertype .row")).toHaveCount(8);
    await expect(page.locator(".examples li")).toHaveCount(6);
    await expect(page.locator(".honest")).toContainText("disagreed with the algorithm where it was right");
    await expect(page.getByText("Loading the chapter…")).toHaveCount(0);
    await expect(page.locator(".chart.pertype .name").first()).not.toHaveText(/^Type /);
    // M7 A2: the type chart names the types, so chapter 6 also fetches types.json (69 KB, shared with chapters 2 to 5)
    expect([...new Set(data)].sort()).toEqual(["/data/v1/evidence.json", "/data/v1/types.json"]);
  });
});

test.describe("chapter 7", () => {
  test("the model card: three layers, every number with its source, the link to chapter 6", async ({ page }) => {
    await page.goto("/built");
    await expect(page.locator(".layers > li")).toHaveCount(3);
    await expect(page.getByRole("table", { name: "Every number on this page, with its source file" }).locator("tbody tr")).toHaveCount(22);
    await page.getByRole("main").getByRole("link", { name: "Chapter 6: Did the algorithm hold up a year later?" }).click();
    await expect(page).toHaveURL(/\/trust$/);
  });
});

test.describe("chapter 7 layout", () => {
  for (const [width, rows] of [[1440, 1], [768, 1], [375, 3]] as const) {
    test(`at ${width} px the three layer cards sit in ${rows} row${rows > 1 ? "s" : ""}`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/built");
      await expect(page.locator(".layers > li")).toHaveCount(3);
      const tops = await page.locator(".layers > li").evaluateAll((items) => items.map((li) => Math.round(li.getBoundingClientRect().top)));
      expect(new Set(tops).size).toBe(rows);
    });
  }
});

test.describe("M6b: layout floors", () => {
  test("/try: the 200-futures chart starts above the fold on a laptop", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.goto("/try");
    await page.waitForLoadState("networkidle");
    const top = await page.locator("canvas.fan").evaluate((el) => el.getBoundingClientRect().top + window.scrollY);
    expect(top).toBeLessThan(720);
  });

  test("/try: chapter 5's verdict is a sentence, not a badge", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto("/try?type=9&seed=42");
    await page.waitForLoadState("networkidle");
    const style = await page.locator("p.verdict").evaluate((el) => {
      const s = getComputedStyle(el);
      return { transform: s.textTransform, size: parseFloat(s.fontSize), display: s.display };
    });
    expect(style).toEqual({ transform: "none", size: expect.any(Number), display: "block" });
    expect(style.size).toBeGreaterThanOrEqual(14);
  });

  for (const path of ["/", "/types", "/persona", "/why", "/try", "/trust", "/built"]) {
    test(`${path}: no visible text under 11 px at 375 px, chart labels and aria-hidden text included`, async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 812 });
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      expect(await smallText(page)).toEqual([]);
    });
  }
});

test.describe("the text floor itself (process fix, 2026-12-15)", () => {
  // The floor once skipped aria-hidden text, so chapter 2's 10 px numerals (hidden from screen readers, read by sight)
  // passed it; the interaction sweep caught them (F9). These plant small text and check what the floor reports.
  const plant = (markup: string) => document.body.insertAdjacentHTML("beforeend", markup);
  test("the text floor reports small text that is hidden from screen readers but visible", async ({ page }) => {
    await page.goto("/");
    await page.waitForLoadState("networkidle");
    await page.evaluate(plant, '<p style="font-size:10px">planted-plain</p><span aria-hidden="true" style="font-size:10px">planted-hidden-from-readers</span><div aria-hidden="true"><b style="font-size:9px">planted-inside</b></div>');
    const small = (await smallText(page)).join("\n");
    expect(small).toContain("10.0 px: planted-plain");
    expect(small).toContain("10.0 px: planted-hidden-from-readers");
    expect(small).toContain("9.0 px: planted-inside");
  });

  test("the text floor skips small text nobody can see", async ({ page }) => {
    await page.goto("/");
    await page.waitForLoadState("networkidle");
    await page.evaluate(plant, '<div style="opacity:0"><span style="font-size:10px">planted-transparent</span></div><span style="font-size:10px;visibility:hidden">planted-invisible</span><span style="font-size:10px;display:none">planted-not-shown</span><p style="font-size:11px">planted-at-the-floor</p>');
    const small = (await smallText(page)).join("\n");
    expect(small).not.toContain("planted");
  });
});

test.describe("M6c: chapter 5's table", () => {
  test("rows say the exact count, and opening the table adds no sideways scroll at 375 px", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto("/try?type=5");
    await page.waitForLoadState("networkidle");
    await page.getByText("Show as a table").click();
    await expect(page.locator(".astable tbody td:nth-child(4)").first()).toHaveText(/^\d+ of 200$/);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  });
});

test.describe("M6d: chapters 3-5 don't jump while their data loads", () => {
  for (const path of ["/persona?type=9", "/why?type=9", "/try?type=9&seed=42"]) {
    for (const [width, height] of [[1350, 940], [412, 823]] as const) {
      test(`${path} at ${width} px: layout shift under 0.02 on five slowed loads`, async ({ browser }) => {
        for (let run = 0; run < 5; run++) {
          const page = await browser.newPage({ viewport: { width, height } });
          await page.addInitScript(() => {
            (window as unknown as { shift: number }).shift = 0;
            new PerformanceObserver((list) => {
              for (const e of list.getEntries() as unknown as { value: number; hadRecentInput: boolean }[]) {
                if (!e.hadRecentInput) (window as unknown as { shift: number }).shift += e.value;
              }
            }).observe({ type: "layout-shift", buffered: true });
          });
          await page.route("**/data/v1/types.json", async (r) => { await new Promise((ok) => setTimeout(ok, 300 + run * 150)); await r.continue(); });
          await page.route("**/data/v1/engine.json", async (r) => { await new Promise((ok) => setTimeout(ok, 600 + run * 200)); await r.continue(); });
          await page.goto(path);
          await page.waitForLoadState("networkidle");
          await page.waitForTimeout(1500);
          expect(await page.evaluate(() => (window as unknown as { shift: number }).shift)).toBeLessThan(0.02);
          await page.close();
        }
      });
    }
  }
});

test.describe("M7 A1: the chapter bar, the slider, the galaxy labels", () => {
  test("chapter 2's type numerals are at least 11 px, like all visible text (F9)", async ({ page }) => {
    // The 375 px text floor skipped aria-hidden text until 2026-12-15; these numerals are hidden from screen readers but read by sight.
    for (const width of [375, 1280]) {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/types");
      await expect(page.locator(".tcard .num").first()).toBeVisible();
      const sizes = await page.locator(".tcard .num").evaluateAll((els) => els.map((el) => parseFloat(getComputedStyle(el).fontSize)));
      expect(sizes.length).toBe(10);
      for (const px of sizes) expect(px).toBeGreaterThanOrEqual(11);
    }
  });

  for (const [path] of CHAPTERS) {
    for (const width of [375, 768, 1280, 1440]) {
      test(`${path} at ${width} px: the current chapter is fully visible in the bar (F1)`, async ({ page }) => {
        await page.setViewportSize({ width, height: 800 });
        await page.goto(path);
        await page.waitForLoadState("networkidle");
        const shown = await page.evaluate(() => {
          const link = document.querySelector("nav.chapters a[aria-current='page']");
          const bar = document.querySelector("nav.chapters .wrap");
          if (!link || !bar) return -1;
          const l = link.getBoundingClientRect();
          const b = bar.getBoundingClientRect();
          const w = Math.max(0, Math.min(l.right, b.right) - Math.max(l.left, b.left));
          return w / l.width;
        });
        expect(shown).toBeGreaterThanOrEqual(0.999);
      });
    }
  }

  for (const [path, title] of CHAPTERS) {
    for (const asked of path === "/" ? [path] : [path, `${path}/`]) {
      test(`${asked}: the bar marks this chapter as the current one (live redirects /x to /x/)`, async ({ page }) => {
        await page.goto(asked);
        const current = page.getByRole("navigation", { name: "Chapters" }).locator("a[aria-current='page']");
        await expect(current).toHaveCount(1);
        await expect(current).toContainText(title);
      });
    }
  }

  test("the test server redirects a chapter path to its folder, like Pages, keeping the query", async ({ request }) => {
    const res = await request.get("/try?type=3", { maxRedirects: 0 });
    expect(res.status()).toBe(308);
    expect(res.headers()["location"]).toBe("/try/?type=3");
  });

  test("following a chapter link brings the new current chapter into view (F1)", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 800 });
    await page.goto("/");
    await page.waitForLoadState("networkidle");
    await page.getByRole("navigation", { name: "Chapters" }).getByRole("link", { name: /What's real, what's synthetic\?/ }).click();
    await expect(page).toHaveURL(/\/built/);
    await expect.poll(() => page.evaluate(() => {
      const link = document.querySelector("nav.chapters a[aria-current='page']");
      const bar = document.querySelector("nav.chapters .wrap");
      if (!link || !bar) return false;
      const l = link.getBoundingClientRect();
      const b = bar.getBoundingClientRect();
      return l.left >= b.left - 0.5 && l.right <= b.right + 0.5;
    })).toBe(true);
  });

  test("the slider is drawn from tokens, not the browser's default grey (F5)", async ({ page }) => {
    await page.goto("/try?type=9&seed=42");
    await page.waitForLoadState("networkidle");
    const style = await page.locator(".ratio input[type=range]").evaluate((el) => {
      const s = getComputedStyle(el);
      return { background: s.backgroundColor, accent: s.accentColor };
    });
    expect(style.background).toBe("rgba(0, 0, 0, 0)");
    expect(style.accent).toBe("rgb(234, 239, 245)"); // star: F3 (M7 A2) keeps the accent for chapter 5's decision only
  });

  test("galaxy labels wait for their clusters: hidden on the first frames, shown once gathered (F6)", async ({ page }) => {
    await page.addInitScript(() => {
      const w = window as unknown as { firstLabelOpacity?: string };
      new MutationObserver(() => {
        const el = document.querySelector<HTMLElement>(".sky .labels");
        if (el && el.style.opacity !== "" && w.firstLabelOpacity === undefined) w.firstLabelOpacity = el.style.opacity;
      }).observe(document, { subtree: true, attributes: true, attributeFilter: ["style"] });
    });
    await page.goto("/");
    await expect.poll(() => page.evaluate(() => (window as unknown as { firstLabelOpacity?: string }).firstLabelOpacity), { timeout: 10_000 }).toBe("0");
    await expect.poll(() => page.locator(".sky .labels").evaluate((el) => (el as HTMLElement).style.opacity), { timeout: 10_000 }).toBe("1");
  });

  test("with reduced motion the galaxy labels show at once (F6)", async ({ browser }) => {
    const context = await browser.newContext({ reducedMotion: "reduce" });
    const page = await context.newPage();
    await page.goto("/");
    await expect.poll(() => page.locator(".sky .labels").evaluate((el) => (el as HTMLElement).style.opacity), { timeout: 10_000 }).toBe("1");
    await context.close();
  });
});

test.describe("phones", () => {
  for (const path of ["/persona?type=9", "/why?type=9", "/try?type=9&seed=42", "/trust", "/built"]) {
    test(`${path} fits a 375 px screen without sideways scrolling`, async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 812 });
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    });
  }
});

test.describe("M7 B: E6 on chapter 7", () => {
  test("the section loads from evidence.json: chart, table, four lines, two pairs; nothing else is fetched", async ({ page }) => {
    const data: string[] = [];
    page.on("request", (request) => {
      if (request.url().includes("/data/v1/")) data.push(new URL(request.url()).pathname);
    });
    await page.goto("/built");
    const section = page.locator("section.e6");
    await expect(section.locator(".chart.e6 .row")).toHaveCount(9);
    await expect(section.locator(".chart.e6 .row.shift .verdict")).toHaveText("shift");
    await expect(section.locator(".e6shows > li")).toHaveCount(4);
    await expect(section.locator(".e6pairs > li")).toHaveCount(2);
    await expect(section.getByText("Loading the fairness test…")).toHaveCount(0);
    await section.getByText("Show the numbers").click();
    await expect(section.getByRole("table", { name: "Each comparison, from reports/e6/result.json" }).locator("tbody tr")).toHaveCount(9);
    expect([...new Set(data)]).toEqual(["/data/v1/evidence.json"]);
  });

  for (const [width, height] of [[1440, 900], [375, 812]] as const) {
    test(`at ${width} px the chart is readable and the section doesn't move the page while it loads`, async ({ browser }) => {
      const page = await browser.newPage({ viewport: { width, height } });
      await page.addInitScript(() => {
        (window as unknown as { shift: number }).shift = 0;
        new PerformanceObserver((list) => {
          for (const e of list.getEntries() as unknown as { value: number; hadRecentInput: boolean }[]) {
            if (!e.hadRecentInput) (window as unknown as { shift: number }).shift += e.value;
          }
        }).observe({ type: "layout-shift", buffered: true });
      });
      await page.route("**/data/v1/evidence.json", async (r) => { await new Promise((ok) => setTimeout(ok, 800)); await r.continue(); });
      await page.goto("/built");
      await expect(page.locator(".chart.e6 .row")).toHaveCount(9);
      await page.waitForTimeout(500);
      expect(await page.evaluate(() => (window as unknown as { shift: number }).shift)).toBeLessThan(0.02);
      const sizes = await page.locator(".chart.e6 text").evaluateAll((els) => els.map((el) => el.getBoundingClientRect().height));
      expect(Math.min(...sizes)).toBeGreaterThanOrEqual(11);
      await page.close();
    });
  }
});

test.describe("M7 B: every show-more toggle meets the 24 px tap minimum (WCAG 2.5.8)", () => {
  for (const path of ["/types", "/persona?type=9", "/why?type=9", "/try?type=9&seed=42", "/built"]) {
    test(`${path}: each details summary is at least 24 px tall and wide at 375 px`, async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 812 });
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      const boxes = await page.locator("details > summary").evaluateAll((els) =>
        els.map((e) => { const r = e.getBoundingClientRect(); return [e.textContent?.trim() ?? "", r.width, r.height] as const; }));
      expect(boxes.length).toBeGreaterThan(0);
      expect(boxes.filter(([, w, h]) => w < 24 || h < 24)).toEqual([]);
    });
  }
});
