"""Hide the 2018 emigrants of municipalities under the suppression limits in published reports (D-35, D-40, D-43).

Rerun after any pipeline step rewrites one of these files: `python scripts/mask_municipal.py`. Five steps, each
idempotent:
1. the listed cells of rows under the limits are emptied; every other byte, line endings included, is kept;
2. each department's model errors are taken over the municipalities whose count is shown (`municipios` counts them);
3. the test calibration slopes and coverages are taken over the 63 municipalities whose count is shown, because
   either one over all 65 gives the 2 hidden counts away; the pre-registered verdicts over all 65 are kept, except
   those in `WITHHELD_VERDICTS`;
4. figures taken over all municipalities, hidden ones included, are rounded, so that subtracting the shown rows does
   not give a hidden count back (`tests/test_suppression_attack.py` runs that attack); the test intervals of the shares
   by type more so, because their resampling can be replayed from its public seed;
5. the gap map's 95% flag is counted over the development municipalities only.
"""

import csv
import io
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.compare import scores
from tests.test_municipal_suppression import MASKED, MIN_EMIGRANT_HOUSEHOLDS, MIN_HOUSEHOLDS

MODELS = ["a", "b", "c", "d", "e", "e_lineal"]
ERROR_FOLDERS = ["reports/prediccion", "reports/prueba"]
WITHHELD_VERDICTS = ["d"]  # its pass or fail narrows a hidden count
EFFECTS = "reports/residuos/efectos.csv"
SCORES = {"mae_municipio": 2, "mae_hogar": 2, "pendiente": 2, "cobertura_90": 3}
TEST_SCORES = SCORES | {"mae_hogar": 1}  # at 2 decimals it narrows a hidden count
GAINS = {"mejora_vs_b": 2, "ic_inf": 2, "ic_sup": 2}
TEST_SHARE_PLACES = 3
SHARES = {"cuota_2018": 4, "ic_inf": 4, "ic_sup": 4}
ROUNDED = {
    "reports/prediccion/puntajes.csv": SCORES,
    "reports/prueba/puntajes.csv": TEST_SCORES,
    "reports/budget/refits/0/puntajes.csv": SCORES,
    "reports/semillas/gp_puntajes.csv": SCORES | GAINS,
    "reports/prediccion/comparacion.csv": GAINS,
    "reports/budget/refits/0/comparacion.csv": GAINS,
    "reports/prediccion/posthoc_d_mae.csv": SCORES | GAINS,
    "reports/tipos_municipios/cuotas.csv": SHARES,
    "reports/tipos_municipios/full_cov_cuotas.csv": SHARES,
}
ROUNDED_JSON = {
    "reports/prueba/sanidad.json": (2, {"mae_prueba", "peor_desarrollo", "mejora_vs_b"}),
    "reports/prediccion/mde.json": (2, {"ganancia_observada"}),
    "reports/tipos_municipios/full_cov_resumen.json": (4, {"cuota_2018", "ic_inf", "ic_sup"}),
}


def under_limits(row: dict[str, str]) -> bool:
    """Return True when a row's emigrant measure must be hidden."""
    if row["y"] == "":
        return True
    return int(float(row["n"])) < MIN_HOUSEHOLDS or int(float(row["y"])) < MIN_EMIGRANT_HOUSEHOLDS


def mask_file(path: str, columns: list[str]) -> int:
    """Empty `columns` in rows under the limits; return how many rows were hidden."""
    raw = Path(path).read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(eol)
    trailing = lines[-1] == ""
    body = lines[:-1] if trailing else lines
    header = next(csv.reader([body[0]]))
    idx = [header.index(c) for c in columns]
    hidden = 0
    out = [body[0]]
    for line in body[1:]:
        cells = next(csv.reader([line]))
        new_line = line
        if under_limits(dict(zip(header, cells, strict=True))):
            hidden += 1
            for i in idx:
                cells[i] = ""
            buf = io.StringIO()
            csv.writer(buf, lineterminator="").writerow(cells)
            new_line = buf.getvalue()
        out.append(new_line)
    Path(path).write_bytes((eol.join(out) + (eol if trailing else "")).encode("utf-8"))
    return hidden


