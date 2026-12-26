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


def _board_row(r: dict, y: int, n: int, national: float) -> list[str]:
    """Return the problems of one department whose counts are as published: its status, band and share."""
    share = 100 * y / n
    state = "above" if share > national + NEAR else "below" if share < national - NEAR else "near"
    band = 1 + sum(share >= b for b in BREAKS)
    if r["estado"] != state or r["banda"] != band or abs(r["porcentaje"] - round(share, 2)) > TOL:
        return [f"department {r['id']}: status, band or share differ ({state}, {band}, {share:.4f})"]
    return []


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
        shares.append(100 * y / n)
        out += _board_row(r, y, n, national)
    if shares != sorted(shares, reverse=True):
        out.append("departments are not ordered by share, highest first")
    return out


def year_cells(year_csv: Path) -> dict[tuple[int, str], int | None]:
    """Return (department, year) -> the published count, None where it is hidden."""
    cells: dict[tuple[int, str], int | None] = {}
    with year_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            v = row["emigrantes"].strip()
            cells[(int(row["departamento"]), row["anio"])] = int(v) if v else None
    return cells


def _national(cells: dict[tuple[int, str], int | None], anio: str) -> int | None:
    """Return a year's sum over the departments, or None when one of them is hidden."""
    col = [v for (_, year), v in cells.items() if year == anio]
    return None if None in col else sum(v for v in col if v is not None)


def check_years(yrs: dict, year_csv: Path) -> list[str]:
    """Problems in the year rail against the published year table."""
    cells = year_cells(year_csv)
    shown = [(d["id"], anio) for d in yrs["departamentos"] for anio in yrs["anios"]]
    if sorted(shown) != sorted(cells):
        return [f"years: the {len(shown)} department-years shown are not the {len(cells)} published"]
    counts = [v for d in yrs["departamentos"] for v in d["conteos"]]
    out = [
        f"department {dep} year {anio}: {v} differs from the year table"
        for (dep, anio), v in zip(shown, counts, strict=True)
        if cells[dep, anio] != v
    ]
    for anio, v in zip(yrs["anios"], yrs["nacional"], strict=True):
        want = _national(cells, anio)
        if v != want:
            out.append(f"national {anio}: {v} differs from {want}")
    return out


CLASS = {"mas": "more", "menos": "less", "ninguno": "none"}


def gap_classes(gap_csv: Path) -> dict[int, tuple[str | None, bool]]:
    """Return municipality -> (its class, None where y is hidden; whether it is in a test department)."""
    want: dict[int, tuple[str | None, bool]] = {}
    with gap_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hidden = row["y"].strip() == ""
            want[int(row["muni_2002"])] = (None if hidden else CLASS[row["marca"]], row["conjunto"] == "prueba")
    return want


def _gap_names(gap: dict, want: dict[int, tuple[str | None, bool]], names_csv: Path) -> list[str]:
    """Return the municipalities whose name is not the official one, or is shown without a class more or less."""
    with names_csv.open(encoding="utf-8") as f:
        official = {int(row["code"]): row["name"] for row in csv.DictReader(f)}
    out = []
    for m in gap["municipios"]:
        name = official[m["id"]] if want.get(m["id"], (None, False))[0] in ("more", "less") else None
        if m["nombre"] != name:
            out.append(f"municipality {m['id']}: name {m['nombre']} differs from {name}")
    return out


def check_gap(gap: dict, gap_csv: Path, names_csv: Path) -> list[str]:
    """Problems in the gap map against reports/gap_map.csv: a class where y is shown, a name for more or less."""
    want = gap_classes(gap_csv)
    out = []
    got = {m["id"]: (m["clase"], m["prueba"]) for m in gap["municipios"]}
    if sorted(got) != sorted(want):
        out.append("gap map municipalities differ from reports/gap_map.csv")
    out += [f"municipality {k}: {got.get(k)} differs from {v}" for k, v in sorted(want.items()) if got.get(k) != v]
    out += _gap_names(gap, want, names_csv)
    classes = [clase or "hidden" for clase, _ in want.values()]
    counts = {c: classes.count(c) for c in ("more", "less", "none", "hidden")}
    if gap["conteos"] != counts:
        out.append(f"gap counts {gap['conteos']} differ from {counts}")
    return out


READERS_SHOWN = ("qwen", "claude_blind")
PART4_THEMES = 12  # the theme shares are the last rows of Part 4's coefficient table
SIZE_REL_TOL = 0.005  # three significant digits are within half a percent of the full value


def _manifest_groups(man: dict, groups_csv: Path) -> list[str]:
    """Return a problem when the group counts are not the published ones."""
    want = []
    with groups_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            counts = [None if row[p].strip() == "" else int(float(row[p])) for p in man["periodos"]]
            want.append({"sexo": row["sexo"], "edad": row["edad"], "conteos": counts})
    return [] if man["grupos"] == want else [f"manifest groups differ from {groups_csv.name}"]


