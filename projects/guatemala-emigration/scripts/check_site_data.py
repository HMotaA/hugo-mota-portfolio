"""Judge check for the site data (M8 T-804): schemas, and every number recomputed from the published tables.

Usage: check_site_data.py <project_root> <data_dir>. Exit 0 when all hold, 1 with one FAIL line per problem.
The board must carry nothing beyond published cells: each department total equals the sum of its published municipal
rows in reports/gap_map.csv, recomputed here by a different path (csv module, integer sums) than src/site_export.py.
"""

import csv
import json
import math
import sys
from pathlib import Path
from statistics import NormalDist

import jsonschema

NEAR = 1.0
BREAKS = (2.0, 3.0, 5.0, 7.0)
TOL = 1e-9
N_ARGS = 2


def published_sums(gap_csv: Path) -> dict[int, tuple[int, int]]:
    """Return department -> (emigrant households, households) over rows whose y is not blank."""
    sums: dict[int, tuple[int, int]] = {}
    with gap_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["y"].strip() == "":
                continue
            d = int(row["departamento"])
            y, n = sums.get(d, (0, 0))
            sums[d] = (y + int(float(row["y"])), n + int(row["n"]))
    return sums


def check_board(tab: dict, sums: dict[int, tuple[int, int]]) -> list[str]:
    """Problems in the board against the recomputed sums."""
    out = []
    ny, nn = sum(v[0] for v in sums.values()), sum(v[1] for v in sums.values())
    nat = tab["nacional"]
    if (nat["hogares_emigrante"], nat["hogares"]) != (ny, nn):
        out.append(f"national totals {nat} differ from published sums {ny}/{nn}")
    national = 100 * ny / nn
    if abs(nat["porcentaje"] - round(national, 2)) > TOL:
        out.append(f"national share {nat['porcentaje']} differs from {national:.4f}")
    if sorted(r["id"] for r in tab["departamentos"]) != sorted(sums):
        out.append("department ids differ from the published departments")
    shares = []
    for r in tab["departamentos"]:
        y, n = sums.get(r["id"], (-1, -1))
        if (r["hogares_emigrante"], r["hogares"]) != (y, n):
            out.append(f"department {r['id']}: {r['hogares_emigrante']}/{r['hogares']} differ from published {y}/{n}")
            continue
        share = 100 * y / n
        shares.append(share)
        state = "above" if share > national + NEAR else "below" if share < national - NEAR else "near"
        band = 1 + sum(share >= b for b in BREAKS)
        if r["estado"] != state or r["banda"] != band or abs(r["porcentaje"] - round(share, 2)) > TOL:
            out.append(f"department {r['id']}: status, band or share differ ({state}, {band}, {share:.4f})")
    if shares != sorted(shares, reverse=True):
        out.append("departments are not ordered by share, highest first")
    return out


def check_years(yrs: dict, year_csv: Path) -> list[str]:
    """Problems in the year rail against the published year table."""
    cells: dict[tuple[int, str], int | None] = {}
    with year_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            v = row["emigrantes"].strip()
            cells[(int(row["departamento"]), row["anio"])] = int(v) if v else None
    out = []
    for dep in yrs["departamentos"]:
        for anio, v in zip(yrs["anios"], dep["conteos"], strict=True):
            if cells.get((dep["id"], anio), -1) != v:
                out.append(f"department {dep['id']} year {anio}: {v} differs from the year table")
    for i, anio in enumerate(yrs["anios"]):
        col = [cells[(d["id"], anio)] for d in yrs["departamentos"]]
        want = None if any(v is None for v in col) else sum(v for v in col if v is not None)
        if yrs["nacional"][i] != want:
            out.append(f"national {anio}: {yrs['nacional'][i]} differs from {want}")
    return out


CLASS = {"mas": "more", "menos": "less", "ninguno": "none"}