def shown_errors(folder: str) -> None:
    """Rewrite the folder's department errors as means over the municipalities whose count is shown, to 2 decimals."""
    p = pd.read_csv(f"{folder}/predicciones.csv").dropna(subset=["y"])
    p["error"] = 100 * (p["pred"] - p["y"] / p["n"]).abs()
    out = p.pivot_table(index="departamento", columns="modelo", values="error", aggfunc="mean")[MODELS].round(2)
    out.insert(0, "municipios", p[p["modelo"] == MODELS[0]].groupby("departamento").size())
    out.rename_axis(columns=None).reset_index().to_csv(f"{folder}/errores_departamento.csv", index=False)


def shown_calibration(folder: str) -> None:
    """Take the slope and coverage of each model over the shown municipalities; empty the withheld verdicts."""
    shown = scores(pd.read_csv(f"{folder}/predicciones.csv").dropna(subset=["y"])).set_index("modelo")
    t = pd.read_csv(f"{folder}/puntajes.csv", dtype=str, keep_default_na=False)
    for col in ("pendiente", "cobertura_90"):
        t[col] = [repr(float(shown.loc[m, col])) for m in t["modelo"]]
    t.loc[t["modelo"].isin(WITHHELD_VERDICTS), "calibrado"] = ""
    t.to_csv(f"{folder}/puntajes.csv", index=False)


def round_table(path: str, columns: dict[str, int]) -> None:
    """Round the listed columns of a CSV, keeping every other cell as it is written."""
    t = pd.read_csv(path, dtype=str, keep_default_na=False)
    for col, places in columns.items():
        if col in t:
            t[col] = [str(round(float(v), places)) if v else v for v in t[col]]
    t.to_csv(path, index=False)


def rounded(node: object, places: int, keys: set[str], inside: bool = False) -> object:
    """Return a JSON document with every float under one of `keys` rounded."""
    if isinstance(node, dict):
        return {k: rounded(v, places, keys, inside or k in keys) for k, v in node.items()}
    if isinstance(node, list):
        return [rounded(v, places, keys, inside) for v in node]
    return round(node, places) if inside and isinstance(node, float) else node


def round_json(path: str, places: int, keys: set[str]) -> None:
    """Round the listed keys of a JSON summary, keeping its indent, key order and final newline."""
    raw = Path(path).read_text(encoding="utf-8")
    doc = rounded(json.loads(raw), places, keys)
    text = json.dumps(doc, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else "")
    Path(path).write_text(text, encoding="utf-8")


def hide_effects() -> int:
    """Empty the municipal effects of every municipality hidden in the gap map; return how many cells were emptied."""
    gap = pd.read_csv("reports/gap_map.csv", dtype=str)
    hidden = set(gap.loc[gap["y"].isna(), "muni_2002"])
    t = pd.read_csv(EFFECTS, dtype=str, keep_default_na=False)
    t.loc[t["muni_2002"].isin(hidden), "re"] = ""
    t.to_csv(EFFECTS, index=False)
    return int((t["re"] == "").sum())


def round_test_intervals() -> None:
    """Round the intervals of the test departments' shares by type to 3 decimals."""
    path = "reports/tipos_municipios/cuotas.csv"
    t = pd.read_csv(path, dtype=str, keep_default_na=False)
    for col in ("ic_inf", "ic_sup"):
        test = t["muestra"] == "prueba"
        t.loc[test, col] = [str(round(float(v), TEST_SHARE_PLACES)) for v in t.loc[test, col]]
    t.to_csv(path, index=False)


def hide_second_flag() -> None:
    """Drop the gap map's 95% counts that cover test municipalities: beside the 90% flag they narrow a hidden count."""
    path = Path("reports/gap_map_resumen.json")
    doc = json.loads(path.read_text(encoding="utf-8"))
    for part in (doc["total"], doc["por_conjunto"]["prueba"]):
        part.pop("marca_95", None)
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    """Mask, recompute and round every listed file; print one line per step."""
    for path, cols in MASKED.items():
        print(f"{path}: {mask_file(path, cols)} rows hidden")
    print(f"{EFFECTS}: {hide_effects()} cells hidden")
    hide_second_flag()
    for folder in ERROR_FOLDERS:
        shown_errors(folder)
    shown_calibration("reports/prueba")
    for path, columns in ROUNDED.items():
        round_table(path, columns)
    round_test_intervals()
    for path, (places, keys) in ROUNDED_JSON.items():
        round_json(path, places, keys)
    print(f"{len(ERROR_FOLDERS)} error tables over shown rows; {len(ROUNDED) + len(ROUNDED_JSON)} files rounded")


if __name__ == "__main__":
    main()
