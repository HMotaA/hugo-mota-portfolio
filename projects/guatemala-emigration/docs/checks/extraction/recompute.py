"""ds-audit of M1 (extraction): recompute the published numbers by another path (DuckDB SQL, own bootstrap).

Imports nothing from src/ or scripts/m1_*. Usage, from the project folder:
    git show 3be3f28:./data/cells/index.jsonl > /tmp/index_old.jsonl
    python recompute.py /tmp/index_old.jsonl [data/cells/index.jsonl]
The first index is the answer key the published scores used (SHA-256 c57d6552...); pass the corrected one to see its effect.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import collections
import csv
import hashlib
import json
import math
import re
from datetime import datetime

import duckdb
import numpy as np

E = "data/eval/"


def jl(p):
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]


def wilson(k, n, z=1.959963984540054):
    p = k / n
    d = 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def boot(rows, seed, strat=False, b=10000):
    """Page bootstrap by multinomial page weights. rows: (page, stratum, value). Percentiles 2.5 and 97.5 of the mean."""
    rng, num, den = np.random.default_rng(seed), 0, 0
    for g in sorted({r[1] for r in rows}) if strat else [None]:
        agg = collections.defaultdict(lambda: [0, 0])
        for pg, st, v in rows:
            if g is None or st == g:
                agg[pg][0] += v
                agg[pg][1] += 1
        a = np.array(list(agg.values()), float)
        w = rng.multinomial(len(a), np.ones(len(a)) / len(a), size=b)
        num, den = num + w @ a[:, 0], den + w @ a[:, 1]
    return [float(x) for x in np.percentile(num / den, [2.5, 97.5])]


def load(index):
    """The answer key, the sets and every reader's readings as DuckDB tables."""
    sha = hashlib.sha256(open(index, "rb").read()).hexdigest()
    print(f"\n===== answer key {sha[:12]} =====")
    con = duckdb.connect()
    con.execute(f"""create table ix as select * from read_json('{index}', format='newline_delimited',
      columns={{cell_id:'VARCHAR',cuadro:'VARCHAR',departamento:'VARCHAR',variable:'VARCHAR',fila:'INT',page:'INT',
      value:'BIGINT',estado:'VARCHAR',lectores:'VARCHAR',tilted_page:'BOOLEAN',box:'DOUBLE[]'}})""")
    con.execute(f"create table rep as select * from read_json('{E}representative.jsonl', format='newline_delimited')")
    con.execute(f"create table hard as select * from read_json('{E}hard_set.jsonl', format='newline_delimited')")
    con.execute(f"create table dec as select * from read_json('{E}decoys.jsonl', format='newline_delimited')")
    for s in ("test", "validation"):
        con.execute(f"""create table col_{s} as select row_number() over () k, printed_check, unnest(cell_ids) cell_id
          from read_json('{E}columns_{s}.jsonl', format='newline_delimited')""")
    cols = "columns={cell_id:'VARCHAR',value:'BIGINT',raw:'VARCHAR'}, format='newline_delimited'"
    con.execute("create table rd(reader varchar, cell_id varchar, value bigint, raw varchar)")
    for r, f in (("vision", "vision/reads"), ("qwen", "qwen/reads"), ("claude", "claude/reads"),
                 ("claude", "claude/decoys"), ("row", "row_qwen/reads")):
        con.execute(f"insert into rd select '{r}', cell_id, value, raw from read_json('{E}reads/{f}.jsonl', {cols})")
    return con


def gates(con):
    """Decoy gates and Claude's sheets; view ok_cell holds the cells of counting rounds."""
    con.execute("""create table gate as select r.reader, d.set s, count(*) n, sum((r.value is not distinct from i.value)::int) k
      from dec d join ix i using(cell_id) join rd r using(cell_id) where r.reader<>'claude' group by all""")
    print("decoy gate:", con.execute("select reader, s, k, n, round(100.0*k/n,1) pct, k>=0.9*n ok from gate order by 1,2").fetchall())
    con.execute(f"""create table sheets as with c as (select sheet, unnest(cells) cell_id from
      read_json('{E}reads/claude/sheet_cells.jsonl', format='newline_delimited')),
      d as (select sheet, unnest(decoys) cell_id from read_json('{E}reads/claude/sheet_cells.jsonl', format='newline_delimited')),
      g as (select sheet, bool_and(r.value is not distinct from i.value) ok from d join ix i using(cell_id)
            left join rd r on r.cell_id=d.cell_id and r.reader='claude' group by sheet)
      select c.sheet, c.cell_id, g.ok, s.blind from c join g using(sheet)
      join (select sheet, blind from read_json('{E}reads/claude/sheets.jsonl', format='newline_delimited')) s using(sheet)""")
    print("Claude sheets, blind, decoys right, counted:", con.execute("""select count(distinct sheet), count(distinct sheet)
      filter(blind), count(distinct sheet) filter(ok), count(distinct sheet) filter(ok and blind) from sheets""").fetchone())
    con.execute("""create view ok_cell as
      select 'claude' reader, cell_id, 'any' s from sheets where ok and blind
      union all select g.reader, x.cell_id, x.s from gate g join (select cell_id,'representative' s from rep union all
        select cell_id,'hard' from hard union all select cell_id,'columns_test' from col_test union all
        select cell_id,'columns_validation' from col_validation) x on g.s=x.s where g.k>=0.9*g.n""")


