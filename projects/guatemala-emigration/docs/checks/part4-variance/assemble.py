"""Put the corrected Part 4 fits together beside the published numbers (method: README.md, committed first).

Run from the project root: .venv/bin/python docs/checks/part4-variance/assemble.py TRAIN_CSV FITS_DIR
Writes coeficientes.csv, pendientes.csv, tasas.csv (rates of groups against the published ones) and resumen.json here.
No row of a municipality is written or printed.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, ".")

from src import part4_folds as pf
from src import part4_tables as tb
from src.predict_base import INPUTS

HERE = Path("docs/checks/part4-variance")
SLOPES = {"mujer": "sex2", "Education": "Education", "Farm": "Farm", "Urban__urbana": "Urban__urbana"}
RATES = [1, 2, 3, 4, 5, 6, 7, 8]


def holm(p: pd.Series) -> pd.Series:
    """Return Holm-adjusted p-values."""
    order = p.sort_values()
    steps = order * np.arange(len(order), 0, -1)
    return steps.cummax().clip(upper=1.0).reindex(p.index)


def coef(folder: Path, dep: int, slope: str) -> pd.DataFrame:
    """Return one fit's table."""
    return pd.read_csv(folder / f"r_{dep:02d}_{slope}_coef.csv").set_index("termino")


def calibration(p: np.ndarray, d: pd.DataFrame) -> tuple[float, float]:
    """Return (a, b) of logit rate = a + b logit p over cells, as the pooled map of Amendment 1."""
    import statsmodels.api as sm
    from scipy.special import logit

    lp = logit(np.clip(p, 1e-12, 1 - 1e-12))
    y = np.column_stack([d["ev"], d["py"] - d["ev"]])
    a, b = sm.GLM(y, sm.add_constant(lp), family=sm.families.Binomial()).fit().params
    return float(a), float(b)


def log_loss(p: np.ndarray, d: pd.DataFrame) -> float:
    """Return the pooled log loss per person-year."""
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-(d["ev"] * np.log(p) + (d["py"] - d["ev"]) * np.log(1 - p)).sum() / d["py"].sum())


