// Content checks for the interaction sweep (studio ui-audit/scripts/interaction_sweep.mjs --content this-file).
// Written by the judge, independently of the site's code: every rule recomputes what the page should say from the
// published data (public/data/v1/*.json) and the story's conclusions, then compares it with what the page shows in
// the current state. The sweep calls check() after every state it drives (every type, offer, call and slider value).

const LABEL = (p, robust, leaning) => (p >= robust ? "Robust" : p >= leaning ? "Leaning" : "Depends on assumptions");
const EXAMPLE = { timing: "after_payday", clarity: "plain", lock_in_months: "3", rate_pct: "2" };

/** Load the data once, from the site being swept. */
export async function setup(base) {
  const get = async (f) => (await fetch(`${base}/data/v1/${f}`)).json();
  const [types, engine] = await Promise.all([get("types.json"), get("engine.json")]);
  return { types, engine };
}

/** Problems with what the page says in its current state ([] when it all agrees with the data). */
export async function check({ page, path, data }) {
  const s = await page.evaluate(() => {
    const txt = (sel) => document.querySelector(sel)?.textContent.replace(/\s+/g, " ").trim() ?? null;
    const sel = document.querySelector("main select, select");
    // The checked option of each radio group, by its visible label (the site's radios carry no value attribute).
    const radios = Object.fromEntries([...document.querySelectorAll("input[type=radio]:checked")].map((r) => [r.name, (r.labels?.[0]?.textContent ?? r.closest("label")?.textContent ?? "").trim()]));
    return {
      path: location.pathname,
      query: Object.fromEntries(new URLSearchParams(location.search)),
      type: sel ? Number(sel.value) : null,
      typeText: sel ? sel.options[sel.selectedIndex].textContent.replace(/^\d+\s*·\s*/, "").trim() : null,
      radios,
      main: (document.querySelector("main") || document.body).innerText.replace(/\s+/g, " "),
      verdict: txt("p.verdict"),
      chips: [...document.querySelectorAll(".chip")].map((c) => c.textContent.trim()),
      slider: document.querySelector(".ratio input[type=range]")?.value ?? null,
      sliderText: txt(".ratio > span"),
      decisions: [...document.querySelectorAll(".decisions li")].map((li) => ({
        id: Number(li.querySelector(".num")?.textContent),
        word: li.querySelector("b")?.textContent.trim(),
        meta: li.querySelector(".meta")?.textContent.replace(/\s+/g, " ").trim(),
      })),
      customers: document.querySelectorAll("main h3, .person").length,
      quote: txt(".call blockquote, blockquote"),
    };
  });
  const out = [];
  const typeName = (id) => data.types.types.find((t) => t.type_id === id)?.name;

  // Every page: the address carries the chosen type, and nothing ranks the AI layer against the forest (M6-0).
  if (s.type && s.query.type && Number(s.query.type) !== s.type) out.push(`address says type ${s.query.type}, the picker shows ${s.type}`);
  if (/\b(better|worse) (than|predictor than) the (forest|algorithm)|\b(beats|outperforms) the (forest|algorithm)/i.test(s.main))
    out.push("text ranks the AI layer against the forest");
  if (s.type && s.typeText !== typeName(s.type)) out.push(`picker shows "${s.typeText}" for type ${s.type}, data says "${typeName(s.type)}"`);

  // Chapters 4 and 5: synthetic method, offer described as switched, recorded-call note only where it was recorded.
  if (path.startsWith("/why") || path.startsWith("/try")) {
    if (!s.chips.some((c) => /Synthetic/.test(c))) out.push("the Synthetic badge is missing");
    const LABELS = {
      timing: { "After payday": "after_payday", "Before payday": "before_payday" },
      clarity: { "Plain words": "plain", "Bank jargon": "jargon" },
      lock_in_months: { "3 months": "3", "12 months": "12" },
      rate_pct: { "2% a year": "2", "3% a year": "3" },
    };
    const r = { ...EXAMPLE };
    for (const [k, map] of Object.entries(LABELS)) {
      if (s.radios[k] === undefined) continue;
      if (!(s.radios[k] in map)) out.push(`switch "${k}" shows an unknown option "${s.radios[k]}"`);
      else r[k] = map[s.radios[k]];
    }
    const want = [`${r.lock_in_months}-month`, `${r.rate_pct}%`, r.timing === "after_payday" ? "after payday" : "before payday"];
    if (r.clarity === "jargon") want.push("jargon");
    for (const w of want) if (!s.main.includes(w)) out.push(`offer switches say ${JSON.stringify(r)}, but the text never says "${w}"`);
    if (path.startsWith("/try")) {
      const changes = ["clarity", "lock_in_months", "rate_pct"].filter((k) => r[k] !== EXAMPLE[k]).length;
      const recorded = r.timing === "after_payday" && changes <= 1;
      const saysRecorded = s.main.includes("AI persona answers to this call are in chapter 3");
      const saysNone = s.main.includes("this offer has none");
      if (recorded && !saysRecorded) out.push(`offer ${JSON.stringify(r)} was recorded, but the note doesn't say so`);
      if (!recorded && !saysNone) out.push(`offer ${JSON.stringify(r)} was never recorded, but the note doesn't say "this offer has none"`);
    }
  }

  // Chapter 5: the verdict agrees with itself, the chosen type and the engine's settings.
  if (path.startsWith("/try") && s.verdict) {
    // M6c: the verdict gives the exact count ("159 of 200"); the label must follow count / n by the stated thresholds.
    const m = s.verdict.match(/^(.+) leads for (.+): within 1 point of the best in (\d+) of (\d+) futures \((Robust|Leaning|Depends on assumptions)\)/);
    if (!m) out.push(`verdict doesn't read as a verdict: "${s.verdict.slice(0, 90)}"`);
    else {
      const [, lead, who, p, n, label] = m;
      const c = data.engine.constants;
      if (!["App push", "SMS", "Email", "Phone call"].includes(lead)) out.push(`verdict leads with an unknown channel "${lead}"`);
      if (who !== typeName(s.type)) out.push(`verdict is for "${who}", the picker shows "${typeName(s.type)}"`);
      if (Number(n) !== c.n_scenarios) out.push(`verdict says ${n} futures, the engine runs ${c.n_scenarios}`);
      const expect = LABEL(Number(p) / Number(n), c.robust, c.leaning);
      if (expect !== label) out.push(`verdict: ${p} of ${n} is "${expect}" by the stated thresholds, the page says "${label}"`);
    }
  }

  // Chapter 5: each row of the table under the chart, its count against its label.
  if (path.startsWith("/try")) {
    const rows = await page.evaluate(() => [...document.querySelectorAll(".astable tbody tr")].map((tr) => [...tr.children].map((c) => c.textContent.trim())));
    const c = data.engine.constants;
    for (const [ch, , , within, label] of rows) {
      const m = within?.match(/^(\d+) of (\d+)$/);
      if (!m) { out.push(`table row ${ch}: "${within}" isn't a count of futures`); continue; }
      const expect = LABEL(Number(m[1]) / Number(m[2]), c.robust, c.leaning);
      if (expect !== label) out.push(`table row ${ch}: ${within} is "${expect}", the table says "${label}"`);
    }
  }

  // Chapter 5: whom to contact, recomputed from the 20 forests' real rates.
  if (path.startsWith("/try") && s.slider !== null) {
    const ratio = Math.round(10 ** ((Math.min(1000, Math.max(0, Number(s.slider))) / 1000) * 2));
    if (!s.sliderText?.includes(`worth ${ratio} times`)) out.push(`slider at ${s.slider} is a ratio of ${ratio}, the text says "${s.sliderText}"`);
    const { rates } = data.engine.decision_b;
    for (const row of s.decisions) {
      const r = rates.map((f) => f[row.id - 1]);
      const pays = r.filter((x) => x * ratio > 1).length / r.length;
      const contact = pays >= 0.5;
      const agree = contact ? pays : 1 - pays;
      const mean = r.reduce((a, b) => a + b, 0) / r.length;
      const want = {
        word: contact ? "Contact" : "Don't contact",
        n: `${Math.round(agree * 20)} of 20 versions agree`,
        be: `${(1 / mean).toFixed(1)}`,
      };
      if (row.word !== want.word) out.push(`type ${row.id} at ratio ${ratio}: page says "${row.word}", the data says "${want.word}"`);
      // M7 A2: "Robust" means the futures of the chart above; the contact list shows no such label
      if (/Robust|Leaning|Depends on assumptions/.test(row.meta ?? "")) out.push(`type ${row.id}: the contact list shows a futures label: "${row.meta}"`);
      for (const k of ["n", "be"]) if (!row.meta?.includes(want[k])) out.push(`type ${row.id} at ratio ${ratio}: expected "${want[k]}" in "${row.meta}"`);
    }
  }

  // Chapter 3: the chosen type's real yes-rate, four customers, the call as switched, refusal shares that add up.
  if (path.startsWith("/persona") && s.type) {
    const t = data.types.types.find((x) => x.type_id === s.type);
    const pct = `${Math.round(t.yes_rate * 100)}% of this type said yes in 2008–09`;
    if (!s.main.includes(pct)) out.push(`type ${s.type}: expected "${pct}"`);
    const CALLS = { "The example call": "example", "The same call, asked again": "same", "In bank jargon": "jargon", "Locked for 12 months": "12-months", "At 3% a year": "3-percent" };
    const call = CALLS[s.radios.call];
    if (s.radios.call !== undefined && !call) out.push(`call switch shows an unknown option "${s.radios.call}"`);
    const words = { jargon: /term deposit|interest|maturity|EUR|deposit/i, "12-months": /12 months|twelve months/i, "3-percent": /3%/ };
    if (words[call] && !words[call].test(s.quote ?? "")) out.push(`call "${call}" is chosen, but the quoted call doesn't say it: "${(s.quote ?? "").slice(0, 80)}"`);
  }
  if (path.startsWith("/persona") || path.startsWith("/why")) {
    const m = s.main.match(/Money right now:? (\d+)% · The offer doesn't fit:? (\d+)% · The message:? (\d+)%/);
    if (m) {
      const sum = Number(m[1]) + Number(m[2]) + Number(m[3]);
      if (Math.abs(sum - 100) > 2) out.push(`refusal shares add up to ${sum}%`);
    }
  }
  return out;
}
