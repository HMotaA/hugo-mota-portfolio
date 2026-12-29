"""What the built site should show, recomputed from the report files with DuckDB: another path than src/site_export.py.

Usage, from the project root: .venv/bin/python site/audit/truth.py truth.json
"""

import csv
import json
import math
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DB = duckdb.connect()
BREAKS = (2, 3, 5, 7)
LEVEL, Z = 0.05, 1.96


def rows(sql: str, *files: str) -> list[tuple]:
    """Run a query; {0}, {1} stand for report files, read as CSV."""
    return DB.execute(sql.format(*(f"read_csv('{ROOT / f}', header=true)" for f in files))).fetchall()


def doc(name: str) -> dict:
    """Return a JSON report."""
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def digits(x: float) -> float:
    """Return x with three significant digits, by decimal exponent."""
    return round(x, 2 - math.floor(math.log10(abs(x))))


def board() -> dict:
    """Return the board: sums over the municipalities whose count is shown."""
    names = dict(rows("select code // 100, any_value(dep) from {0} group by 1", "data/crosswalk/growth_check.csv"))
    got = rows(
        "select departamento, sum(y)::int, sum(n)::int from {0} where y is not null group by 1", "reports/gap_map.csv"
    )
    y, n = sum(r[1] for r in got), sum(r[2] for r in got)
    national = 100 * y / n
    out = []
    for dep, a, b in sorted(got, key=lambda r: -r[1] / r[2]):
        share = 100 * a / b
        state = "Near" if abs(share - national) <= 1 else ("Above" if share > national else "Below")
        band = 1 + sum(share >= cut for cut in BREAKS)
        out.append({"id": dep, "name": names[dep], "share": f"{share:.2f}", "y": a, "state": state, "band": band})
    return {"national": f"{national:.2f}", "rows": out}


def gaps() -> dict:
    """Return each municipality's class on the gap map, by the sign of its 90% interval."""
    got = rows(
        "select g.muni_2002, c.name, c.dep, g.y is null, g.brecha_lo > 0, g.brecha_hi < 0, g.conjunto = 'prueba'"
        " from {0} g join {1} c on c.code = g.muni_2002",
        "reports/gap_map.csv",
        "data/crosswalk/growth_check.csv",
    )
    out = {}
    for code, name, dep, hidden, above, below, test in got:
        kind = "hidden" if hidden else "more" if above else "less" if below else "none"
        out[str(code)] = {"class": kind, "name": name, "dep": dep, "test": test}
    return out


def years() -> dict:
    """Return people by department and year of leaving, then the year's total."""
    got = rows(
        "select departamento, anio::varchar, emigrantes from {0}", "reports/emigrantes/emigrantes_departamento_anio.csv"
    )
    cells: dict[str, dict[str, int | None]] = {}
    for dep, year, count in got:
        cells.setdefault(year, {})[str(dep)] = None if count is None else int(count)
    total = {k: None if None in v.values() else sum(c for c in v.values() if c is not None) for k, v in cells.items()}
    return {"cells": cells, "total": total}


def people() -> dict:
    """Return the groups by sex and age, and the size odds ratios."""
    groups = rows(
        'select sexo, edad, "2008-2012", "2013-2018", no_declarado from {0}',
        "reports/emigrantes/emigrantes_sexo_edad.csv",
    )
    size = rows("select * from {0} where termino like 'size_b%'", "reports/robustez/sin_reagregar_comparacion.csv")
    return {"groups": groups, "size": [[r[0], *(digits(x) for x in r[1:])] for r in size]}


def types() -> dict:
    """Return shares by type from the municipalities, not from the published shares."""
    got = rows(
        "select tipo, count(*), sum(hogares_emig_2008_2018) / sum(hogares) from {0} join {1} using (muni_2002)"
        " group by 1 order by 1",
        "reports/tipos_municipios/asignacion.csv",
        "data/derived/dataset_dev.csv",
    )
    return {str(t): [n, f"{100 * digits(s):.2f}%"] for t, n, s in got}


