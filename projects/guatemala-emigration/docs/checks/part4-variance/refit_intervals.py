"""Turn the corrected refits into intervals and compare them with the published ones (rule: RULE-refits.md).

Run from the project root: .venv/bin/python docs/checks/part4-variance/refit_intervals.py TRAIN_CSV FITS_DIR [fijo]
Writes intervalos.csv (one row per crossing), intervalos_sexo_edad.csv and intervalos.json here, from the refits whose
department SD was searched (amendment 1). With "fijo": from the refits that held it, to intervalos_fijo*.
Only groups the published tables show are read.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

import numpy as np
import pandas as pd

sys.path.insert(0, ".")

from src import part4_folds as pf
from src import part4_tables as tb

HERE = Path("docs/checks/part4-variance")
CROSSINGS = range(1, 9)
SENSITIVITY = ("0.36", "0.66")
MOVED = 0.10


def refit_columns(
    folder: Path, prefix: str, count: int, keep: np.ndarray, ab: tuple[float, float]
) -> dict[int, np.ndarray]:
    """Return the mapped predictions of every finished refit by resample number, for the cells of `keep`."""
    out = {}
    for b in range(count):
        path = folder / f"{prefix}{b:03d}.csv"
        if path.exists():
            out[b] = pf.apply_map(pd.read_csv(path)["p"].to_numpy()[keep], ab).astype(np.float32)
    return out


def crossing(n: int, cells: pd.DataFrame, final: np.ndarray, refits: np.ndarray) -> pd.DataFrame:
    """Return the shown groups of crossing n with the corrected and published rate and interval."""
    rows, cols = tb.CROSSINGS[n]
    new = tb.table(cells, final, refits, rows, cols)
    pub = pd.read_csv(f"reports/probabilidades/cruce_{n}.csv")
    ok = new["mostrado"].to_numpy() & pub["mostrado"].to_numpy()
    out = new.loc[ok, [*rows, *cols, "p_modelo", "ic_inf", "ic_sup"]].copy()
    for name in ("p_modelo", "ic_inf", "ic_sup"):
        out[f"{name}_pub"] = pub.loc[ok, name].to_numpy()
    return out


def summary(n: int, t: pd.DataFrame) -> dict[str, float]:
    """Return one crossing's comparison, by the rule's reading."""
    width = (t["ic_sup"] - t["ic_inf"]) / (t["ic_sup_pub"] - t["ic_inf_pub"])
    ends = np.maximum((t["ic_inf"] - t["ic_inf_pub"]).abs(), (t["ic_sup"] - t["ic_sup_pub"]).abs()) / t["p_modelo_pub"]
    outside = (t["p_modelo_pub"] < t["ic_inf"]) | (t["p_modelo_pub"] > t["ic_sup"])
    return {
        "cruce": n,
        "celdas": len(t),
        "ancho_min": width.min(),
        "ancho_mediana": width.median(),
        "ancho_max": width.max(),
        "cambiados": int((ends > MOVED).sum()),
        "publicado_fuera": int(outside.sum()),
    }


def main(argv: list[str]) -> None:
    """Write the three files."""
    d, folder = pd.read_csv(argv[0]), Path(argv[1])
    s = json.loads((HERE / "resumen.json").read_text(encoding="utf-8"))
    ab = (s["calibracion_a"], s["calibracion_b"])
    w = tb.window(d)
    cells = d[w]
    final = pf.apply_map(pd.read_csv(folder / "final_pred.csv")["p"].to_numpy()[w], ab)
    held = argv[2:] == ["fijo"]
    name = "intervalos_fijo" if held else "intervalos"
    main_refits = refit_columns(folder / ("refits" if held else "search"), "b", 200, w, ab)
    allb = np.column_stack(list(main_refits.values()))
    tables = {n: crossing(n, cells, final, allb) for n in CROSSINGS}
    pd.DataFrame([summary(n, t) for n, t in tables.items()]).round(3).to_csv(HERE / f"{name}.csv", index=False)
    tables[1].round(7).to_csv(HERE / f"{name}_sexo_edad.csv", index=False)
    out: dict[str, object] = {"remuestreos": len(main_refits), "sensibilidad": {}}
    if not held:
        logs = [(folder / "search" / f"b{b:03d}.log").read_text(encoding="utf-8").split() for b in main_refits]
        sds = np.array([float(x[x.index("sd_dep") + 1]) for x in logs])
        out = {
            "remuestreos": len(main_refits),
            "sd_departamento": [round(float(q), 2) for q in np.quantile(sds, (0, 0.025, 0.5, 0.975, 1))],
            "no_convexos": sum(x[x.index("convex") + 1] != "TRUE" for x in logs),
            "en_el_limite": sum(x[x.index("bound") + 1] == "TRUE" for x in logs),
        }
    for sd in SENSITIVITY if held else ():
        other = refit_columns(folder / "refits", f"s{sd}_", 40, w, ab)
        both = sorted(set(other) & set(main_refits))
        base = crossing(1, cells, final, np.column_stack([main_refits[b] for b in both]))
        alt = crossing(1, cells, final, np.column_stack([other[b] for b in both]))
        ratio = (alt["ic_sup"] - alt["ic_inf"]) / (base["ic_sup"] - base["ic_inf"])
        out["sensibilidad"][sd] = {
            "remuestreos": len(both),
            "ancho_min": round(float(ratio.min()), 3),  # type: ignore[index]
            "ancho_max": round(float(ratio.max()), 3),
        }
    (HERE / f"{name}.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print((HERE / f"{name}.csv").read_text(), json.dumps(out, indent=1))
    print(tables[1].round(6).to_string())


if __name__ == "__main__":
    main(sys.argv[1:])
