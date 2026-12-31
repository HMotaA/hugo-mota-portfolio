"""Site data for the board, the map, the manifest and the desk (M8 T-804, B-096): published tables only."""

import json
import sys
from bisect import bisect_right
from pathlib import Path
from typing import Any

import pandas as pd

from src.dataset import DEPT_CODES

BREAKS = [2.0, 3.0, 5.0, 7.0]
NEAR_POINTS = 1.0
DECIMALS = 2
N_ARGS = 2
GAP_MAP = "reports/gap_map.csv"
NAME_TABLE = "data/crosswalk/growth_check.csv"  # the 2002 municipality names as INE writes them
YEAR_TABLE = "reports/emigrantes/emigrantes_departamento_anio.csv"
GAP_LEVEL = 90
CLASSES = {"mas": "more", "menos": "less", "ninguno": "none"}
NAMED_CLASSES = ("more", "less")
MANIFEST_TABLE = "reports/emigrantes/emigrantes_sexo_edad.csv"
SIZE_TABLE = "reports/robustez/sin_reagregar_comparacion.csv"
DESK_INDEX = "agent/recorded/index.json"
DESK_SCORES = "results/agent/sealed.json"
PERIODS = ["2008-2012", "2013-2018", "no_declarado"]
DEV_DEPARTMENTS = 18
SIGNIFICANT = 3
DESK_KEYS = ("refused", "refusal_reason", "closest_honest_answer", "answer_short", "claims", "citations")


def status(share: float, national: float) -> str:
    """Return "above", "near" or "below": within NEAR_POINTS percentage points of the national share is near."""
    if share > national + NEAR_POINTS:
        return "above"
    if share < national - NEAR_POINTS:
        return "below"
    return "near"


def board(gap: pd.DataFrame, names: dict[int, str]) -> dict[str, Any]:
    """Return the national line, the band breaks and one row per department, highest share first.

    Only municipalities with a published y count; a department's households and emigrant households are sums over
    them, its share is 100 * y / n, and its band is 1 plus the number of BREAKS at or below the share.
    """
    pub = gap[gap["y"].notna()]
    nat_y, nat_n = int(pub["y"].sum()), int(pub["n"].sum())
    national = 100 * nat_y / nat_n
    sums = pub.groupby("departamento")[["y", "n"]].sum()
    rows: list[tuple[float, int, dict[str, Any]]] = []
    for dept, r in sums.iterrows():
        share = 100 * float(r["y"]) / float(r["n"])
        rows.append(
            (
                share,
                int(dept),
                {
                    "id": int(dept),
                    "nombre": names[int(dept)],
                    "hogares": int(r["n"]),
                    "hogares_emigrante": int(r["y"]),
                    "porcentaje": round(share, DECIMALS),
                    "estado": status(share, national),
                    "banda": 1 + bisect_right(BREAKS, share),
                },
            )
        )
    rows.sort(key=lambda x: (-x[0], x[1]))
    nacional = {"hogares": nat_n, "hogares_emigrante": nat_y, "porcentaje": round(national, DECIMALS)}
    return {
        "nacional": nacional,
        "cortes": BREAKS,
        "cerca_puntos": NEAR_POINTS,
        "departamentos": [r for _, _, r in rows],
    }


def years(t: pd.DataFrame) -> dict[str, Any]:
    """Return the year labels, each department's counts in that order (None when hidden) and the national sums.

    A national year is None when any department's count for that year is hidden.
    """
    labels = list(dict.fromkeys(t["anio"].astype(str)))
    wide = t.pivot(index="departamento", columns="anio", values="emigrantes")[labels]
    deps = [{"id": int(d), "conteos": [None if pd.isna(v) else int(v) for v in row]} for d, row in wide.iterrows()]
    nacional = [None if wide[a].isna().any() else int(wide[a].sum()) for a in labels]
    return {"anios": labels, "departamentos": deps, "nacional": nacional}


def gap(g: pd.DataFrame, names: dict[int, str]) -> dict[str, Any]:
    """Return each municipality's gap class at GAP_LEVEL (None when its y is suppressed), its test flag and counts.

    Rows sorted by muni_2002; clase is CLASSES[marca] for published rows only, so a suppressed municipality shows no
    class; nombre comes from names for the NAMED_CLASSES only, None otherwise, so this file gives no name for a
    suppressed one; prueba is True for the test-department set; conteos counts more, less, none and hidden (None) rows.
    """
    rows: list[dict[str, Any]] = []
    for r in g.sort_values("muni_2002").itertuples():
        code = int(r.muni_2002)
        clase = None if pd.isna(r.y) else CLASSES[str(r.marca)]
        nombre = names[code] if clase in NAMED_CLASSES else None
        rows.append({"id": code, "nombre": nombre, "clase": clase, "prueba": r.conjunto == "prueba"})
    conteos = {c: sum(1 for x in rows if x["clase"] == c) for c in ("more", "less", "none")}
    conteos["hidden"] = sum(1 for x in rows if x["clase"] is None)
    return {"nivel": GAP_LEVEL, "municipios": rows, "conteos": conteos}


