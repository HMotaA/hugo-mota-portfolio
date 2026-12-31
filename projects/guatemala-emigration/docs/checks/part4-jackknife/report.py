"""Intervals that leave out each department, from the fits of run.py, beside the published ones (RULE.md).

Run from the project root: .venv/bin/python docs/checks/part4-jackknife/report.py SCRATCH FULL_FITS_DIR
FULL_FITS_DIR holds the side runs' full fits of docs/checks/part4-robustness (fit_RUN.json).
Writes principal.csv, pendientes.csv, laterales.csv, influencia.csv and resumen.json here. No department is named.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, ".")

from src.predict_base import INPUTS

HERE = Path("docs/checks/part4-jackknife")
OLD = Path("docs/checks/part4-variance")
FOUR = ["emig_previa_1992_2002_pct", "Education", "Farm", "Urban__urbana"]
DRAWS = [f"b_{i:02d}" for i in range(5)]
DEPARTMENTS, DF = 18, 17
T975 = float(stats.t.ppf(0.975, DF))
ONE_DECIMAL = 2.5  # the page prints larger odds ratios with one decimal
TAIL = 0.05


def holm(p: pd.Series) -> pd.Series:
    """Return Holm-adjusted p-values."""
    order = p.sort_values()
    steps = order * np.arange(len(order), 0, -1)
    return steps.cummax().clip(upper=1.0).reindex(p.index)


def load(scratch: Path) -> dict[str, dict]:
    """Return every finished fit; stop at one that failed."""
    got = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in plain_errors.files(scratch / "fits", "*.json")}
    if bad := [k for k, r in got.items() if r["failed"]]:
        raise RuntimeError(f"failed fits: {bad}")
    return got


def series(r: dict, what: str = "coef") -> pd.Series:
    """Return a fit's coefficients or errors by term, without the intercept."""
    return pd.Series(r[what], index=r["names"]).iloc[1:]


def folds(got: dict[str, dict], run: str) -> pd.DataFrame | None:
    """Return the 18 leave-one-out estimates of a run, one column per fit, or None when one is missing."""
    names = [k for k in got if k.startswith(f"{run}__") and k[-2:].isdigit() and not k.endswith("__00")]
    if len(names) != DEPARTMENTS or f"{run}__00" not in got:
        return None
    return pd.concat([series(got[k]).rename(k[-2:]) for k in names], axis=1)


def variance(rest: pd.DataFrame, centre: pd.Series) -> pd.Series:
    """Return the jackknife variance of each term."""
    k = rest.shape[1]
    return (k - 1) / k * rest.sub(centre, axis=0).pow(2).sum(axis=1)


def table(b: pd.Series, ee: pd.Series) -> pd.DataFrame:
    """Return estimate, error, t interval as odds ratios, p and Holm over the 12 inputs."""
    out = pd.DataFrame({"estimado": b, "ee": ee})
    out["or"], out["or_inf"], out["or_sup"] = np.exp(b), np.exp(b - T975 * ee), np.exp(b + T975 * ee)
    out["p"] = 2 * stats.t.sf((b / ee).abs(), DF)
    out["holm"] = holm(out.loc[[i for i in INPUTS if i in out.index], "p"])
    return out


def shown(value: float) -> str:
    """Return an odds ratio as the page prints it."""
    return f"{value:.1f}" if value >= ONE_DECIMAL else f"{value:.2f}"


def crosses(t: pd.DataFrame) -> pd.Series:
    """Tell which intervals include 1."""
    return (t["or_inf"] <= 1) & (t["or_sup"] >= 1)


def beside(new: pd.DataFrame, old: pd.DataFrame) -> pd.DataFrame:
    """Set a table beside the published one and mark what differs."""
    out = new.join(old[["estimado", "ee", "or", "or_inf", "or_sup", "holm"]].add_suffix("_publicado"))
    out["dif_en_ee"] = (new["estimado"] - old["estimado"]) / old["ee"]
    out["razon_ee"] = new["ee"] / old["ee"]
    cols = ["or", "or_inf", "or_sup"]
    digits = pd.concat([new[c].map(shown) != old.loc[new.index, c].map(shown) for c in cols], axis=1).any(axis=1)
    digits |= new["holm"].notna() & (new["holm"].round(2) != old.loc[new.index, "holm"].round(2))
    out["cambia_digito"] = digits
    out["cambia_intervalo"] = crosses(new) != crosses(old.loc[new.index])
    out["cambia_holm"] = (new["holm"] < TAIL) != (old.loc[new.index, "holm"] < TAIL)
    return out


