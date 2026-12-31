// Content rules for interaction_sweep.mjs (ui-audit section 4), written by the judge from the published data files
// alone, never from the site's code: every state the sweep reaches must agree with data/tablero.json and
// data/mesa.json, recomputed here by its own path.
//   setup(base): load and recheck the data once.   check({page, path, state, data}): problems in the current state.
const ECOLOGICAL = "These are municipal patterns, not facts about any person or household.";
const norm = (s) => String(s ?? "").replace(/\s+/g, " ").trim();
const pct2 = (x) => `${x.toFixed(2)}%`;
const count = (n) => n.toLocaleString("en-US");
// A database query, a field name (snake_case) or the Spanish check status: none may reach the reader (M10).
const RAW = /\bSELECT\b|\b(?:FROM|JOIN) \w+_\w+|\b[a-z0-9]+_[a-z_]+\b|\bverificado\b/;
const figures = (s) => (norm(s).match(/-?\d[\d.,]*\d|\d/g) ?? []).join(" ");
// The recorded text, or, where it holds raw names, the same figures in the same order without those names.
const NAME = /\b[a-z0-9]+_[a-z_]+\b/g;
const shows = (panel, recorded) => RAW.test(recorded) ? figures(panel).includes(figures(recorded.replace(NAME, ""))) : panel.includes(norm(recorded));

export async function setup(base) {
  const get = async (f) => {
    const r = await fetch(`${base}/data/${f}`);
    if (!r.ok) throw new Error(`content_check: data/${f} answered ${r.status}`);
    return r.json();
  };
  const board = await get("tablero.json");
  const desk = await get("mesa.json");
  const problems = [];
  // The shares themselves, recomputed from the counts, so a wrong share in the file can't pass as "agrees with data".
  for (const d of [board.nacional, ...board.departamentos]) {
    const share = Math.round((d.hogares_emigrante / d.hogares) * 10000) / 100;
    if (Math.abs(share - d.porcentaje) > 0.005) problems.push(`${d.nombre ?? "national"}: ${d.porcentaje}% in the file, ${share}% from its counts`);
  }
  // Status from its rule: within cerca_puntos points of the national rate is near, else above or below.
  const status = (p) => (Math.abs(p - board.nacional.porcentaje) <= board.cerca_puntos ? "Near" : p > board.nacional.porcentaje ? "Above" : "Below");
  const rows = [...board.departamentos].sort((a, b) => b.porcentaje - a.porcentaje);
  return { board, desk, rows, status, dataProblems: problems };
}

