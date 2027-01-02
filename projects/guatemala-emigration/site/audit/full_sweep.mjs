// Every state of the built site at 4 widths, in light and dark, against audit/truth.py: numbers recomputed from the
// report files, never from the site's code or its data files. Run from site/, with the built site served:
//   node audit/full_sweep.mjs <base-url> <truth.json> <out-folder>
// It writes text.json (the words of every section, everything open) and one picture of each section per width.
// Exit 1 on any problem. --plant <n> breaks the page on purpose (1 to 5) and must end in problems.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";

const require = createRequire(process.cwd() + "/");
const { chromium } = require("@playwright/test");
const [base, truthFile, out] = process.argv.slice(2);
const plant = process.argv.includes("--plant") ? Number(process.argv[process.argv.indexOf("--plant") + 1]) : 0;
const T = JSON.parse(readFileSync(truthFile, "utf8"));
const WIDTHS = plant ? [[1280, 800]] : [[375, 812], [768, 1024], [1280, 800], [1440, 900]];
const SCHEMES = plant ? ["light"] : ["light", "dark"];
const N = (n) => n.toLocaleString("en-US");
// The department called like the country says that it is the department.
const alone = (name) => (name === "Guatemala" ? "Guatemala (department)" : name);
const YEARS = [...Object.keys(T.years.total).filter((y) => y !== "no_declarado").sort(), "no_declarado"];
const DEPARTMENTS = new Map(T.board.rows.map((d) => [d.id, d]));
const hiddenOr = (n) => (n === null ? "Hidden" : N(n));
const kinds = (k) => Object.values(T.gaps).filter((g) => g.class === k);
mkdirSync(out, { recursive: true });

let problems = 0;
let states = 0;
const browser = await chromium.launch();
const text = (e) => e.evaluateAll((all) => all.map((x) => x.textContent.replace(/\s+/g, " ").trim()));
const table = (t) => t.locator("tbody tr").evaluateAll((all) => all.map((r) => [...r.children].map((c) => c.textContent.replace(/\s+/g, " ").trim())));

const PLANTS = {
  1: () => (document.querySelector("table.board tbody td").textContent = "11.29%"),
  2: () => new MutationObserver(() => { const c = document.querySelector(".map-callout"); if (c && c.textContent.includes("Petén") && !c.dataset.p) { c.dataset.p = 1; c.append("9"); } }).observe(document.body, { childList: true, subtree: true, characterData: true }),
  3: () => new MutationObserver(() => { for (const p of document.querySelectorAll('[data-muni="101"]')) p.dataset.clase = "more"; }).observe(document.body, { childList: true, subtree: true }),
  4: () => (document.querySelector(".findings-table tbody tr td").textContent = "0.756 (0.649 to 0.858)"),
  5: () => (document.querySelector(".manifest tbody td").textContent = "892"),
};