def slopes(got: dict[str, dict]) -> pd.DataFrame:
    """Return the terms whose slope may differ by department, Holm over the 12 inputs."""
    rows = {}
    for term in ["sex2", *INPUTS]:
        r = got.get(f"main__slope-{'mujer' if term == 'sex2' else term}")
        if r:
            rows[term] = {"estimado": series(r)[term], "ee": series(r, "se")[term], "sd_pendiente": r["sds"][2]}
            rows[term] |= {"sd_dep": r["sds"][0], "sd_muni": r["sds"][1], "criterio": r["criterion"]}
    d = pd.DataFrame(rows).T
    out = table(d["estimado"], d["ee"]).join(d[["sd_pendiente", "sd_dep", "sd_muni", "criterio"]])
    out["mejora_criterio"] = out["criterio"] - got["main__00"]["criterion"]
    old = pd.read_csv(OLD / "pendientes.csv").set_index("termino")
    return out.join(old[["or", "or_inf", "or_sup", "sd_pendiente", "ee"]].add_suffix("_publicado"))


def influence(got: dict[str, dict], full: pd.Series, rest: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return the 18 shifts of each of the four conditions by size, and what they add up to. No department is named."""
    rows, said = [], {}
    p = pd.DataFrame({
        g: holm(pd.Series(2 * stats.norm.sf((series(r) / series(r, "se")).abs()), index=r["names"][1:])[INPUTS])
        for g, r in ((g, got[f"main__{g}"]) for g in rest.columns)
    })  # fmt: skip
    for term in FOUR:
        move = (rest.loc[term] - full[term]).sort_values(key=np.abs, ascending=False)
        share = move.pow(2) / move.pow(2).sum()
        for i, (v, s) in enumerate(zip(move, share, strict=True), 1):
            rows.append([term, i, v, np.exp(v), np.exp(full[term] + v), s])
        said[term] = {
            "parte_de_la_varianza_del_primero": round(float(share.iloc[0]), 3),
            "parte_de_los_tres_primeros": round(float(share.iloc[:3].sum()), 3),
            "ajustes_que_pasan_holm_con_intervalo_del_modelo": int((p.loc[term] < TAIL).sum()),
            "holm_sin_el_primero": round(float(p.loc[term, move.index[0]]), 3),
            "holm_de_los_18": [round(float(f(p.loc[term])), 4) for f in (min, max)],
        }
    tops = {t: str((rest.loc[t] - full[t]).abs().idxmax()) for t in FOUR}
    said["departamentos_distintos_en_primer_lugar"] = len(set(tops.values()))
    return pd.DataFrame(rows, columns=["termino", "puesto", "cambio", "razon_or", "or_sin_el", "parte"]), said


def sides(got: dict[str, dict], full_fits: Path) -> tuple[pd.DataFrame, dict]:
    """Return the jackknife of every side run that is complete, and how its full fit compares with the published one."""
    parts, said, draws = [], {}, []
    for run in ["main", "sin", "sens", "ext", *DRAWS]:
        rest = folds(got, run)
        if rest is None:
            said[run] = "incompleto"
            continue
        r = got[f"{run}__00"]
        b, old = series(r), json.loads((full_fits / f"fit_{run}.json").read_text(encoding="utf-8"))
        far = (b - pd.Series(old["best"]["coef"], index=old["names"]).iloc[1:]) / series(r, "se")
        said[run] = {
            "sds": np.round(r["sds"], 4).tolist(),
            "sds_primer_programa": np.round(old["best"]["sds"], 4).tolist(),
            "mayor_diferencia_en_ee": round(float(far.abs().max()), 4),
            "sd_dep_de_los_18": [round(f([got[f"{run}__{g}"]["sds"][0] for g in rest.columns]), 3) for f in (min, max)],
        }
        v = variance(rest, b)
        if run in DRAWS:
            draws.append((b, v, series(r, "se")))
            continue
        parts.append(own(table(b, np.sqrt(v)), b, series(r, "se")).assign(corrida=run))
    if len(draws) == len(DRAWS):
        b = pd.concat([d[0] for d in draws], axis=1)
        between = (1 + 1 / len(DRAWS)) * b.var(axis=1, ddof=1)
        ee = np.sqrt(sum(d[1] for d in draws) / len(DRAWS) + between)
        model = np.sqrt(sum(d[2] ** 2 for d in draws) / len(DRAWS) + between)
        parts.append(own(table(b.mean(axis=1), ee), b.mean(axis=1), model).assign(corrida="b"))
    out = pd.concat(parts).rename_axis("termino").reset_index()
    return out[["corrida", *out.columns.drop("corrida")]], said


def verdicts(side: pd.DataFrame) -> dict[str, dict]:
    """Return, for each run, which terms lose their verdict with departments left out and which differ from the main."""
    said = {}
    main_run = crosses(side[side["corrida"] == "main"].set_index("termino"))
    for name, t in side.groupby("corrida", sort=False):
        r = t.set_index("termino")
        wide = crosses(r)
        narrow = (r["or_inf_modelo"] <= 1) & (r["or_sup_modelo"] >= 1)
        same = r.index.intersection(main_run.index)
        said[str(name)] = {
            "holm_minimo": round(float(r["holm"].min()), 4),
            "pasan_holm": r.index[r["holm"] < TAIL].tolist(),
            "pasan_holm_con_intervalo_del_modelo": r.index[r["holm_modelo"] < TAIL].tolist(),
            "dejan_de_excluir_1": r.index[wide & ~narrow].tolist(),
            "distinto_de_la_principal": same[(wide[same] != main_run[same])].tolist(),
        }
    return said


def own(t: pd.DataFrame, b: pd.Series, se: pd.Series) -> pd.DataFrame:
    """Add the model's own interval and Holm value (normal), the kind the side runs were published with."""
    z = stats.norm.ppf(0.975)
    t["or_inf_modelo"], t["or_sup_modelo"] = np.exp(b - z * se), np.exp(b + z * se)
    t["holm_modelo"] = holm(pd.Series(2 * stats.norm.sf((b / se).abs()), index=b.index)[INPUTS])
    return t


def main(argv: list[str]) -> None:
    """Write what the finished fits allow."""
    got = load(Path(argv[0]))
    said: dict[str, object] = {
        "ajustes": len(got),
        "arranques_en_desacuerdo": sorted(k[:-2] + "??" if "slope" not in k else k
                                          for k, r in got.items() if not r["starts_agree"]),
        "mayor_paso_final": max(r["last_step"] for r in got.values()),
    }  # fmt: skip
    rest, full = folds(got, "main"), series(got["main__00"])
    if rest is not None:
        old = pd.read_csv(OLD / "coeficientes.csv").set_index("termino")
        t = beside(table(full, np.sqrt(variance(rest, full))), old)
        t["ee_centrado_en_la_media"] = np.sqrt(variance(rest, rest.mean(axis=1)))
        t.round(6).to_csv(HERE / "principal.csv", index_label="termino")
        said["principal"] = {
            "mayor_diferencia_en_ee": round(float(t["dif_en_ee"].abs().max()), 4),
            "razon_ee": [round(float(f(t["razon_ee"])), 4) for f in (min, max)],
            "holm_minimo": round(float(t["holm"].min()), 4),
            **{c: t.index[t[c]].tolist() for c in ("cambia_digito", "cambia_intervalo", "cambia_holm")},
        }
        shifts, said["influencia"] = influence(got, full, rest)
        shifts.round(5).to_csv(HERE / "influencia.csv", index=False)
    if any("slope" in k for k in got):
        slopes(got).round(6).to_csv(HERE / "pendientes.csv", index_label="termino")
    if rest is not None:
        side, said["corridas"] = sides(got, Path(argv[1]))
        said["veredictos"] = verdicts(side)
        side.round(6).to_csv(HERE / "laterales.csv", index=False)
    text = json.dumps(said, indent=1, ensure_ascii=False) + "\n"
    (HERE / "resumen.json").write_text(text, encoding="utf-8")
    sys.stdout.write(text)


if __name__ == "__main__":
    main(sys.argv[1:])
