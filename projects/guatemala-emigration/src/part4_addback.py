"""Part 4 household size without the emigrants added back (T-710, docs/rule-part4-addback.md); aggregates only."""

import json
import sys
from pathlib import Path

import duckdb
import pandas as pd

from src import part4_data as p4
from src import part4_tables as tb
from src import person_years as pyr
from src import rebuild as rb
from src.part4_outputs import coefficients, dev_frame

SIZE_TERMS = ["size_b3-4", "size_b5-6", "size_b7+"]
N_ARGS = 10
COLUMNS = ["termino", "or_con", "or_con_inf", "or_con_sup", "or_sin", "or_sin_inf", "or_sin_sup"]


def build_cells(raw: Path, crosswalk: Path, out: Path) -> dict[str, int]:
    """Write run (a) cells with size and children counted without the add-back to out; return their totals."""
    con = duckdb.connect()
    rb.load(con, raw, crosswalk)
    rb.household_traits(con)
    rb.members_at(con, added_back=False)
    totals = pyr.cells(con)
    pyr.write(con, out)
    con.close()
    return totals


def compare(with_coef: pd.DataFrame, without_coef: pd.DataFrame) -> pd.DataFrame:
    """Size and children odds ratios with (or_con*) and without (or_sin*) the add-back, in with_coef's order."""
    keep = with_coef[with_coef["termino"].str.startswith(("size_b", "kids_b"))]
    a = keep[["termino", "or", "or_inf", "or_sup"]].set_axis(COLUMNS[:4], axis=1)
    b = without_coef[["termino", "or", "or_inf", "or_sup"]].set_axis(["termino", *COLUMNS[4:]], axis=1)
    out = a.merge(b, on="termino", how="left", validate="one_to_one")
    if out[COLUMNS[4:]].isna().any().any():
        raise ValueError("a size or children term is missing from the run without the add-back")
    return out[COLUMNS].reset_index(drop=True)


def size_holds(comparison: pd.DataFrame) -> bool:
    """Return True when every SIZE_TERMS odds ratio without the add-back is above 1 with its lower bound above 1."""
    rows = comparison.set_index("termino")
    missing = [t for t in SIZE_TERMS if t not in rows.index]
    if missing:
        raise ValueError(f"size terms missing: {missing}")
    sel = rows.loc[SIZE_TERMS]
    return bool(((sel["or_sin"] > 1) & (sel["or_sin_inf"] > 1)).all())


def main(argv: list[str]) -> int:
    """CLI: raw crosswalk dataset geo themes test_json main_resumen main_coef workdir out_dir; aggregates only."""
    if len(argv) != N_ARGS:
        raise ValueError("expected 10 arguments")
    raw, crosswalk, dataset_csv, geo_csv, themes_json, test_json, main_resumen, main_coef, workdir, out_dir = argv
    work, out = Path(workdir), Path(out_dir)
    work.mkdir(parents=True, exist_ok=True)
    cells_path = work / "cells_sin.parquet"
    totals = build_cells(Path(raw), Path(crosswalk), cells_path)
    frame = dev_frame(str(cells_path), dataset_csv, geo_csv, themes_json, test_json, p4.CORE, False)
    w = tb.window(frame)
    py_w, ev_w = int(frame["py"][w].sum()), int(frame["ev"][w].sum())
    ref = json.loads(Path(main_resumen).read_text(encoding="utf-8"))
    if (py_w, ev_w) != (ref["persona_anios_ventana"], ref["eventos_ventana"]):
        raise ValueError(
            f"risk set differs from run (a): {(py_w, ev_w)} against "
            f"{(ref['persona_anios_ventana'], ref['eventos_ventana'])}"
        )
    coef, info = coefficients(frame, p4.CORE, work / "coef")
    comparison = compare(pd.read_csv(main_coef), coef)
    out.mkdir(parents=True, exist_ok=True)
    coef.to_csv(out / "sin_reagregar_coeficientes.csv", index=False)
    comparison.to_csv(out / "sin_reagregar_comparacion.csv", index=False)
    summary = {
        **totals,
        "celdas_desarrollo": len(frame),
        "persona_anios_ventana": py_w,
        "eventos_ventana": ev_w,
        "coef_convergio": info["convergio"],
        "tamano_se_sostiene": size_holds(comparison),
    }
    report_text = json.dumps(summary, sort_keys=True, allow_nan=False)
    (out / "sin_reagregar_resumen.json").write_text(report_text + "\n", encoding="utf-8")
    sys.stdout.write(json.dumps(summary, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
