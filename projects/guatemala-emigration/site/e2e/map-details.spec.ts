import { readFileSync } from "node:fs";
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

// Map steps 3 and 4 and the department callout in the built site (M9), against the published data files.
const read = (f: string): unknown => JSON.parse(readFileSync(new URL(`../public/data/${f}`, import.meta.url), "utf8"));
type Row = { id: number; nombre: string; porcentaje: number };
const board = read("tablero.json") as { departamentos: Row[] };
const years = read("anios.json") as { anios: string[]; nacional: number[] };
const ranked = [...board.departamentos].sort((a, b) => b.porcentaje - a.porcentaje);
// Guatemala is also the country, so its own share says that it is the department.
const words = (d: Row) => {
  const left = `${d.porcentaje.toFixed(2)}% of households had someone who left`;
  return d.nombre === "Guatemala" ? `Guatemala department: ${left}` : `${d.nombre}, ${left}, 2008–2018`;
};
const peten = ranked.find((d) => d.id === 17) as Row;

async function open(page: Page, width: number, height: number): Promise<void> {
  await page.setViewportSize({ width, height });
  await page.goto("/");
  await expect(page.locator("svg.map-stage")).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
}

async function toStep(page: Page, step: number): Promise<void> {
  await page.locator(`.map-steps > li[data-step="${step}"]`).evaluate((li) => li.scrollIntoView({ block: "center" }));
  await expect(page.locator('.map-steps > li[aria-current="step"]')).toHaveAttribute("data-step", String(step));
}

/** A point well inside Petén, the largest department, and one over the sea beside it. */
async function points(page: Page): Promise<{ land: [number, number]; sea: [number, number] }> {
  const at = await page.locator('.map-department[data-dept="17"]').boundingBox();
  if (at === null) throw new Error("no Petén");
  return { land: [at.x + at.width * 0.75, at.y + at.height * 0.6], sea: [at.x + at.width + 30, at.y + at.height * 0.3] };
}