READER = {"vision": "V", "qwen": "Q", "row": "Q", "claude": "E"}  # letter of each reader in the key's `lectores`


def without_family(got, f):
    s = [x for x in got if x[0][0] != f]
    return round(100 * sum(1 - x[2] for x in s) / len(s), 2)


def without_page(got, w, p):
    return 100 * (w - sum(1 - x[2] for x in got if x[1] == p)) / sum(x[1] != p for x in got)


def by_family(got):
    """Wrong and all cells by table family and by tilt."""
    fam = collections.defaultdict(lambda: [0, 0])
    for x in got:
        for k in (x[0][0], x[0].split("|")[2]):
            fam[k][0] += 1 - x[2]
            fam[k][1] += 1
    return fam


def breakdown(got, w):
    """Where one reader's errors are, and its error without each family of tables and each page."""
    pages = collections.Counter(x[1] for x in got if not x[2])
    fam = by_family(got)
    print(f"   wrong/n by family and tilt: { {k: tuple(v) for k, v in sorted(fam.items())} }; pages with most errors {pages.most_common(3)}")
    loo = [(f, without_family(got, f)) for f in "ABCD"]
    loop = [without_page(got, w, p) for p in {x[1] for x in got}]
    print(f"   leave one family out, error %: {loo}; leave one page out: {min(loop):.2f} to {max(loop):.2f}")


def score_reader(con, r):
    """H1 for one reader: its error on the cells that it did not help to publish, in a counting round."""
    q = f"""select p.stratum, i.page, (rd.value is not distinct from i.value)::int ok, i.cell_id, rd.value v, rd.raw, i.value t
      from rep p join ix i using(cell_id) left join rd on rd.cell_id=p.cell_id and rd.reader='{r}'
      where not contains(coalesce(nullif(i.lectores,''),'V'), '{READER[r]}')"""
    elig = con.execute(q).fetchall()
    ok = {c for (c,) in con.execute(f"select cell_id from ok_cell where reader='{r}' and s in ('any','representative')").fetchall()}
    got = [x for x in elig if x[3] in ok]
    if not got:
        print(f"H1 {r}: eligible {len(elig)}, none in a counting round")
        return got
    n, w = len(got), sum(1 - x[2] for x in got)
    ups = [boot([(x[1], 0, 1 - x[2]) for x in got], s)[1] for s in (1, 2, 3, 4)]
    print(f"H1 {r}: eligible {len(elig)}, scored {n}, wrong {w}, error {100*w/n:.2f}%, Wilson upper {100*wilson(w,n)[1]:.2f}%, "
          f"page-bootstrap upper, 4 other seeds: {[round(100*u,2) for u in ups]}")
    breakdown(got, w)
    return got


def population(con, scored):
    """Design weights: population of each stratum on test pages, and the errors weighted to it."""
    con.execute(f"create table pg as select unnest(map_keys(pages))::int page, unnest(map_values(pages)) part from (select pages::map(varchar,varchar) pages from read_json('{E}page_split.json'))")
    pop = dict(con.execute("""with a as (select i.*, length(value::varchar) d from ix i join pg using(page) where part='test' and box is not null
        and cell_id not in (select cell_id from hard)
        and split_part(estado,' (',1) in ('verificado: suma de municipios = departamento','verificado A1: dos lectores + suma')
        and not regexp_matches(estado,'derivado|tomado de|resuelto: lectura que cuadra|A4|página 89'))
      select cuadro[1]||'|'||case when d<=2 then '1-2' when d>=5 then '5+' else d::varchar end||'|'||case when tilted_page then 'tilted' else 'flat' end s, count(*) from a group by 1""").fetchall())
    print("population of the draw:", sum(pop.values()), "cells in", len(pop), "strata")
    for r in ("qwen", "claude", "row"):
        by = collections.defaultdict(list)
        for x in scored[r]:
            by[x[0]].append(1 - x[2])
        tot = sum(pop[s] for s in by)
        print(f"   {r}: error weighted to the population {100*sum(pop[s]*np.mean(v) for s, v in by.items())/tot:.2f}%, as published (unweighted) "
              f"{100*sum(map(sum, by.values()))/sum(map(len, by.values())):.2f}%")