def _size_ratios(size_csv: Path) -> dict[str, dict[str, list[float]]]:
    """Return household size band -> its odds ratio and interval, with ("con") and without ("sin") the add-back."""
    full: dict[str, dict[str, list[float]]] = {}
    with size_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["termino"].startswith("size_b"):
                band = row["termino"][len("size_b") :]
                full[band] = {k: [float(row[f"or_{k}{s}"]) for s in ("", "_inf", "_sup")] for k in ("con", "sin")}
    return full


def _is_rounded(got: list[float], ref: list[float]) -> bool:
    """Return True when every number is its reference within three significant digits."""
    return len(ref) == len(got) and all(_near(a, b) for a, b in zip(got, ref, strict=True))


def check_manifest(man: dict, groups_csv: Path, size_csv: Path) -> list[str]:
    """Problems in the manifest: every group count as published, every odds ratio within rounding of its report."""
    out = _manifest_groups(man, groups_csv)
    full = _size_ratios(size_csv)
    if [t["banda"] for t in man["tamano"]] != list(full):
        out.append(f"manifest size bands {[t['banda'] for t in man['tamano']]} differ from {list(full)}")
    for t in man["tamano"]:
        for k in ("con", "sin"):
            ref = full.get(t["banda"], {}).get(k, [])
            if not _is_rounded(t[k], ref):
                out.append(f"size band {t['banda']} {k} {t[k]} is not {ref} rounded")
    return out


DESK_FROM_INDEX = ("qid", "kind", "question", "run")
DESK_FROM_FILE = ("refused", "refusal_reason", "closest_honest_answer", "answer_short", "claims", "citations")


def _desk_reasons(a: dict) -> list[str]:
    """Return a problem when a refusal has no reason, or an answer no source."""
    if a["refused"]:
        return [] if a["refusal_reason"] else [f"desk answer {a['qid']} refuses without a reason"]
    return [] if a["citations"] else [f"desk answer {a['qid']} has no source"]


def _desk_answer(a: dict, e: dict, rec: dict) -> list[str]:
    """Return the problems of one answer against its index entry and its recorded file."""
    bad = [k for k in DESK_FROM_INDEX if a[k] != e[k]] + [k for k in DESK_FROM_FILE if a[k] != rec[k]]
    out = [f"desk answer {a['qid']}: {', '.join(bad)} differ from the recorded run"] if bad else []
    if a["nota_editor"] != e.get("editor_note"):
        out.append(f"desk answer {a['qid']}: its editor's note differs from the index")
    return out + _desk_reasons(a)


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
        out += _desk_answer(a, e, json.loads((root / e["file"]).read_text(encoding="utf-8")))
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


def _p_value(r: dict[str, str]) -> float:
    """Return the two-sided normal p value of a coefficient row."""
    return 2 * NormalDist().cdf(-abs(float(r["estimado"]) / float(r["ee"])))


def _holm(p: list[float]) -> list[float]:
    """Return the Holm-adjusted p values, in the order given."""
    ps = sorted(p)
    steps = [min(1.0, max((len(ps) - j) * ps[j] for j in range(i + 1))) for i in range(len(ps))]
    return [steps[ps.index(x)] for x in p]