for (const [w, h] of [
  [360, 740],
  [390, 844],
  [768, 1024],
  [860, 900],
  [1280, 800],
] as const) {
  // The tall tablet has room for the names and counts; phones do not.
  const phone = w <= 700;

  test(`at ${w} px each step shows its own marks, scrolling down and back up`, async ({ page }) => {
    await open(page, w, h);
    const longest = Math.max(...years.nacional);
    for (const step of [1, 2, 3, 4, 5, 4, 3, 2, 1]) {
      await toStep(page, step);
      await expect(page.locator(".map-named path")).toHaveCount(step === 3 ? 3 : 0);
      await expect(page.locator(".map-name")).toHaveCount(step === 3 ? 3 : 0);
      await expect(page.locator(".map-bar")).toHaveCount(step === 4 ? 12 : 0);
      if (step === 3) {
        for (const d of ranked.slice(0, 3)) {
          const share = `${d.porcentaje.toFixed(2)}%`;
          const plate = page.locator(`.map-name[data-name="${d.id}"]`);
          await expect(plate).toHaveText(`${d.nombre}${share}`);
          // On phones the step's text carries the names (docs/ui-plan.md).
          await expect(plate).toBeVisible({ visible: !phone });
          await expect(page.locator('.map-steps > li[data-step="3"] p')).toContainText(`${d.nombre} ${share}`);
        }
      }
      if (step === 4) {
        await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
        const widths = await page.locator(".map-bar").evaluateAll((all) => all.map((b) => (b as SVGRectElement).getBBox().width));
        const top = Math.max(...widths);
        widths.forEach((v, i) => expect(v / top, years.anios[i]).toBeCloseTo((years.nacional[i] ?? 0) / longest, 3));
        // Counts only where they have room; the figures table has them at every width.
        await expect(page.locator(".map-bar-count").first()).toBeVisible({ visible: w > 920 || w === 768 });
      }
    }
  });

  test(`at ${w} px the map's own text is at least 11 px, inside the map and never overlapping`, async ({ page }) => {
    await open(page, w, h);
    for (const step of [2, 3, 4]) {
      await toStep(page, step);
      const seen = await page.evaluate(() => {
        const svg = document.querySelector("svg.map-stage") as SVGSVGElement;
        const box = svg.getBoundingClientRect();
        const scale = svg.getScreenCTM()?.a ?? 0;
        const texts = [...svg.querySelectorAll<SVGTextElement>("text")].filter((t) => t.getClientRects().length > 0);
        const rects = texts.map((t) => t.getBoundingClientRect());
        const hits = rects.flatMap((a, i) =>
          rects.slice(i + 1).flatMap((b, j) => {
            // Line boxes are taller than their letters: 4 px of them may meet.
            const over = a.left < b.right && b.left < a.right && a.top + 4 < b.bottom && b.top + 4 < a.bottom;
            return over ? [`${texts[i]?.textContent ?? ""} / ${texts[i + 1 + j]?.textContent ?? ""}`] : [];
          }),
        );
        return {
          size: Math.min(...texts.map((t) => parseFloat(getComputedStyle(t).fontSize) * scale)),
          right: Math.max(...rects.map((r) => r.right)) - box.right,
          hits,
        };
      });
      expect(seen.size, `step ${step}`).toBeGreaterThanOrEqual(11);
      expect(seen.right, `step ${step}`).toBeLessThanOrEqual(0.5);
      expect(seen.hits, `step ${step}`).toEqual([]);
    }
  });

  test(`at ${w} px the keyboard reads all 22 departments, nothing moves or is covered, and axe passes`, async ({ page }) => {
    await open(page, w, h);
    await toStep(page, 1);
    const map = page.getByRole("slider", { name: "Departments, highest share first" });
    const callout = page.locator(".map-callout");
    const legend = () =>
      page.evaluate(() => {
        const at = (s: string) => (document.querySelector(s) as HTMLElement).getBoundingClientRect().top;
        return at(".map-legend") - at(".map-pin");
      });
    const before = await legend();
    await map.focus();
    for (const d of ranked) {
      await expect(callout).toHaveText(words(d));
      await expect(map).toHaveAttribute("aria-valuetext", words(d));
      await page.keyboard.press("ArrowRight");
    }
    await page.keyboard.press("Home");
    const box = await callout.evaluate((el) => ({
      height: el.getBoundingClientRect().height,
      right: el.getBoundingClientRect().right,
    }));
    expect(box.height).toBeLessThanOrEqual(56);
    // Under the map, over the key's title, whose words it repeats: no department and no swatch is hidden.
    const clear = await page.evaluate(() => {
      const at = (s: string) => (document.querySelector(s) as HTMLElement).getBoundingClientRect();
      const lowest = Math.max(...[...document.querySelectorAll(".map-department")].map((d) => d.getBoundingClientRect().bottom));
      return { map: at(".map-callout").top - lowest, key: at(".map-legend-bands").top - at(".map-callout").bottom };
    });
    expect(clear.map).toBeGreaterThanOrEqual(0);
    expect(clear.key).toBeGreaterThanOrEqual(0);
    expect(box.right).toBeLessThanOrEqual(w);
    expect(await legend()).toBe(before);
    await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    await page.keyboard.press("Tab");
    await expect(callout).toHaveCount(0);
  });
}

for (const [w, h] of [
  [768, 1024],
  [821, 900],
  [900, 700],
  [1000, 800],
  [1280, 800],
  [1920, 1080],
] as const) {
  test(`at ${w}x${h} no name at step 3 covers another department's centre, and Sololá's stands off the map`, async ({ page }) => {
    await open(page, w, h);
    await toStep(page, 3);
    const covered = await page.evaluate(() => {
      const svg = document.querySelector("svg.map-stage") as SVGSVGElement;
      const names = [...svg.querySelectorAll<SVGTextElement>(".map-name")];
      const shapes = [...svg.querySelectorAll<SVGPathElement>(".map-department")];
      const m = svg.getScreenCTM() as DOMMatrix;
      // A line leaves each department from its centre: the start of any flight path.
      const centre = (id: string) => {
        const d = svg.querySelector(`.map-flight[data-dept="${id}"]`)?.getAttribute("d") ?? "";
        const [x, y] = (/^M([\d.]+),([\d.]+)/.exec(d) ?? []).slice(1).map(Number);
        return new DOMPoint(x, y).matrixTransform(m);
      };
      return names.flatMap((t) => {
        const r = t.getBoundingClientRect();
        return shapes
          .map((s) => s.dataset.dept ?? "")
          .filter((id) => id !== t.dataset.name)
          .filter((id) => {
            const c = centre(id);
            return c.x > r.left && c.x < r.right && c.y > r.top && c.y < r.bottom;
          })
          .map((id) => `${t.textContent ?? ""} over ${id}`);
      });
    });
    expect(covered).toEqual([]);
    // Sololá is smaller than its name: the name is in the sea, tied to it by a line.
    const onLand = await page.evaluate(() => {
      const svg = document.querySelector("svg.map-stage") as SVGSVGElement;
      const box = (svg.querySelector('.map-name[data-name="7"]') as SVGTextElement).getBBox();
      return [...svg.querySelectorAll<SVGPathElement>(".map-department")].some((s) =>
        [box.x, box.x + box.width / 2, box.x + box.width].some((x) =>
          [box.y + 3, box.y + box.height / 2, box.y + box.height].some((y) => s.isPointInFill(new DOMPoint(x, y))),
        ),
      );
    });
    expect(onLand).toBe(false);
    await expect(page.locator(".map-leader")).toHaveCount(1);
    await expect(page.locator(".map-leader")).toBeVisible();
  });
}