def check_gap(gap: dict, gap_csv: Path, names_csv: Path) -> list[str]:
    """Problems in the gap map against reports/gap_map.csv: a class where y is shown, a name for more or less."""
    want: dict[int, tuple[str | None, bool]] = {}
    with gap_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hidden = row["y"].strip() == ""
            want[int(row["muni_2002"])] = (None if hidden else CLASS[row["marca"]], row["conjunto"] == "prueba")
    out = []
    got = {m["id"]: (m["clase"], m["prueba"]) for m in gap["municipios"]}
    if sorted(got) != sorted(want):
        out.append("gap map municipalities differ from reports/gap_map.csv")
    out += [f"municipality {k}: {got.get(k)} differs from {v}" for k, v in sorted(want.items()) if got.get(k) != v]
    with names_csv.open(encoding="utf-8") as f:
        official = {int(row["code"]): row["name"] for row in csv.DictReader(f)}
    for m in gap["municipios"]:
        name = official[m["id"]] if want.get(m["id"], (None, False))[0] in ("more", "less") else None
        if m["nombre"] != name:
            out.append(f"municipality {m['id']}: name {m['nombre']} differs from {name}")
    counts = {c: sum(1 for v in want.values() if v[0] == c) for c in ("more", "less", "none")}
    counts["hidden"] = sum(1 for v in want.values() if v[0] is None)
    if gap["conteos"] != counts:
        out.append(f"gap counts {gap['conteos']} differ from {counts}")
    return out


SIZE_REL_TOL = 0.005  # three significant digits are within half a percent of the full value


def check_manifest(man: dict, groups_csv: Path, size_csv: Path) -> list[str]:
    """Problems in the manifest: every group count as published, every odds ratio within rounding of its report."""
    want = []
    with groups_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            counts = [None if row[p].strip() == "" else int(float(row[p])) for p in man["periodos"]]
            want.append({"sexo": row["sexo"], "edad": row["edad"], "conteos": counts})
    out = [] if man["grupos"] == want else [f"manifest groups differ from {groups_csv.name}"]
    full: dict[str, dict[str, list[float]]] = {}
    with size_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["termino"].startswith("size_b"):
                band = row["termino"][len("size_b") :]
                full[band] = {k: [float(row[f"or_{k}{s}"]) for s in ("", "_inf", "_sup")] for k in ("con", "sin")}
    if [t["banda"] for t in man["tamano"]] != list(full):
        out.append(f"manifest size bands {[t['banda'] for t in man['tamano']]} differ from {list(full)}")
    for t in man["tamano"]:
        for k in ("con", "sin"):
            ref = full.get(t["banda"], {}).get(k, [])
            if len(ref) != len(t[k]) or any(
                abs(a - b) > SIZE_REL_TOL * abs(b) for a, b in zip(t[k], ref, strict=False)
            ):
                out.append(f"size band {t['banda']} {k} {t[k]} is not {ref} rounded")
    return out


DESK_FROM_INDEX = ("qid", "kind", "question", "run")
DESK_FROM_FILE = ("refused", "refusal_reason", "closest_honest_answer", "answer_short", "claims", "citations")


def check_desk(desk: dict, root: Path) -> list[str]:
    """Problems in the desk: every answer equal to its recorded file, sources on every answer, reasons on refusals."""
    index = json.loads((root / "agent" / "recorded" / "index.json").read_text(encoding="utf-8"))
    out = [] if desk["nota"] == index["note"] else ["desk note differs from agent/recorded/index.json"]
    metrics = json.loads((root / "results" / "agent" / "sealed.json").read_text(encoding="utf-8"))["metrics"]
    if sorted(desk["barras_fallidas"]) != sorted(k for k in metrics if metrics[k]["pass"] is False):
        out.append("desk missed bars differ from results/agent/sealed.json")
    if [a["qid"] for a in desk["respuestas"]] != [e["qid"] for e in index["answers"]]:
        out.append("desk questions differ from agent/recorded/index.json")
        return out
    for a, e in zip(desk["respuestas"], index["answers"], strict=True):
        rec = json.loads((root / e["file"]).read_text(encoding="utf-8"))
        bad = [k for k in DESK_FROM_INDEX if a[k] != e[k]] + [k for k in DESK_FROM_FILE if a[k] != rec[k]]
        if bad:
            out.append(f"desk answer {a['qid']}: {', '.join(bad)} differ from the recorded run")
        if a["nota_editor"] != e.get("editor_note"):
            out.append(f"desk answer {a['qid']}: its editor's note differs from the index")
        if a["refused"] and not a["refusal_reason"]:
            out.append(f"desk answer {a['qid']} refuses without a reason")
        if not a["refused"] and not a["citations"]:
            out.append(f"desk answer {a['qid']} has no source")
    return out