def significant(x: float) -> float:
    """Return x rounded to SIGNIFICANT significant digits: 7.34295 gives 7.34, 0.150707 gives 0.151."""
    return float(f"{x:.{SIGNIFICANT}g}")


def manifest(t: pd.DataFrame, size: pd.DataFrame) -> dict[str, Any]:
    """Return the emigrant groups by sex and age with their PERIODS counts, and the household-size odds ratios.

    grupos keeps the table's row order, a hidden count as None. tamano has one row per distinct "size_b..." term in
    file order: banda is the term without "size_b"; con and sin are [odds ratio, lower, upper] with and without the
    add-back, each rounded by significant().
    """
    grupos = [
        {
            "sexo": str(r["sexo"]),
            "edad": str(r["edad"]),
            "conteos": [None if pd.isna(r[p]) else int(r[p]) for p in PERIODS],
        }
        for _, r in t.iterrows()
    ]
    terms = size[size["termino"].astype(str).str.startswith("size_b")].drop_duplicates("termino")
    tamano = [
        {
            "banda": str(r["termino"]).removeprefix("size_b"),
            "con": [significant(r[c]) for c in ("or_con", "or_con_inf", "or_con_sup")],
            "sin": [significant(r[c]) for c in ("or_sin", "or_sin_inf", "or_sin_sup")],
        }
        for _, r in terms.iterrows()
    ]
    return {"departamentos": DEV_DEPARTMENTS, "periodos": PERIODS, "grupos": grupos, "tamano": tamano}


def desk(root: Path) -> dict[str, Any]:
    """Return the recorded run's note, the bars it missed and its answers in index order.

    barras_fallidas names the metrics of DESK_SCORES whose "pass" is false, in file order. Each answer is the index's
    qid, kind, question and run, its editor's note or None, then the answer file's DESK_KEYS. Raises ValueError when
    an answer file's qid differs from its index entry.
    """
    index = json.loads((root / DESK_INDEX).read_text(encoding="utf-8"))
    answers = []
    for entry in index["answers"]:
        record = json.loads((root / entry["file"]).read_text(encoding="utf-8"))
        if record["qid"] != entry["qid"]:
            raise ValueError(f"answer file {entry['file']} has qid {record['qid']}, index says {entry['qid']}")
        head = {k: entry[k] for k in ("qid", "kind", "question", "run")} | {"nota_editor": entry.get("editor_note")}
        answers.append(head | {k: record[k] for k in DESK_KEYS})
    metrics = json.loads((root / DESK_SCORES).read_text(encoding="utf-8"))["metrics"]
    missed = [name for name, m in metrics.items() if not m["pass"]]
    return {"nota": index["note"], "barras_fallidas": missed, "respuestas": answers}


def write_json(obj: dict[str, Any], path: Path) -> None:
    """Write obj as UTF-8 JSON, one space indent, no NaN, ending with a newline."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False) + "\n", encoding="utf-8")


def main(argv: list[str]) -> int:
    """CLI: project_root out_dir; writes the five site files and prints a summary line.

    The files are tablero.json, anios.json, brecha.json, manifiesto.json and mesa.json.
    """
    if len(argv) != N_ARGS:
        raise ValueError(f"usage: site_export <project_root> <out_dir>; got {len(argv)} arguments")
    root, out = Path(argv[0]), Path(argv[1])
    names = {code: name for name, code in DEPT_CODES.items()}
    gap_map = pd.read_csv(root / GAP_MAP)
    tab = board(gap_map, names)
    yrs = years(pd.read_csv(root / YEAR_TABLE, dtype={"anio": str}))
    write_json(tab, out / "tablero.json")
    write_json(yrs, out / "anios.json")
    muni = pd.read_csv(root / NAME_TABLE, usecols=["code", "name"])
    muni_names = {int(c): str(n) for c, n in zip(muni["code"], muni["name"], strict=True)}
    write_json(gap(gap_map, muni_names), out / "brecha.json")
    write_json(manifest(pd.read_csv(root / MANIFEST_TABLE), pd.read_csv(root / SIZE_TABLE)), out / "manifiesto.json")
    write_json(desk(root), out / "mesa.json")
    counts = {s: sum(1 for r in tab["departamentos"] if r["estado"] == s) for s in ("above", "near", "below")}
    sys.stdout.write(json.dumps({"departamentos": len(tab["departamentos"]), **counts}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