for (const [w, h] of [
  [844, 390],
  [932, 430],
  [1280, 500],
  [1280, 560],
] as const) {
  test(`at ${w}x${h}, a short wide screen, the map's text is at least 11 px and stays clear`, async ({ page }) => {
    await open(page, w, h);
    for (const step of [2, 3, 4]) {
      await toStep(page, step);
      const size = await page.evaluate(() => {
        const svg = document.querySelector("svg.map-stage") as SVGSVGElement;
        const scale = svg.getScreenCTM()?.a ?? 0;
        const seen = [...svg.querySelectorAll("text")].filter((t) => t.getClientRects().length > 0);
        return {
          size: Math.min(...seen.map((t) => parseFloat(getComputedStyle(t).fontSize) * scale)),
          top: Math.min(...seen.map((t) => t.getBoundingClientRect().top)),
        };
      });
      expect(size.size, `step ${step}`).toBeGreaterThanOrEqual(11);
      expect(size.top, `step ${step}`).toBeGreaterThanOrEqual(0);
    }
  });
}

for (const w of [320, 360, 390]) test(`at ${w} px no department's words hide a colour of the key`, async ({ page }) => {
  await open(page, w, 780);
  await toStep(page, 1);
  await page.getByRole("slider", { name: "Departments, highest share first" }).focus();
  for (const d of ranked) {
    await expect(page.locator(".map-callout")).toHaveText(words(d));
    const clear = await page.evaluate(() => {
      const at = (s: string) => (document.querySelector(s) as HTMLElement).getBoundingClientRect();
      return at(".map-legend-bands").top - at(".map-callout").bottom;
    });
    expect(clear, d.nombre).toBeGreaterThanOrEqual(0);
    await page.keyboard.press("ArrowRight");
  }
});

test("a passing mouse leaves the keyboard's department alone", async ({ page }) => {
  await open(page, 1280, 800);
  await toStep(page, 1);
  await page.getByRole("slider").focus();
  await page.keyboard.press("ArrowRight");
  const { land, sea } = await points(page);
  await page.mouse.move(...land);
  await page.mouse.move(...sea);
  await page.mouse.move(1270, 790);
  await expect(page.locator(".map-callout")).toHaveText(/^Quiché/);
});

test("at step 5 more and less differ in greyscale by texture, on the map and in the key", async ({ page }) => {
  await open(page, 1280, 800);
  await toStep(page, 5);
  const fills = (s: string) => page.locator(s).evaluateAll((all) => [...new Set(all.map((e) => e.getAttribute("fill")))]);
  expect(await fills('.map-municipality[data-clase="less"]')).toEqual(["url(#map-dots)"]);
  expect(await fills('.map-municipality[data-clase="more"]')).toEqual(["var(--data-div-3)"]);
  expect(await page.locator(".map-legend-gap rect").nth(1).getAttribute("fill")).toBe("url(#map-dots)");
});

test("the mouse reads a department at every step, and the callout goes when it leaves", async ({ page }) => {
  await open(page, 1280, 800);
  for (const step of [1, 2, 3, 4, 5]) {
    await toStep(page, step);
    const { land, sea } = await points(page);
    await page.mouse.move(...land);
    await expect(page.locator(".map-callout")).toHaveText(step === 5 ? `Petén department: ${peten.porcentaje.toFixed(2)}% of households had someone who left` : words(peten));
    await page.mouse.move(...sea);
    await expect(page.locator(".map-callout")).toHaveCount(0);
  }
});