FINDING_CLAIMS = {
    "dist_frontera_mx_km": "border",
    "Urban__urbana": "urban",
    "emig_previa_1992_2002_pct": "earlier",
    "Education": "education",
}


def _rows(path: Path) -> list[dict[str, str]]:
    """Return the rows of a CSV file, skipping lines that start with '#'."""
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


def _near(a: float, b: float) -> bool:
    """Return True when a is b rounded to three significant digits (within half a percent, or exact at zero)."""
    return abs(a - b) <= SIZE_REL_TOL * abs(b)


def _check_holding(got: list[dict], rep: Path) -> list[str]:
    """Return problems in the stable Part 2 rows: Holm, the spatial z and the budget recomputed with the csv module."""
    out: list[str] = []
    theme = [r for r in _rows(rep / "part2_models.csv") if not r["modelo"].endswith("_directo")]
    p = [2 * NormalDist().cdf(-abs(float(r["estimado"]) / float(r["ee"]))) for r in theme]
    ps = sorted(p)
    holm_sorted = [min(1.0, max((len(ps) - j) * ps[j] for j in range(i + 1))) for i in range(len(ps))]
    holm = [holm_sorted[ps.index(x)] for x in p]
    spatial, knn5 = (
        {
            (r["modelo"], r["termino"]): float(r["estimado"]) / float(r["ee"])
            for r in _rows(rep / folder / "sensibilidad_espacial.csv")
        }
        for folder in ("espacial", "espacial_knn5")
    )
    claims = {r["claim"]: [int(r["holds"]), int(r["of"])] for r in _rows(rep / "budget" / "claims.csv")}
    want = sorted(
        (
            {
                "termino": r["termino"],
                "ic": [float(r["ic_inf"]), float(r["ic_sup"])],
                "estimado": float(r["estimado"]),
                "holm": h,
                "z": spatial[(r["modelo"], r["termino"])],
                "z5": knn5[(r["modelo"], r["termino"])],
                "lecturas": claims[FINDING_CLAIMS[r["termino"]]],
            }
            for r, h in zip(theme, holm, strict=True)
            if r["estable"] == "True"
        ),
        key=lambda x: x["holm"],
    )
    if [g["termino"] for g in got] != [w["termino"] for w in want]:
        return [f"findings: stable rows {[g['termino'] for g in got]} are not {[w['termino'] for w in want]}"]
    for g, w in zip(got, want, strict=True):
        pairs = [
            (g["estimado"], w["estimado"]),
            (g["holm"], w["holm"]),
            (g["z_espacial"], w["z"]),
            (g["z_espacial_knn5"], w["z5"]),
            (g["razon_odds"], math.exp(w["estimado"])),
            *zip(g["razon_odds_ic"], [math.exp(x) for x in w["ic"]], strict=True),
            *zip(g["ic"], w["ic"], strict=True),
        ]
        if not all(_near(a, b) for a, b in pairs) or g["lecturas"] != w["lecturas"]:
            out.append(f"findings: {g['termino']} is not its report rounded")
    return out


def _check_added(hz: dict, rep: Path) -> list[str]:
    """Return problems in the figures added after the final review: type ratio, detectable gain, Part 4's urban Holm."""
    out: list[str] = []
    ratio = json.loads((rep / "tipos_municipios" / "razon.json").read_text(encoding="utf-8"))
    want = {
        "valor": ratio["razon"],
        "ic": ratio["ic"],
        "departamentos": [ratio["tipo_2_mayor"], ratio["departamentos_con_ambos"]],
    }
    if hz["tipos"]["razon"] != want:
        out.append("findings: the type ratio is not its report")
    mde = [m["mde"] for m in json.loads((rep / "prediccion" / "mde.json").read_text("utf-8"))["modelos"].values()]
    if [f"{x:.2f}" for x in hz["prediccion"]["detecta"]] != [f"{min(mde):.2f}", f"{max(mde):.2f}"]:
        out.append("findings: the detectable gain is not its report")
    rows = _rows(rep.parent / "docs" / "checks" / "part4-variance" / "coeficientes_modelo.csv")[-12:]
    p = {r["termino"]: 2 * NormalDist().cdf(-abs(float(r["estimado"]) / float(r["ee"]))) for r in rows}
    ps = sorted(p.values())
    k = ps.index(p["Urban__urbana"])
    if not _near(hz["parte4"]["urbana_holm"], min(1.0, max((len(ps) - j) * ps[j] for j in range(k + 1)))):
        out.append("findings: Part 4's urban share is not its report")
    return out