export async function check({ page, data }) {
  // The board loads after the page; a board that never shows is a problem below, not a check to skip.
  await page.waitForSelector("table.board tbody tr", { timeout: 5000 }).catch(() => undefined);
  const problems = [...data.dataProblems];
  const seen = await page.evaluate(() => {
    const text = (e) => (e?.textContent ?? "").replace(/\s+/g, " ").trim();
    return {
      body: text(document.body),
      desk: text(document.querySelector("#desk")),
      board: [...document.querySelectorAll("table.board tbody tr")].map((tr) => [...tr.children].map(text)),
      figures: (() => {
        const box = document.querySelector("#map-table");
        if (!box || box.hidden) return null;
        const t = box.querySelector("table");
        return [...(t?.querySelectorAll("tbody tr") ?? [])].map((tr) => [...tr.children].map(text));
      })(),
      expanded: [...document.querySelectorAll('.desk-ticket > button[aria-expanded="true"]')].map((b) => ({
        question: text(b.querySelector(".desk-question")),
        qid: (b.getAttribute("aria-controls") ?? "").replace("answer-", ""),
        panel: b.getAttribute("aria-controls"),
      })),
      panels: [...document.querySelectorAll(".desk-answer")].map((p) => ({ id: p.id, text: text(p) })),
    };
  });

  // The board: 22 rows, highest share first, each share, count and status as the data and its rule say.
  if (seen.board.length !== data.rows.length) problems.push(`the board shows ${seen.board.length} rows, the data has ${data.rows.length}`);
  seen.board.forEach((cells, i) => {
    const d = data.rows[i];
    if (!d) return;
    const [name, share, households, status] = cells;
    if (name !== d.nombre) problems.push(`board row ${i + 1} is ${name}, the data's rank ${i + 1} is ${d.nombre}`);
    if (share !== pct2(d.porcentaje)) problems.push(`${d.nombre}: the board says ${share}, the data ${pct2(d.porcentaje)}`);
    if (households !== `${count(d.hogares_emigrante)} households`) problems.push(`${d.nombre}: the board count is "${households}", the data ${count(d.hogares_emigrante)}`);
    if (status !== data.status(d.porcentaje)) problems.push(`${d.nombre}: status "${status}", the rule gives "${data.status(d.porcentaje)}"`);
  });
  if (!seen.body.includes(`All published municipalities: ${pct2(data.board.nacional.porcentaje)} of households`)) problems.push("the national rate under the board is missing or differs from the data");

  // The figures table, when open: the same departments and numbers as the data.
  if (seen.figures) {
    const want = new Map(data.board.departamentos.map((d) => [d.nombre, d]));
    if (seen.figures.length !== want.size) problems.push(`the figures table has ${seen.figures.length} departments, the data ${want.size}`);
    for (const [name, share, households] of seen.figures) {
      const d = want.get(name);
      if (!d) { problems.push(`the figures table lists "${name}", not in the data`); continue; }
      if (share !== d.porcentaje.toFixed(2)) problems.push(`figures table, ${name}: ${share}, the data ${d.porcentaje.toFixed(2)}`);
      if (households !== count(d.hogares_emigrante)) problems.push(`figures table, ${name}: ${households} households, the data ${count(d.hogares_emigrante)}`);
    }
  }

  // The desk: at most one answer open, and the open one is the recorded answer to the open ticket's question.
  if (seen.expanded.length > 1) problems.push(`${seen.expanded.length} desk answers are open at once; the desk opens one`);
  if (seen.panels.length !== seen.expanded.length) problems.push(`${seen.panels.length} answer panels shown for ${seen.expanded.length} open tickets`);
  for (const e of seen.expanded) {
    const a = data.desk.respuestas.find((r) => (RAW.test(r.question) ? r.qid === e.qid && figures(r.question.replace(NAME, "")) === figures(e.question) : norm(r.question) === e.question));
    if (!a) { problems.push(`an open ticket asks "${e.question.slice(0, 60)}", a question the recorded run does not have`); continue; }
    const panel = seen.panels.find((p) => p.id === e.panel);
    if (!panel) { problems.push(`the open ticket for ${a.qid} has no answer panel`); continue; }
    if (panel.id !== `answer-${a.qid}`) problems.push(`the ticket for ${a.qid} opens ${panel.id}`);
    if (!shows(panel.text, a.answer_short)) problems.push(`${a.qid}: the panel does not show the recorded answer`);
    if (!/AI-inferred/.test(panel.text) || !/Recorded/.test(panel.text)) problems.push(`${a.qid}: the AI-inferred and Recorded badges must both show`);
    if (a.refused !== panel.text.includes("Refused because")) problems.push(`${a.qid}: refused is ${a.refused} in the data, the panel ${a.refused ? "does not say" : "says"} it was refused`);
    for (const c of a.claims ?? []) if (!a.refused && !shows(panel.text, c.text)) problems.push(`${a.qid}: a recorded claim is missing from the panel`);
  }

  const raw = RAW.exec(seen.desk);
  if (raw) problems.push(`the desk shows a query or a field name: "${raw[0]}"`);

  // No word boundary first: the page's text runs together, so an id can follow the file name directly.
  const id = /\d+-[a-z]+(?:-[a-z0-9]+)+/.exec(seen.desk);
  if (id) problems.push(`the desk shows a section id: "${id[0]}"`);

  // The ecological sentence closes the board, the map and the manifest.
  const eco = seen.body.split(ECOLOGICAL).length - 1;
  if (eco < 3) problems.push(`the ecological sentence shows ${eco} times; the board, the map and the manifest each carry it`);
  return problems;
}