test.describe("on a touch screen", () => {
  test.use({ hasTouch: true });

  test("a tap shows that department, and a tap on the sea clears it", async ({ page }) => {
    await open(page, 390, 844);
    await toStep(page, 1);
    const { land, sea } = await points(page);
    await page.touchscreen.tap(...land);
    await expect(page.locator(".map-callout")).toHaveText(words(peten));
    await page.touchscreen.tap(...sea);
    await expect(page.locator(".map-callout")).toHaveCount(0);
  });
});

test("the bars grow once, and with reduced motion they are at full length at once", async ({ page }) => {
  const style = () =>
    page
      .locator(".map-bar")
      .first()
      .evaluate((el) => [getComputedStyle(el).animationName, getComputedStyle(el).animationIterationCount]);
  await open(page, 1280, 800);
  await toStep(page, 4);
  expect(await style()).toEqual(["map-bar-grow", "1"]);
  await page.emulateMedia({ reducedMotion: "reduce" });
  expect((await style())[0]).toBe("none");
});

test("in forced colours the bars, their counts and the chosen outline show", async ({ page }) => {
  await page.emulateMedia({ forcedColors: "active", colorScheme: "dark" });
  await open(page, 1280, 800);
  await toStep(page, 4);
  await page.getByRole("slider").focus();
  const c = await page.evaluate(() => {
    const of = (s: string, k: "fill" | "stroke") => getComputedStyle(document.querySelector(s) as Element)[k];
    const probe = document.body.appendChild(document.createElement("span"));
    probe.style.color = "Canvas";
    const canvas = getComputedStyle(probe).color;
    probe.remove();
    return { canvas, seen: [of(".map-bar", "fill"), of(".map-bar-count", "fill"), of(".map-picked", "stroke")] };
  });
  expect(c.seen).not.toContain(c.canvas);
});

test("without WebGL the map, its bars and its callout still show", async ({ playwright, baseURL }) => {
  const browser = await playwright.chromium.launch({
    executablePath: process.env.PW_CHROMIUM || undefined,
    args: ["--disable-gpu", "--disable-3d-apis"],
  });
  try {
    const page = await browser.newPage({ baseURL });
    await open(page, 1280, 800);
    expect(await page.evaluate(() => document.createElement("canvas").getContext("webgl"))).toBeNull();
    await toStep(page, 4);
    await expect(page.locator(".map-bar")).toHaveCount(12);
    await page.getByRole("slider").focus();
    await expect(page.locator(".map-callout")).toHaveText(/^Huehuetenango/);
  } finally {
    await browser.close();
  }
});

// Seen on a black high-contrast theme (2027-01-01): Sololá's name, which stands in the sea, was dark on black, the darkest
// colours of the key melted into the page, and nothing marked the step whose map is shown.
for (const colorScheme of ["dark", "light"] as const) {
  test(`in forced colours (${colorScheme}) the name in the sea, the key's edges and the current step show`, async ({ page }) => {
    await page.emulateMedia({ forcedColors: "active", colorScheme });
    await open(page, 1280, 900);
    await toStep(page, 3);
    const seen = await page.evaluate(() => {
      const probe = document.createElement("i");
      document.body.append(probe);
      const system = (name: string) => {
        probe.style.cssText = `color: ${name}; forced-color-adjust: none`;
        return getComputedStyle(probe).color;
      };
      const style = (s: string) => getComputedStyle(document.querySelector(s) as Element);
      const [text, page_, mark] = ["CanvasText", "Canvas", "Highlight"].map(system);
      return {
        name: [style(".map-name-sea").fill === text, style(".map-name-sea").stroke === page_],
        line: [style(".map-leader").stroke === text, style(".map-leader-edge").stroke === page_],
        key: [style(".map-legend-swatch").outlineStyle, style(".map-legend-swatch").outlineColor === text],
        step: style('.map-steps > li[aria-current="step"]').borderInlineStartColor === mark,
      };
    });
    expect(seen).toEqual({ name: [true, true], line: [true, true], key: ["solid", true], step: true });
  });
}