def check_findings(hz: dict, root: Path) -> list[str]:
    """Problems in the short findings, recomputed from the report files by another path than src/site_findings.py."""
    rep = root / "reports"
    out = _check_holding(hz["se_sostiene"], rep) + _check_added(hz, rep)
    dev = sorted(
        (r for r in _rows(rep / "tipos_municipios" / "cuotas.csv") if r["muestra"] == "desarrollo"),
        key=lambda r: int(r["tipo"]),
    )
    for g, r in zip(hz["tipos"]["grupos"], dev, strict=False):
        if g["municipios"] != int(r["municipios"]) or not all(
            _near(a, float(r[k]))
            for a, k in zip([g["cuota"], *g["ic"]], ["cuota_2018", "ic_inf", "ic_sup"], strict=True)
        ):
            out.append(f"findings: type {g['tipo']} is not its report rounded")
    if len(hz["tipos"]["grupos"]) != len(dev) or hz["tipos"]["municipios"] != sum(int(r["municipios"]) for r in dev):
        out.append("findings: types do not cover the development municipalities")
    pred = _rows(rep / "prediccion" / "comparacion.csv")
    best = max(pred, key=lambda r: float(r["mejora_vs_b"]))
    pr = hz["prediccion"]
    if (
        pr["mejor"] != best["modelo"]
        or not _near(pr["mejora"], float(best["mejora_vs_b"]))
        or pr["supera"] != any(r["supera_b"] == "True" for r in pred)
    ):
        out.append("findings: prediction is not its report")
    p4 = json.loads((rep / "probabilidades" / "resumen.json").read_text(encoding="utf-8"))
    if [hz["parte4"]["eventos"], hz["parte4"]["persona_anios"]] != [p4["eventos_ventana"], p4["persona_anios_ventana"]]:
        out.append("findings: Part 4 counts are not its report")
    rem = json.loads((rep / "remesas" / "resumen.json").read_text(encoding="utf-8"))
    if any(hz["remesas"][k] != rem[k] for k in hz["remesas"]):
        out.append("findings: remittances are not their report")
    scores = {r["reader"]: r for r in _rows(rep / "extraction" / "scores.csv")}
    for g in hz["lectores"]:
        r = scores[g["lector"]]
        if [g["celdas"], g["errores"]] != [int(r["rep_eligible"]), int(r["rep_wrong"])] or not _near(
            g["superior"], float(r["rep_upper"])
        ):
            out.append(f"findings: reader {g['lector']} is not its report")
    return out


def main(argv: list[str]) -> int:
    """CLI entry point."""
    if len(argv) != N_ARGS:
        sys.stderr.write("usage: check_site_data.py <project_root> <data_dir>\n")
        return 2
    root, data = Path(argv[0]), Path(argv[1])
    problems = []
    loaded = {}
    for name in ("tablero", "anios", "brecha", "manifiesto", "mesa", "hallazgos"):
        obj = json.loads((data / f"{name}.json").read_text(encoding="utf-8"))
        schema = json.loads((root / "site" / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))
        problems += [f"{name}: {e.message}" for e in jsonschema.Draft202012Validator(schema).iter_errors(obj)]
        loaded[name] = obj
    if not problems:
        problems += check_board(loaded["tablero"], published_sums(root / "reports" / "gap_map.csv"))
        problems += check_years(loaded["anios"], root / "reports" / "emigrantes" / "emigrantes_departamento_anio.csv")
        names_csv = root / "data" / "crosswalk" / "growth_check.csv"
        problems += check_gap(loaded["brecha"], root / "reports" / "gap_map.csv", names_csv)
        problems += check_manifest(
            loaded["manifiesto"],
            root / "reports" / "emigrantes" / "emigrantes_sexo_edad.csv",
            root / "reports" / "robustez" / "sin_reagregar_comparacion.csv",
        )
        problems += check_desk(loaded["mesa"], root)
        problems += check_findings(loaded["hallazgos"], root)
    for p in problems:
        sys.stdout.write(f"FAIL  {p}\n")
    sys.stdout.write(f"{'PASS' if not problems else 'FAIL'}  site data, {len(problems)} problem(s)\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