def agreement(scored):
    """Do Qwen and Claude agree with each other against the key?"""
    qv, cv = ({x[3]: (x[4], x[2]) for x in scored[r]} for r in ("qwen", "claude"))
    print("representative cells where Qwen and Claude give the same number and the key another:",
          sorted((c, qv[c][0]) for c in qv if c in cv and not qv[c][1] and qv[c][0] is not None and qv[c][0] == cv[c][0]))


def vote(con):
    """The vote of two of three, on the hard and the representative cells."""
    con.execute("""create view v as select r.reader, r.cell_id, o.s, r.value from rd r join ok_cell o on o.reader=r.reader and o.cell_id=r.cell_id where r.reader<>'row'""")
    con.execute("""create table vote as select cell_id, s, value from (select a.cell_id, x.s, a.value, count(distinct a.reader) k from v a
      join (select cell_id,'hard' s from hard union select cell_id,'representative' from rep union select cell_id,'columns_test' from col_test
      union select cell_id,'columns_validation' from col_validation) x on x.cell_id=a.cell_id and a.s in ('any', x.s) where a.value is not null group by all) where k>=2""")
    print("vote on hard: agreed, right:", con.execute("select count(vote.value), sum((vote.value=h.truth)::int) from hard h left join vote on vote.cell_id=h.cell_id and s='hard'").fetchone(),
          "| representative right:", con.execute("select sum((vote.value=i.value)::int) from rep join ix i using(cell_id) join vote on vote.cell_id=rep.cell_id and s='representative'").fetchone()[0])


def hard_cells(con):
    """The hard cells with every reader's value: cell, page, stratum, truth, published, Qwen, Claude, vote, counted, raw."""
    h = con.execute("""select h.cell_id, h.page, h.stratum, h.truth, h.published, q.value, c.value, vote.value, sh.cell_id is not null,
        c.raw from hard h left join rd q on q.cell_id=h.cell_id and q.reader='qwen' left join rd c on c.cell_id=h.cell_id and c.reader='claude'
        left join vote on vote.cell_id=h.cell_id and vote.s='hard' left join (select cell_id from sheets where ok and blind) sh on sh.cell_id=h.cell_id""").fetchall()
    return h


def right_of(sub, i, s=None):
    """Right and all of the hard cells `sub` for the reader in column i, in one stratum if given."""
    sub = [x for x in sub if s in (None, x[2])]
    return sum(x[i] == x[3] for x in sub), len(sub)


def hard_scores(h):
    """Right answers on the hard cells, by reader and page 89 or not."""
    c = [x for x in h if x[8]]
    for nm, i, sub in (("qwen, all", 5, h), ("claude, counted", 6, c), ("qwen, Claude's cells", 5, c), ("vote, all", 7, h), ("vote, Claude's cells", 7, c)):
        t = {s: right_of(sub, i, s) for s in ("page 89", "other")}
        print("hard {}: {} of {}; {}".format(nm, *right_of(sub, i), t))


def h2(c):
    """H2, vote minus Claude, on the cells of Claude's counted sheets."""
    d = [(x[1], x[2], int(x[7] == x[3]) - int(x[6] == x[3])) for x in c]
    print(f"H2 vote minus Claude: {100*sum(x[2] for x in d)/len(d):.2f} points, intervals from 4 other seeds",
          [[round(100 * y, 1) for y in boot(d, s, True)] for s in (1, 2, 3, 4)])
    print("Claude '?' on hard:", sum(x[9].strip() == "?" for x in c), "; answered and right:", sum(x[6] == x[3] for x in c))


def against_published(h):
    """The hard cells scored against the published value instead of Hugo's answer."""
    pub = [x for x in h if x[4] is not None]
    df = [x for x in pub if x[4] != x[3]]
    print("hard cells where the published value is another number than Hugo's answer:", [(x[0], x[3], x[4], x[5], x[6]) for x in df], "(cell, Hugo, published, Qwen, Claude)")
    print(f"hard cells with a published value: {len(pub)}; scored against it Qwen {sum(x[5]==x[4] for x in pub)}, Claude {sum(x[6]==x[4] and x[8] for x in pub)} of {sum(x[8] for x in pub)}")