def conditions() -> list:
    """Return the four associations: odds ratios, Holm by its definition, and the spatial z on both graphs."""
    got = rows(
        "select modelo, termino, estimado, ee, ic_inf, ic_sup, estable from {0} where modelo not like '%_directo'",
        "reports/part2_models.csv",
    )
    p = {r[1]: 2 * (1 - 0.5 * (1 + math.erf(abs(r[2] / r[3]) / math.sqrt(2)))) for r in got}
    order, worst, holm = sorted(p, key=lambda k: p[k]), 0.0, {}
    for i, k in enumerate(order):
        worst = max(worst, min(1.0, (len(order) - i) * p[k]))
        holm[k] = worst
    out = []
    for model, term, est, _, low, high, stable in got:
        if not stable:
            continue
        z = [
            abs(rows(f"select estimado / ee from {{0}} where modelo = '{model}' and termino = '{term}'", f)[0][0])
            for f in ("reports/espacial/sensibilidad_espacial.csv", "reports/espacial_knn5/sensibilidad_espacial.csv")
        ]
        held = sum(x >= Z for x in z)
        out.append(
            {
                "term": term,
                "odds": [digits(math.exp(x)) for x in (est, low, high)],
                "holm": "holds" if holm[term] < LEVEL else "does not hold",
                "spatial": ("loses its signal", "holds one way of the two", "holds")[held],
            }
        )
    return sorted(out, key=lambda r: holm[r["term"]])


def desk() -> list:
    """Return, for each desk ticket with figures, the figures its answer must hold; empty for the others."""
    gap = "reports/gap_map.csv"
    comapa, blanco = (
        rows("select y, n, round(100 * y / n, 2) from {0} where muni_2002 = " + c, gap)[0] for c in ("2211", "1228")
    )
    amates = rows("select observado, predicho, brecha, brecha_lo, brecha_hi from {0} where muni_2002 = 1805", gap)[0]
    rosa = rows("select si, hogares_base from {0} where muni_2002 = 614", "reports/remesas/remesas_municipio.csv")[0]
    women = rows(
        "select sum(\"2013-2018\")::int from {0} where sexo = 'mujer'", "reports/emigrantes/emigrantes_sexo_edad.csv"
    )
    printed = "select valor::int from {0} where municipio_ocr = '%s' and variable = '%s'"
    scan = "data/ine2002/censo2002_municipios_formato_largo.csv"
    own, manual = (
        rows(printed % w, scan)[0][0]
        for w in (("Sibinal", "en_propiedad"), ("Santa Cruz Verapaz", "o09_no_calificados"))
    )
    return [
        [f"{comapa[2]:.2f}", f"{comapa[0]:.0f}", f"{comapa[1]:,}"],
        [f"{x:.2f}" for x in amates],
        [f"{100 * rosa[0] / rosa[1]:.2f}%", f"{rosa[0]:,}", f"{rosa[1]:,}"],
        [f"{women[0][0]:,}"],
        [f"{blanco[2]:.2f}%", f"{blanco[0]:.0f}", f"{blanco[1]:,}"],
        [str(own)],
        [str(manual)],
        *([[]] * 5),
    ]


def rest() -> dict:
    """Return the numbers of the prediction, the people, the remittances and the readers."""
    best = rows(
        "select modelo, mejora_vs_b, ic_inf, ic_sup from {0} order by mejora_vs_b desc limit 1",
        "reports/prediccion/comparacion.csv",
    )[0]
    least = [m["mde"] for m in doc("reports/prediccion/mde.json")["modelos"].values()]
    events, base = rows(
        "select sum(eventos)::bigint, sum(persona_anios)::bigint from {0}", "reports/probabilidades/cruce_1.csv"
    )[0]
    si, shown = rows(
        "select sum(si)::int, count(*) filter (mostrado) from {0}", "reports/remesas/remesas_municipio.csv"
    )[0]
    money = doc("reports/remesas/resumen.json")
    lines = (
        (ROOT / "reports/extraction/scores.csv").read_text(encoding="utf-8").splitlines()[1:]
    )  # the first names the rule
    readers = [r for r in csv.DictReader(lines) if r["reader"] in ("qwen", "claude_blind")]
    counted = [(r["reader"], int(r["rep_eligible"]), int(r["rep_wrong"]), float(r["rep_upper"])) for r in readers]
    return {
        "best": best,
        "detect": [f"{min(least):.2f}", f"{max(least):.2f}"],
        "part4": [events, base, f"{100 * events / base:.2f}%"],
        "money": [money["hogares_si"], money["hogares_si"] + money["hogares_no"], shown, si],
        "readers": [[r, n, w, f"{100 * w / n:.2f}%", f"{100 * u:.2f}%"] for r, n, w, u in counted],
    }


if __name__ == "__main__":
    parts = (board, gaps, years, people, types, conditions, desk, rest)
    Path(sys.argv[1]).write_text(
        json.dumps({f.__name__: f() for f in parts}, ensure_ascii=False, indent=1), encoding="utf-8"
    )