def _stable_rows(rep: Path) -> list[dict]:
    """Return the stable Part 2 rows as the reports give them, by Holm p: estimate, both spatial z and the budget."""
    theme = [r for r in _rows(rep / "part2_models.csv") if not r["modelo"].endswith("_directo")]
    holm = _holm([_p_value(r) for r in theme])
    spatial, knn5 = (
        {
            (r["modelo"], r["termino"]): float(r["estimado"]) / float(r["ee"])
            for r in _rows(rep / folder / "sensibilidad_espacial.csv")
        }
        for folder in ("espacial", "espacial_knn5")
    )
    claims = {r["claim"]: [int(r["holds"]), int(r["of"])] for r in _rows(rep / "budget" / "claims.csv")}
    return sorted(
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


def _is_stable_row(g: dict, w: dict) -> bool:
    """Return True when the shown row is the reports' row, every number rounded."""
    pairs = [
        (g["estimado"], w["estimado"]),
        (g["holm"], w["holm"]),
        (g["z_espacial"], w["z"]),
        (g["z_espacial_knn5"], w["z5"]),
        (g["razon_odds"], math.exp(w["estimado"])),
        *zip(g["razon_odds_ic"], [math.exp(x) for x in w["ic"]], strict=True),
        *zip(g["ic"], w["ic"], strict=True),
    ]
    return all(_near(a, b) for a, b in pairs) and g["lecturas"] == w["lecturas"]


def _check_holding(got: list[dict], rep: Path) -> list[str]:
    """Return problems in the stable Part 2 rows: Holm, the spatial z and the budget recomputed with the csv module."""
    want = _stable_rows(rep)
    if [g["termino"] for g in got] != [w["termino"] for w in want]:
        return [f"findings: stable rows {[g['termino'] for g in got]} are not {[w['termino'] for w in want]}"]
    pairs = zip(got, want, strict=True)
    return [f"findings: {g['termino']} is not its report rounded" for g, w in pairs if not _is_stable_row(g, w)]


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
    rows = _rows(rep.parent / "docs" / "checks" / "part4-variance" / "coeficientes_modelo.csv")[-PART4_THEMES:]
    holm = dict(zip([r["termino"] for r in rows], _holm([_p_value(r) for r in rows]), strict=True))
    if not _near(hz["parte4"]["urbana_holm"], holm["Urban__urbana"]):
        out.append("findings: Part 4's urban share is not its report")
    return out


def _check_types(hz: dict, rep: Path) -> list[str]:
    """Return problems in the municipality types: each group's share as reported, all development ones covered."""
    out = []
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
    return out + _check_type_inputs(hz["tipos"], rep / "tipos_municipios")


def _same_profiles(shown: list[dict], one: dict[str, str], two: dict[str, str]) -> bool:
    """Return True when the inputs shown are the largest differences between the two profiles, both values rounded."""
    names = sorted((k for k in one if k != "tipo"), key=lambda k: -abs(float(two[k]) - float(one[k])))
    if [d["entrada"] for d in shown] != names[: len(shown)]:
        return False
    return all(_is_rounded([d["tipo_1"], d["tipo_2"]], [float(p[d["entrada"]]) for p in (one, two)]) for d in shown)


def _check_type_inputs(tipos: dict, folder: Path) -> list[str]:
    """Return problems in k, the stability flag and the inputs shown as the types' largest differences."""
    out = []
    summary = json.loads((folder / "resumen.json").read_text(encoding="utf-8"))
    if [tipos["k"], tipos["estable"]] != [summary["k"], summary["estable"]]:
        out.append("findings: the number of types or their stability is not its report")
    one, two = (next(r for r in _rows(folder / "perfiles.csv") if r["tipo"] == t) for t in ("1", "2"))
    if not _same_profiles(tipos["diferencias"], one, two):
        out.append("findings: the inputs that differ between types are not their report")
    return out


def _check_prediction(pr: dict, rep: Path) -> list[str]:
    """Return a problem when the prediction card is not the comparison table's best model."""
    pred = _rows(rep / "prediccion" / "comparacion.csv")
    best = max(pred, key=lambda r: float(r["mejora_vs_b"]))
    if (
        pr["mejor"] != best["modelo"]
        or pr["modelos"] != len(pred)
        or not _is_rounded([pr["mejora"], *pr["ic"]], [float(best[k]) for k in ("mejora_vs_b", "ic_inf", "ic_sup")])
        or pr["supera"] != any(r["supera_b"] == "True" for r in pred)
    ):
        return ["findings: prediction is not its report"]
    return []


def _check_counts(hz: dict, rep: Path) -> list[str]:
    """Return problems in Part 4's counts and the remittance figures."""
    out = []
    p4 = json.loads((rep / "probabilidades" / "resumen.json").read_text(encoding="utf-8"))
    shown = [hz["parte4"][k] for k in ("eventos", "persona_anios", "ganador")]
    if shown != [p4[k] for k in ("eventos_ventana", "persona_anios_ventana", "ganador")]:
        out.append("findings: Part 4 counts are not its report")
    rem = json.loads((rep / "remesas" / "resumen.json").read_text(encoding="utf-8"))
    if any(hz["remesas"][k] != rem[k] for k in hz["remesas"]):
        out.append("findings: remittances are not their report")
    return out


def _check_readers(hz: dict, rep: Path) -> list[str]:
    """Return problems in the reader scores: both readers, in order, each as reported."""
    names = [g["lector"] for g in hz["lectores"]]
    out = [] if names == list(READERS_SHOWN) else [f"findings: readers {names} are not {list(READERS_SHOWN)}"]
    scores = {r["reader"]: r for r in _rows(rep / "extraction" / "scores.csv")}
    for g in hz["lectores"]:
        r = scores[g["lector"]]
        if [g["celdas"], g["errores"]] != [int(r["rep_eligible"]), int(r["rep_wrong"])] or not _near(
            g["superior"], float(r["rep_upper"])
        ):
            out.append(f"findings: reader {g['lector']} is not its report")
    return out


def check_findings(hz: dict, root: Path) -> list[str]:
    """Problems in the short findings, recomputed from the report files by another path than src/site_findings.py."""
    rep = root / "reports"
    out = _check_holding(hz["se_sostiene"], rep) + _check_added(hz, rep) + _check_types(hz, rep)
    return out + _check_prediction(hz["prediccion"], rep) + _check_counts(hz, rep) + _check_readers(hz, rep)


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