def columns(con):
    """Columns that the vote and the printed total accept."""
    for s in ("test", "validation"):
        a, n = con.execute(f"""select sum(ok::int), count(*) from (select k, count(vote.value)=count(*) and sum(vote.value)=any_value(printed_check) ok
          from col_{s} c left join vote on vote.cell_id=c.cell_id and s='columns_{s}' group by k)""").fetchone()
        print(f"columns {s}: accepted {a} of {n}, Wilson {[round(100*x,1) for x in wilson(a,n)]}")
        print("   accepted columns with a value unlike the key:", con.execute(f"""select count(distinct k) from (select k, count(vote.value)=count(*) and sum(vote.value)=any_value(printed_check) ok,
          sum((vote.value<>i.value)::int) bad from col_{s} c join ix i using(cell_id) left join vote on vote.cell_id=c.cell_id and s='columns_{s}' group by k) where ok and bad>0""").fetchone()[0])


def error_kind(v, t, raw):
    """The kind of one wrong reading v of t: empty, a separator, one digit for another, or other."""
    t = str(t)
    if v is None:
        k = "separator" if re.sub(r"[^0-9]", "", raw or "") == t else "empty"
    else:
        v = str(v)
        df = [i for i in range(len(t)) if len(v) == len(t) and v[i] != t[i]]
        k = f"{t[df[0]]}>{v[df[0]]}" if len(df) == 1 else "other or length"
    return k


def wrong_draw(scored, readers, blank):
    """Wrong readings of the representative cells, those with an empty raw text or the others."""
    return [(r, x[4], x[6], x[5]) for r in readers for x in scored[r] if not x[2] and (x[5] == "") == blank]


def wrong_readings(con, scored, h, c):
    """Every scored wrong reading as (reader, value, truth, raw text)."""
    qraw = dict(con.execute("select cell_id, raw from rd where reader='qwen'").fetchall())
    return (wrong_draw(scored, ("qwen", "claude", "row"), False) + [("qwen", x[5], x[3], qraw[x[0]]) for x in h if x[5] != x[3]]
            + [("claude", x[6], x[3], x[9]) for x in c if x[6] != x[3]] + wrong_draw(scored, ("row", "qwen"), True))


def error_types(con, scored, h, c):
    """Error types, own classifier."""
    et = collections.Counter()
    per = collections.Counter()
    trows = wrong_readings(con, scored, h, c)
    for r, v, t, raw in trows:
        k = error_kind(v, t, raw)
        et[k] += 1
        per[(r, k == "empty")] += 1
    print("measured errors:", len(trows), et.most_common(6), "; empty by reader:", {a: n for (a, e), n in per.items() if e}, "; not empty:", {a: n for (a, e), n in per.items() if not e})


def ocr(con):
    """Single-crop OCR against the key, and how many labels used each reader."""
    print("single-crop OCR against cells published from OCR alone:", con.execute("select count(*), sum((r.value=i.value)::int) from ix i join rd r on r.cell_id=i.cell_id and reader='vision' where coalesce(lectores,'')='' and i.value is not null").fetchone(),
          "; without decoys:", con.execute("select count(*), sum((r.value=i.value)::int) from ix i join rd r on r.cell_id=i.cell_id and reader='vision' where coalesce(lectores,'')='' and i.value is not null and i.cell_id not in (select cell_id from dec)").fetchone(),
          "; verificado only:", con.execute("select count(*), sum((r.value=i.value)::int) from ix i join rd r on r.cell_id=i.cell_id and reader='vision' where coalesce(lectores,'')='' and estado like 'verificado%'").fetchone())
    print("labels of the 2,500 that used Qwen, Claude:", con.execute("select sum(contains(coalesce(lectores,''),'Q')::int), sum(contains(coalesce(lectores,''),'E')::int) from rep join ix using(cell_id)").fetchone())