def main(argv: list[str]) -> None:
    """Write the four files."""
    d, folder = pd.read_csv(argv[0]), Path(argv[1])
    deps = sorted(int(v) for v in d["dep"].unique())
    k = len(deps)
    full = coef(folder, 0, "none")
    rest = pd.concat([coef(folder, g, "none")["estimado"] for g in deps], axis=1)
    old = pd.read_csv("reports/probabilidades/coeficientes.csv").set_index("termino")
    b = full["estimado"]
    ee = np.sqrt((k - 1) / k * rest.sub(b, axis=0).pow(2).sum(axis=1, min_count=k))
    half = stats.t.ppf(0.975, k - 1) * ee
    out = pd.DataFrame(
        {"publicado": old["estimado"], "ee_publicado": old["ee"], "estimado": b, "ee_modelo": full["ee"]}
    )
    out["ee"], out["ic_inf"], out["ic_sup"] = ee, b - half, b + half
    z = stats.norm.ppf(0.975)
    for name, est, se in (("publicado", old["estimado"], old["ee"]), ("modelo", b, full["ee"])):
        p = pd.Series(2 * stats.norm.sf((est / se).abs()), index=est.index)
        out[f"holm_{name}"] = holm(p[INPUTS])
    out["or_modelo"], out["or_modelo_inf"] = np.exp(b), np.exp(b - z * full["ee"])
    out["or_modelo_sup"] = np.exp(b + z * full["ee"])
    out["p"] = 2 * stats.t.sf((b / ee).abs(), k - 1)
    out["holm"] = holm(out.loc[INPUTS, "p"])
    out["or"], out["or_inf"], out["or_sup"] = np.exp(b), np.exp(out["ic_inf"]), np.exp(out["ic_sup"])
    out["min_sin_un_dep"], out["max_sin_un_dep"] = rest.min(axis=1), rest.max(axis=1)
    out.round(6).to_csv(HERE / "coeficientes.csv", index_label="termino")
    rows = []
    for slope, term in SLOPES.items():
        path = folder / f"r_00_{slope}_coef.csv"
        if path.exists():
            r = coef(folder, 0, slope).loc[term]
            h = stats.t.ppf(0.975, k - 1) * r["ee"]
            lo, hi = r["estimado"] - h, r["estimado"] + h
            rows.append([term, r["estimado"], r["ee"], lo, hi, r["sd_pendiente"], *np.exp([r["estimado"], lo, hi])])
    head = ["termino", "estimado", "ee", "ic_inf", "ic_sup", "sd_pendiente", "or", "or_inf", "or_sup"]
    pd.DataFrame(rows, columns=head).round(6).to_csv(HERE / "pendientes.csv", index=False)
    held = np.zeros(len(d))
    for g in deps:
        mask = (d["dep"] == g).to_numpy()
        held[mask] = pd.read_csv(folder / f"r_{g:02d}_none_pred.csv")["p"].to_numpy()
    a, s = calibration(held, d)
    final = pf.apply_map(pd.read_csv(folder / "final_pred.csv")["p"].to_numpy(), (a, s))
    w = tb.window(d)
    parts = []
    for n in RATES:
        by, cols = tb.CROSSINGS[n]
        new = tb.table(d[w], final[w], None, by, cols)
        pub = pd.read_csv(f"reports/probabilidades/cruce_{n}.csv")
        ok = new["mostrado"].to_numpy() & pub["mostrado"].to_numpy()
        ratio = new.loc[ok, "p_modelo"].to_numpy() / pub.loc[ok, "p_modelo"].to_numpy()
        inside = (new.loc[ok, "p_modelo"] >= pub.loc[ok, "ic_inf"]) & (new.loc[ok, "p_modelo"] <= pub.loc[ok, "ic_sup"])
        parts.append([n, int(ok.sum()), ratio.min(), np.median(ratio), ratio.max(), float(inside.mean())])
        if n == 1:
            new.loc[ok, by].assign(publicado=pub.loc[ok, "p_modelo"], corregido=new.loc[ok, "p_modelo"]).round(
                7
            ).to_csv(HERE / "tasas_sexo_edad.csv", index=False)
    cols = ["cruce", "celdas", "razon_min", "razon_mediana", "razon_max", "dentro_del_intervalo_publicado"]
    pd.DataFrame(parts, columns=cols).round(4).to_csv(HERE / "tasas.csv", index=False)
    one = full.iloc[0]
    summary = {
        "sd_departamento": round(float(one["sd_dep"]), 3),
        "sd_municipio": round(float(one["sd_muni"]), 3),
        "freml_corregido": round(float(one["freml"]), 2),
        "freml_publicado": 2301150.05,
        "log_loss_fuera": round(log_loss(held, d), 6),
        "log_loss_fuera_publicado": 0.011137,
        "calibracion_a": round(a, 3),
        "calibracion_b": round(s, 3),
        "mapa_publicado": [-0.847, 0.836],
        "salidas_esperadas_2008_2017": round(float((final[w] * d["py"].to_numpy()[w]).sum())),
        "salidas_observadas_2008_2017": int(d["ev"][w].sum()),
        "salidas_esperadas_publicadas": 117883,
        "sd_departamento_por_ajuste": [
            round(float(coef(folder, g, "none")["sd_dep"].iloc[0]), 2) for g in deps
        ].__repr__(),
        "ajustes_convexos": bool(all(coef(folder, g, "none")["convexo"].all() for g in [0, *deps])),
    }
    summary["sd_departamento_por_ajuste"] = "de {:.2f} a {:.2f}".format(
        *(f(float(coef(folder, g, "none")["sd_dep"].iloc[0]) for g in deps) for f in (min, max))
    )
    (HERE / "resumen.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    print(out.loc[["sex2", "age_b20", "area2", *INPUTS]].round(3).to_string())
    print((HERE / "pendientes.csv").read_text(), (HERE / "tasas.csv").read_text())


if __name__ == "__main__":
    main(sys.argv[1:])