for (const [width, height] of WIDTHS) for (const colorScheme of SCHEMES) {
  const at = `${width} ${colorScheme}`;
  const page = await browser.newPage({ viewport: { width, height }, colorScheme, reducedMotion: "reduce" });
  const same = (what, got, want) => {
    states += 1;
    const [g, w] = [JSON.stringify(got), JSON.stringify(want)];
    if (g !== w) { problems += 1; console.log(`FAIL ${at} ${what}\n  shown ${g?.slice(0, 300)}\n  truth ${w?.slice(0, 300)}`); }
  };
  page.on("pageerror", (e) => { problems += 1; console.log(`FAIL ${at} page error ${e.message}`); });
  page.on("console", (m) => { if (m.type() === "error") { problems += 1; console.log(`FAIL ${at} console ${m.text()}`); } });
  await page.goto(base);
  await page.locator("table.board tbody tr").nth(21).waitFor();
  await page.locator(".map-steps li").nth(4).waitFor();
  await page.locator("article.finding").nth(5).waitFor();
  await page.locator(".desk-ticket").nth(11).waitFor();
  await page.locator(".manifest tbody tr").nth(9).waitFor();
  if (plant) await page.evaluate(PLANTS[plant]);
  const wide = async (what) => same(`${what}: sideways scroll`, await page.evaluate(() => Math.max(0, document.documentElement.scrollWidth - innerWidth)), 0);

  // The board.
  same("board", await table(page.locator("table.board")), T.board.rows.map((d) => [alone(d.name), `${d.share}%`, `${N(d.y)} households`, d.state]));
  same("national rate", (await page.locator("#board").textContent()).includes(`All published municipalities: ${T.board.national}% of households`), true);

  // The map: every step, and at every step every department by keyboard.
  const slider = page.locator('.map-picker[role="slider"]');
  for (let n = 1; n <= 5; n += 1) {
    await page.locator(`.map-steps li[data-step="${n}"]`).evaluate((e) => e.scrollIntoView({ block: "center", behavior: "instant" }));
    await page.locator(`.map-steps li[data-step="${n}"][aria-current="step"]`).waitFor({ timeout: 5000 });
    const seen = await page.evaluate(() => {
      const all = (s, f) => [...document.querySelectorAll(s)].map(f);
      return {
        fills: Object.fromEntries(all(".map-department", (p) => [p.dataset.dept, p.getAttribute("fill")])),
        lines: all(".map-flight", (p) => [p.dataset.dept, p.dataset.anio, Number(p.getAttribute("stroke-width"))]),
        counts: all(".map-bar-count", (p) => p.textContent),
        bars: all(".map-bar", (p) => [p.dataset.anio, Number(p.getAttribute("width"))]),
        names: all(".map-name", (p) => [...p.children].map((c) => c.textContent)),
        munis: Object.fromEntries(all(".map-municipality", (p) => [p.dataset.muni, `${p.dataset.clase} ${p.getAttribute("fill")}`])),
        legend: document.querySelector(".map-legend").textContent.replace(/\s+/g, " "),
      };
    });
    if (n < 5) {
      same(`step ${n} shades`, seen.fills, Object.fromEntries([...DEPARTMENTS.values()].sort((a, b) => a.id - b.id).map((d) => [d.id, `var(--data-seq-${d.band})`])));
      same(`step ${n} national in the key`, seen.legend.includes(`All published municipalities: ${T.board.national}%`), true);
    }
    if (n >= 2 && n < 5) {
      const cells = Object.entries(T.years.cells).flatMap(([y, row]) => Object.entries(row).filter(([, c]) => c).map(([d, c]) => [d, y, c]));
      const key = (r) => `${r[0]} ${r[1]}`;
      same(`step ${n} lines drawn`, seen.lines.map(key).sort(), cells.map(key).sort());
      // Width is linear in the count: the two ends fix the line, every other must lie on it.
      const w = new Map(seen.lines.map((r) => [key(r), r[2]]));
      const byCount = [...cells].sort((a, b) => a[2] - b[2]);
      const [lo, hi] = [byCount[0], byCount.at(-1)];
      const slope = (w.get(key(hi)) - w.get(key(lo))) / (hi[2] - lo[2]);
      same(`step ${n} line widths off the count`, byCount.filter((c) => !(slope > 0) || Math.abs(w.get(key(lo)) + slope * (c[2] - lo[2]) - w.get(key(c))) > 1e-6).map(key), []);
    } else same(`step ${n} has no lines`, seen.lines.length, 0);
    if (n === 3) same("names on the map", seen.names.map((x) => x.join(" ")).sort(), T.board.rows.slice(0, 3).map((d) => `${d.name} ${d.share}%`).sort());
    if (n === 4) {
      same("bar counts", seen.counts, YEARS.map((y) => hiddenOr(T.years.total[y])));
      const top = Math.max(...YEARS.map((y) => T.years.total[y] ?? 0));
      same("bars off the count", seen.bars.filter(([y, b]) => Math.abs(b / Math.max(...seen.bars.map((r) => r[1])) - T.years.total[y] / top) > 1e-9), []);
    }
    if (n === 5) {
      const fill = { more: "var(--data-div-3)", less: "url(#map-dots)", none: "var(--surface-3)", hidden: "url(#map-hatch)" };
      same("gap map classes", seen.munis, Object.fromEntries(Object.entries(T.gaps).sort((a, b) => a[0] - b[0]).map(([k, g]) => [k, `${g.class} ${fill[g.class]}`])));
      for (const [label, k] of [["More than predicted", "more"], ["Less than predicted", "less"], ["No clear gap", "none"], ["Too few to publish", "hidden"]]) same(`key: ${label}`, seen.legend.includes(`${label}: ${kinds(k).length}`), true);
    }
    await slider.evaluate((e) => e.focus({ preventScroll: true }));
    await page.keyboard.press("Home");
    for (const d of T.board.rows) {
      const short = `${d.name} department: ${d.share}% of households had someone who left`;
      const words = d.name === "Guatemala" ? short : `${d.name}, ${d.share}% of households had someone who left, 2008–2018`;
      same(`step ${n} ${d.name} aria`, await slider.getAttribute("aria-valuetext"), words);
      same(`step ${n} ${d.name} callout`, await text(page.locator(".map-callout")), [n === 5 ? short : words]);
      await page.keyboard.press("ArrowRight");
    }
    await page.keyboard.press("Escape");
    same(`step ${n} after Escape`, await page.locator(".map-callout").count(), 0);
    await slider.evaluate((e) => e.blur());
    await wide(`step ${n}`);
    if (!plant && colorScheme === "light") await page.screenshot({ path: `${out}/map-${n}-${width}.png` });
  }
  const step = await text(page.locator(".map-steps li p"));
  const dated = YEARS.filter((y) => y !== "no_declarado");
  const sum = (ys) => ys.reduce((s, y) => s + T.years.total[y], 0);
  const top = dated.reduce((a, b) => (T.years.total[b] > T.years.total[a] ? b : a));
  const says = [
    [0, [T.board.rows[0].name + " is highest", `${T.board.rows[0].share}%`, `${T.board.national}% in all published municipalities`]],
    [1, [N(sum(dated)), `${((100 * sum(dated.filter((y) => y >= "2013"))) / sum(dated)).toFixed(1)}% of them left in 2013 to 2018`]],
    [2, T.board.rows.slice(0, 3).map((d) => `${d.name} ${d.share}%`)],
    [3, [`largest year of leaving is ${top}: ${N(T.years.total[top])} people`, `Another ${N(T.years.total.no_declarado)} have no declared year`]],
    [4, [`${kinds("more").length} municipalities more`, `${kinds("less").length} less and ${kinds("none").length} no clear gap`, `${kinds("hidden").length} are hatched`]],
    [5, [`${Object.values(T.gaps).filter((g) => g.test).length} of the ${Object.keys(T.gaps).length} municipalities of 2002 are in the 4 departments`]],
  ];
  for (const [i, parts] of says) for (const p of parts) same(`step ${i + 1} text says "${p}"`, step[i].includes(p), true);

  // The figures behind the map, open.
  await page.getByRole("button", { name: "Show the figures as a table" }).click();
  const figures = page.locator("#map-table table");
  same("figures: departments", (await table(figures.nth(0))).sort(), T.board.rows.map((d) => [d.name, d.share, N(d.y)]).sort());
  const yearName = (y) => (y === "no_declarado" ? "Not declared" : y);
  same("figures: years", await table(figures.nth(1)), YEARS.map((y) => [yearName(y), hiddenOr(T.years.total[y])]));
  same("figures: lines", (await table(figures.nth(2))).sort(), T.board.rows.map((d) => [d.name, ...YEARS.map((y) => hiddenOr(T.years.cells[y][d.id]))]).sort());
  same("figures: gap", await table(figures.nth(3)), [["More than predicted", "more"], ["Less than predicted", "less"], ["No clear gap", "none"], ["Too few to publish", "hidden"]].map(([l, k]) => [l, N(kinds(k).length)]));
  same("figures: municipalities", (await table(figures.nth(4))).sort(), ["more", "less"].flatMap((k) => kinds(k).map((g) => [g.name, g.dep + (g.test ? " (test department)" : ""), `${k === "more" ? "More" : "Less"} than predicted`])).sort());
  await wide("figures open");

  // Who left.
  const sex = { hombre: "Men", mujer: "Women" };
  const age = { "<15": "under 15", "15-17": "15 to 17", "18-29": "18 to 29", "30-44": "30 to 44", "45+": "45 and over" };
  same("manifest", await table(page.locator("table.manifest")), T.people.groups.map((g) => [`${sex[g[0]]}, ${age[g[1]]} at leaving`, ...g.slice(2).map(N)]));
  const group = (g) => g[2] + g[3];
  const first = T.people.groups.reduce((a, b) => (group(b) > group(a) ? b : a));
  same("manifest lead", (await text(page.locator(".manifest-lead")))[0].startsWith(`${sex[first[0]]}, ${age[first[1]]} at leaving are the largest group: ${N(group(first))} of the ${N(T.people.groups.reduce((s, g) => s + group(g), 0))} people`), true);
  same("household size", (await table(page.locator(".size-warning table"))).map((r) => r.slice(1)), T.people.size.map((r) => [`${r[1]} (${r[2]} to ${r[3]})`, `${r[4]} (${r[5]} to ${r[6]})`]));

  // The desk: each ticket open alone, with its recorded answer.
  const tickets = page.locator(".desk-ticket > button");
  const answers = [];
  for (let i = 0; i < 12; i += 1) {
    await tickets.nth(i).click();
    same(`ticket ${i + 1} opens alone`, await page.locator(".desk-answer").count(), 1);
    const [panel] = await text(page.locator(".desk-answer"));
    answers.push(panel);
    same(`ticket ${i + 1} badges`, /AI-inferred.*Recorded/.test(panel), true);
    for (const n of T.desk[i]) same(`ticket ${i + 1} holds ${n}`, panel.replaceAll("−", "-").includes(n), true);
    await wide(`ticket ${i + 1}`);
  }
  await tickets.nth(11).click();
  same("last ticket closes", await page.locator(".desk-answer").count(), 0);

  // The findings.
  const lines = (await text(page.locator("#findings article.finding"))).join(" ");
  same("associations", (await table(page.locator(".findings-table"))).map((r) => r.slice(1, 4)), T.conditions.map((c) => [`${c.odds[0]} (${c.odds[1]} to ${c.odds[2]})`, c.holm, c.spatial]));
  const signed = (x) => `${x < 0 ? "−" : "+"}${Math.abs(x)}`;
  const r = T.rest;
  for (const part of [
    ...Object.entries(T.types).map(([t, [n, share]]) => `type ${t} (${n} municipalities): ${share}`),
    `The best gained ${r.best[1]} percentage points in mean absolute error (95% interval ${signed(r.best[2])} to ${signed(r.best[3])})`,
    `at least ${r.detect[0]} to ${r.detect[1]} points`,
    `about ${r.part4[2]} a year`, `${N(r.part4[0])} departures in ${N(r.part4[1])} person-years`,
    `${((100 * r.money[0]) / r.money[1]).toFixed(2)}% of households reported`, `${N(r.money[0])} of the ${N(r.money[1])} that answered`, `in ${r.money[2]} of the ${Object.keys(T.gaps).length} municipalities of 2002`,
    ...r.readers.map(([, n, w, p, u]) => `misread ${N(w)} of ${N(n)} sampled cells from columns that already added up (${p}, upper bound ${u})`),
  ]) same(`findings say "${part}"`, lines.includes(part), true);
  if (!plant) {
    if (width === 1280 && colorScheme === "light") {
      const sections = await page.locator("header, main > section, footer").evaluateAll((all) => all.map((s) => [s.id || s.tagName, s.innerText]));
      writeFileSync(`${out}/text.json`, JSON.stringify({ sections: Object.fromEntries(sections), answers }, null, 1));
    }
    for (const id of ["board", "manifest", "desk", "findings", "limits"]) await page.locator(`#${id}`).screenshot({ path: `${out}/${id}-${width}-${colorScheme}.png` });
  }
  await page.close();
}
await browser.close();
console.log(`${problems === 0 ? "PASS" : "FAIL"}  ${states} checks in ${WIDTHS.length * SCHEMES.length} runs, ${problems} problem(s)`);
process.exit(problems === 0 ? 0 : 1);