def overlap(con):
    """Split and overlap of the sets, and their sizes."""
    print("pages of rep and test columns that are not test pages:", con.execute("select count(*) from (select cell_id from rep union select cell_id from col_test) join ix using(cell_id) join pg using(page) where part<>'test'").fetchone()[0],
          "; validation-column cells off validation pages:", con.execute("select count(*) from col_validation join ix using(cell_id) join pg using(page) where part<>'validation'").fetchone()[0],
          "; hard in rep or columns:", con.execute("select count(*) from hard where cell_id in (select cell_id from rep union select cell_id from col_test union select cell_id from col_validation)").fetchone()[0],
          "; decoys in a set:", con.execute("select count(*) from dec where cell_id in (select cell_id from rep union select cell_id from hard union select cell_id from col_test union select cell_id from col_validation)").fetchone()[0],
          "; pages:", con.execute("select part, count(*) from pg group by 1 order by 1").fetchall())
    print("rows: rep, hard, col test, col validation, decoys, read list, reads per reader:",
          [con.execute(f"select count(*) from {t}").fetchone()[0] for t in ("rep", "hard", "col_test", "col_validation", "dec")], len(jl(E + "read_list.jsonl")),
          con.execute("select reader, count(*), count(distinct cell_id) from rd group by 1 order by 1").fetchall())


def speed():
    """Seconds per 1,000 cells."""
    for f in ("vision", "qwen", "row_qwen"):
        j = json.load(open(f"{E}reads/{f}/run.json"))
        a, b = (datetime.fromisoformat(j[k].replace("Z", "+00:00")) for k in ("started", "ended"))
        print(f"speed {f}: {(b-a).total_seconds()/6891*1000:.1f} s per 1,000")
    print(f"Claude minutes per 1,000: {sum(s['seconds'] for s in jl(E+'reads/claude/sheets.jsonl'))/60/6891*1000:.1f}")


def repeats():
    """Cells that a second run reads the same."""
    for f in ("qwen", "row_qwen"):
        m = {r["cell_id"]: (r["value"], r["raw"]) for r in jl(f"{E}reads/{f}/reads.jsonl")}
        rr = jl(f"{E}reads/{f}/reads_repeat.jsonl")
        print(f"repeat {f}: {sum(m[r['cell_id']]==(r['value'],r['raw']) for r in rr)} of {len(rr)} cells identical")


def first_round(con, h):
    """Claude's first-round hard sheets against the second round."""
    ht = {x[0]: x[3] for x in h}
    first = [r for r in jl(E + "reads/claude/reads_first_round.jsonl") if r["cell_id"] in ht]
    cl = dict(con.execute("select cell_id, value from rd where reader='claude'").fetchall())
    print("first-round hard sheets:", len(first), "first right", sum(r["value"] == ht[r["cell_id"]] for r in first), "second right", sum(cl.get(r["cell_id"]) == ht[r["cell_id"]] for r in first))


def packet(p, crop, rev, truth):
    """What the reviewer chose in one packet, by kind of item."""
    def f(d):
        return [x.split("\t") for x in open(f"{E}judge/{d}/packet-{p:03d}.tsv", encoding="utf-8").read().splitlines() if x.strip()]

    res = collections.Counter()
    cell = {int(a): crop[b.replace("data/cells/crops/", "")] for a, b in f("packets")}
    cand = {int(a): {x[0]: int(x[2:].replace(",", "")) for x in (b, c_)} for a, b, c_ in f("candidates")}
    for a, ch in f("choice"):
        a, ch = int(a), ch.strip()
        kind = "item" if a in rev else "control"
        res[(kind, "chose truth" if cand[a].get(ch) == truth[cell[a]] else ("chose other" if ch in cand[a] else ch))] += 1
    return res


def mismatch(con, rl, ht):
    """The mismatch review without the private key: the truth is one of the two candidates."""
    truth = dict(con.execute("select cell_id, value from ix").fetchall()) | ht
    crop = {r["crop"]: r["cell_id"] for r in rl}
    rev = {int(r["item"]) for r in csv.DictReader(x for x in open("reports/extraction/mismatch_review.csv", encoding="utf-8") if x[0] != "#")}
    res = collections.Counter()
    for p in range(1, 14):
        res.update(packet(p, crop, rev, truth))
    print("mismatch review:", dict(res))


def main(index):
    """Recompute every published number of the extraction against one answer key."""
    con = load(index)
    gates(con)
    scored = {r: score_reader(con, r) for r in READER}
    population(con, scored)
    agreement(scored)
    vote(con)
    h = hard_cells(con)
    c = [x for x in h if x[8]]
    hard_scores(h)
    h2(c)
    against_published(h)
    columns(con)
    error_types(con, scored, h, c)
    ocr(con)
    overlap(con)
    rl = jl(E + "read_list.jsonl")
    print("read-list crops with the same image as another cell:", len(rl) - len({r["crop_sha256"] for r in rl}))
    speed()
    repeats()
    first_round(con, h)
    mismatch(con, rl, {x[0]: x[3] for x in h})


for path in sys.argv[1:]:
    main(path)
