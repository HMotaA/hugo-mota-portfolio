"""Desk audit A2 (2026-12-25): the desk's figures recomputed in DuckDB SQL from the recorded reads, on the old and
the corrected answer key. Shares no code with src/ or scripts/. Reads only.
Usage: python recompute.py <project folder> <old index.jsonl>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import hashlib, json, math, sys
import duckdb

P, OLD = Path(sys.argv[1]), Path(sys.argv[2])
E = P / "data/eval"
con = duckdb.connect()


def j(name, path):
    con.execute(f"create or replace table {name} as select * from read_json_auto('{str(path)}', format='newline_delimited', maximum_object_size=20000000)")


def wilson(k, n, z=1.959964):
    p = k / n
    c, h = (p + z*z/(2*n)) / (1 + z*z/n), z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return round(c - h, 4), round(c + h, 4)


j("vis", E/"reads/vision/reads.jsonl"); j("qw", E/"reads/qwen/reads.jsonl"); j("cl", E/"reads/claude/reads.jsonl")
j("cldec", E/"reads/claude/decoys.jsonl"); j("sheets", E/"reads/claude/sheets.jsonl"); j("scells", E/"reads/claude/sheet_cells.jsonl")
j("decoys", E/"decoys.jsonl")
for s in ("columns_test", "columns_validation"):
    j(s, E/f"{s}.jsonl")
con.execute("create table cols as " + " union all ".join(
    f"select '{s}' as s, cuadro||'|'||departamento||'|'||variable as k, printed_check as chk, unnest(cell_ids) as c from {s}"
    for s in ("columns_test", "columns_validation")))
print("cells in both sets:", con.execute("select count(*) from (select c from cols group by c having count(*)>1)").fetchone()[0])
con.execute("create table clall as select cell_id, value from cl union all select cell_id, value from cldec")
for label, path in (("OLD key", OLD), ("CORRECTED key", P/"data/cells/index.jsonl")):
    j("idx", path)
    print(f"\n== {label}: sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")
    # machine gates
    for r in ("vis", "qw"):
        g = con.execute(f"""select d."set", count(*), sum(case when r.value = i.value then 1 else 0 end)
          from decoys d join idx i on i.cell_id=d.cell_id left join {r} r on r.cell_id=d.cell_id
          where d."set" like 'columns%' group by 1 order by 1""").fetchall()
        print("decoy gate", r, [(s, f"{k} of {n}", "counts" if k/n >= .9 else "masked") for s, n, k in g])
        con.execute(f"create or replace table ok_{r} as select * from (values " + ",".join(f"('{s}',{k/n >= .9})" for s, n, k in g) + ") t(s, ok)")
    con.execute("""create or replace table goodsheet as select s.sheet from sheets s join (
        select x.sheet, bool_and(coalesce(a.value = i.value, false)) ok from (select sheet, unnest(decoys) d from scells) x
        join idx i on i.cell_id=x.d left join clall a on a.cell_id=x.d group by 1) q on q.sheet=s.sheet where s.blind and q.ok""")
    print("Claude sheets that count:", con.execute("select (select count(*) from goodsheet), (select count(*) from scells)").fetchone())
    con.execute("create or replace table counted as select distinct unnest(cells) c from scells where sheet in (select sheet from goodsheet)")
    con.execute("""create or replace table w as select cols.*, i.value truth,
        case when ov.ok then vis.value end v, case when oq.ok then qw.value end q, case when counted.c is not null then cl.value end cv
        from cols left join idx i on i.cell_id=cols.c left join vis on vis.cell_id=cols.c left join qw on qw.cell_id=cols.c
        left join cl on cl.cell_id=cols.c left join counted on counted.c=cols.c join ok_vis ov on ov.s=cols.s join ok_qw oq on oq.s=cols.s""")
    con.execute("create or replace table a as select *, case when v=q then v when q=cv then q when v=cv then v end ag from w")
    con.execute("create or replace table colres as select s,k,count(*) n, count(ag)=count(*) and sum(ag)=any_value(chk) acc from a group by 1,2")
    for s, ncol, ncell, ac, acell in con.execute("""select s,count(*),sum(n),sum(acc::int),sum(case when acc then n else 0 end) from colres group by 1 order by 1""").fetchall():
        wrong = con.execute("select a.c, a.ag, a.truth from a join colres r using(s,k) where r.acc and a.s=? and a.ag is distinct from a.truth order by 1", [s]).fetchall()
        print(f"{s}: {ncol} columns, {ncell} cells; accepted {ac} columns, {acell} cells; accepted cells wrong {len(wrong)} {wrong}")
        print("   unaccepted columns: no agreed value on some cell / full but sum fails:", con.execute("""select sum((m)::int), sum((not m)::int) from (select k, count(ag)<count(*) m from a where s=? group by 1) join (select k from colres where s=? and not acc) using(k)""", [s, s]).fetchone(),
              "| cells with 2+ counting readings before Claude:", con.execute("select count(*) from w where s=? and v is not null and q is not null", [s]).fetchone()[0],
              "| cells missing Qwen, Claude reading:", con.execute("select count(*)-count(q), count(*)-count(cv) from w where s=?", [s]).fetchone())
    if label.startswith("OLD"):
        pub = list(__import__('csv').DictReader((P/"reports/desk/columns.csv").open()))
        mine = {(s, k): bool(x) for s, k, x in con.execute("select s,k,acc from colres").fetchall()}
        print("accept flags differing from reports/desk/columns.csv:", sum(mine[(r['set'], r['column'])] != (r['accepted'] == 'True') for r in pub), "of", len(pub))
    dis = con.execute("""select c, v, q, cv, truth from w where (v<>q) or (q<>cv) or (v<>cv) order by c""").fetchall()
    print("disagreements:", len(dis))
    for d in dis: print("  ", d)
expl = {r["cell_id"]: r["answer"] for r in map(json.loads, (P/"data/eval/desk/explanations.jsonl").open())}
one = {r["cell_id"]: r["answer"] for r in map(json.loads, (P/"runs/desk-explain/attempt1/explanations.jsonl").open())}
A = {r["cell_id"]: r["judge_cause"] for r in map(json.loads, (E/"judge/blind_causes.jsonl").open())}
B = {r["cell_id"]: r for r in map(json.loads, (E/"judge/explanations.jsonl").open())}
print("\n== D3")
print("same cells in all files:", set(expl) == set(one) == set(A) == set(B) == {d[0] for d in dis})
print("attempt 1: empty answers", sum(x == "" for x in one.values()), "judge 'unclear'", sum(x == "unclear" for x in A.values()), "agree 0 of 4, Wilson", wilson(0, 4))
k = sum(B[c]["agree"] for c in B); print("attempt 2: agree", k, "of", len(B), "Wilson", wilson(k, len(B)), "; same cause", sum(expl[c]["cause"] == A[c] for c in A), "; causes", sorted({x["cause"] for x in expl.values()}))
import re
rd = {d[0]: {x for x in d[1:4] if x is not None} for d in dis}
print("numbers in notes not given by a reader:", [(c, n) for c in expl for n in re.findall(r"\d[\d,]*", expl[c]["note"]) if int(n.replace(",", "")) not in rd[c]])
run = json.loads((P/"runs/desk-explain/run.json").read_text())
print("explainer seconds", round(sum(x["seconds"] for x in run["calls"]), 1), "tokens out", min(x["tokens_out"] for x in run["calls"]), "to", max(x["tokens_out"] for x in run["calls"]))
m1 = json.loads((P/"results/extraction/run_result.json").read_text())
print("M1 cost inputs", m1["speed_wall_seconds_per_1000"], m1["claude_session_minutes_per_1000"], "sum Vision+Qwen", round(m1["speed_wall_seconds_per_1000"]["vision_ocr"] + m1["speed_wall_seconds_per_1000"]["qwen"], 1), "M1 accepted", m1["columns_test"]["accepted"], m1["columns_validation"]["accepted"])
rl = {r["cell_id"]: r for r in map(json.loads, (E/"read_list.jsonl").open())}
print("pass A inputs hash", hashlib.sha256("\n".join(f"{c}\t{rl[c]['crop']}" for c in sorted(A)).encode()).hexdigest())
print("crop bytes = read list = run records:", all(hashlib.sha256((P/"data/cells/crops"/rl[x["cell_id"]]["crop"]).read_bytes()).hexdigest() == rl[x["cell_id"]]["crop_sha256"] == x["png_sha256"] for x in run["calls"]))
for f, w in (("config/desk_explain_prompt.txt", run["prompt_template_sha256"]), ("data/eval/desk/disagreements.jsonl", run["input_sha256"]), ("data/eval/desk/explanations.jsonl", run["output_sha256"]), ("docs/prompts/desk-judge.md", json.loads((E/"judge/blind_causes.jsonl").open().readline())["prompt_sha256"])):
    print("hash", f, hashlib.sha256((P/f).read_bytes()).hexdigest() == w)
