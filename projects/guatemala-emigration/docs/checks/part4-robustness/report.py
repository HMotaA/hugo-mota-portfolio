"""Put Part 4's refitted side runs beside the published numbers (RULE.md); aggregates only.

Run from the project root: .venv/bin/python docs/checks/part4-robustness/report.py TRAIN_CSV FOLDS_DIR SCRATCH
Writes coeficientes.csv, razones.csv, tasas.csv and resumen.json here. Groups under the published limits are left out.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402

import json

import numpy as np
import pandas as pd
from scipy import special, stats

sys.path[:0] = [".", "docs/checks/part4-replication", "docs/checks/part4-variance"]
from assemble import calibration
from fitter import holm

from src import part4_data as p4
from src import part4_folds as pf
from src import part4_tables as tb
from src.predict_base import INPUTS

HERE = Path("docs/checks/part4-robustness")
MAIN, ROB = Path("reports/probabilidades"), Path("reports/robustez")
SINGLE = {"sin": [], "sens": [1, 2], "ext": [1, 2, 9]}
FILES = {"sens": "sensibilidad_cruce_{}.csv", "ext": "extendido_logistica_cruce_{}.csv", "b": "b_cruce_{}.csv"}
OTHER = 4
N_IMP = 20
Z = 1.96


def load_fit(folder: Path, run: str) -> dict:
    """Return one run's fit file."""
    return json.loads((folder / f"fit_{run}.json").read_text(encoding="utf-8"))


def terms(names: list[str], coef: np.ndarray, se: np.ndarray) -> pd.DataFrame:
    """Return the table of odds ratios, with Holm over the 12 inputs."""
    t = pd.DataFrame({"termino": names, "estimado": coef, "ee": se}).iloc[1:].set_index("termino")
    t["or"], t["or_inf"], t["or_sup"] = (np.exp(t["estimado"] + s * Z * t["ee"]) for s in (0, -1, 1))
    p = 2 * stats.norm.sf((t.loc[INPUTS, "estimado"] / t.loc[INPUTS, "ee"]).abs())
    t.loc[INPUTS, "holm"] = holm(p)
    return t


def rates(d: pd.DataFrame, towns: pd.DataFrame, fit: dict, which: str, ab: tuple[float, float]) -> np.ndarray:
    """Return each cell's mapped probability, every random effect at 0."""
    beta = dict(zip(fit["names"], fit[which]["coef"], strict=True))
    eta = np.full(len(d), beta["(Intercept)"])
    for k in p4.EXTENDED if "school" in d.columns else p4.CORE:
        eta += d[k].map({v: beta.get(f"{k}{v}", 0.0) for v in d[k].unique()}).to_numpy(float)
    town = towns[INPUTS] @ np.array([beta[n] for n in INPUTS])
    return pf.apply_map(special.expit(eta + d["muni_2002"].map(town).to_numpy(float)), ab)


def cross(d: pd.DataFrame, p: np.ndarray, n: int, base: pd.DataFrame | None = None) -> pd.Series:
    """Return the shown model rates of crossing n; base gives the mask of the main run."""
    rows, cols = tb.CROSSINGS[n]
    w = tb.window(d)
    keys = rows + cols
    if base is None:
        t = tb.table(d[w], p[w], None, rows, cols)
        t = t[t["mostrado"]]
    else:
        t = tb.table(d[w], p[w], None, rows, cols, np.ones(tb.group_count(d[w], keys), bool))
    s = t.set_index(keys)["p_modelo"]
    s.index = pd.MultiIndex.from_frame(t[keys].astype(str))
    return s if base is None else s.reindex(base.index)


def published(path: Path, n: int, column: str) -> pd.Series:
    """Return a published crossing's shown values."""
    keys = [k for part in tb.CROSSINGS[n] for k in part]
    t = pd.read_csv(path)
    t = t[t["mostrado"]]
    return pd.Series(t[column].to_numpy(), index=pd.MultiIndex.from_frame(t[keys].astype(str)), name="p_modelo")


def ratio_rows(run: str, n: int, new: pd.Series, old: pd.Series) -> list[list]:
    """Return the published and corrected ranges of side run over main run, whole and for the groups the text names."""
    r = pd.DataFrame({"new": new, "old": old}).dropna()
    parts = {"todas": np.ones(len(r), bool)}
    if "ident" in r.index.names:
        other = np.asarray(r.index.get_level_values("ident") == str(OTHER))
        parts |= {"otra identidad": other, "las demas": ~other}
    if "dep" in r.index.names:
        dep = r.index.get_level_values("dep")
        parts |= {f"departamento {g}": np.asarray(dep == g) for g in sorted(dep.unique(), key=int)}
    return [[run, n, k, int(m.sum()), r["old"][m].min(), r["old"][m].max(), r["new"][m].min(), r["new"][m].max()]
            for k, m in parts.items()]


def rubin(fits: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """Return coefficients and standard errors pooled over the imputations."""
    b = np.array([f["best"]["coef"] for f in fits])
    v = np.array([f["best"]["se"] for f in fits]) ** 2
    return b.mean(axis=0), np.sqrt(v.mean(axis=0) + (1 + 1 / len(b)) * b.var(axis=0, ddof=1))


def coefficients(fits: dict[str, dict], b_runs: list[str]) -> float:
    """Write coeficientes.csv; return the largest gap between the published run without the add-back and SD 0.02."""
    new = {r: terms(fits[r]["names"], *(np.array(fits[r]["best"][k]) for k in ("coef", "se")))
           for r in ("main", *SINGLE)}
    if len(b_runs) > 1:
        new["b"] = terms(fits["b_00"]["names"], *rubin([fits[r] for r in b_runs]))
    old = {}
    for run, path in (("main", MAIN / "coeficientes.csv"), ("sin", ROB / "sin_reagregar_coeficientes.csv")):
        t = pd.read_csv(path).set_index("termino")
        old[run] = terms(["(Intercept)", *t.index], *(np.r_[0.0, t[c]] for c in ("estimado", "ee")))
    both = [t.assign(corrida=r, ajuste=k) for k, g in (("corregido", new), ("publicado", old)) for r, t in g.items()]
    out = pd.concat(both).reset_index().set_index(["corrida", "ajuste", "termino"])
    out.round(6).to_csv(HERE / "coeficientes.csv")
    lost = pd.Series(fits["sin"]["lost"]["coef"], index=fits["sin"]["names"])[old["sin"].index]
    return float((lost - old["sin"]["estimado"]).abs().max())


class Rates:
    """Rates of every run beside the published ones and the main run's."""

    def __init__(self, folder: Path, towns: pd.DataFrame, fits: dict[str, dict], maps: dict) -> None:
        """Compute the main run's crossings."""
        self.folder, self.towns, self.fits, self.maps = folder, towns, fits, maps
        self.same: dict[str, list[float]] = {}
        self.ranges: list[list] = []
        self.long: list[pd.DataFrame] = []
        d, p, q = self.read("main")
        self.base = {n: cross(d, p, n) for n in range(1, 9)}
        self.was = {n: published(MAIN / f"cruce_{n}.csv", n, "p_modelo") for n in self.base}
        for n, pub in self.was.items():
            self.compare(f"main {n}", cross(d, q, n), pub)
            self.add("main", n, self.base[n], pub)

    def read(self, run: str) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
        """Return a run's cells with its corrected rates and those of the fit at SD 0.02 (or none)."""
        d, fit = pd.read_parquet(self.folder / f"{run}.parquet"), self.fits[run]
        p = rates(d, self.towns, fit, "best", self.maps["best"])
        return d, p, rates(d, self.towns, fit, "lost", self.maps["lost"]) if "lost" in fit else p

    def compare(self, name: str, new: pd.Series, pub: pd.Series) -> None:
        """Keep the range of a ratio to the published values."""
        self.same[name] = [float(v) for v in (new / pub).agg(["min", "max"])]

    def add(self, run: str, n: int, new: pd.Series, pub: pd.Series) -> None:
        """Keep one crossing's rates and, for a side run, its ratios to the main run."""
        if n in self.base and run != "main":
            self.ranges.extend(ratio_rows(run, n, new / self.base[n], pub / self.was[n]))
        t = pd.DataFrame({"publicado": pub, "corregido": new}).dropna()
        names = ["|".join(f"{k}={v}" for k, v in zip(t.index.names, i, strict=True)) for i in t.index]
        self.long.append(t.assign(corrida=run, cruce=n, grupo=names))

    def single(self, run: str, numbers: list[int]) -> None:
        """Compare a run that has one fit."""
        d, p, q = self.read(run)
        for n in numbers:
            pub = published(ROB / FILES[run].format(n), n, "p_modelo")
            self.compare(f"{run} {n}", cross(d, q, n), pub)
            self.add(run, n, cross(d, p, n), pub)

    def imputed(self, runs: list[str]) -> dict[int, dict[str, object]]:
        """Compare run (b), averaged over its imputations; return their spread and how the draws differ."""
        per: dict[int, list[pd.Series]] = {n: [] for n in self.base}
        seen: dict[int, list[pd.Series]] = {n: [] for n in self.base}
        found: dict[int, list[pd.Series]] = {n: [] for n in self.base}
        for run in runs:
            d, p, q = self.read(run)
            as_was = rates(d, self.towns, self.fits[run], "best", self.maps["lost"])
            crude = (d["ev"] / d["py"]).to_numpy(float)
            for n, mask in self.base.items():
                per[n].append(cross(d, p, n, mask))
                seen[n].append(cross(d, crude, n, mask))
                found[n].append(cross(d, as_was, n, mask))
                if "lost" in self.fits[run]:
                    pub = published(ROB / FILES["b"].format(n), n, "p_modelo_media")
                    self.compare(f"{run} {n}", cross(d, q, n, mask), pub)
        out: dict[int, dict[str, object]] = {}
        for n, s in per.items():
            path = ROB / FILES["b"].format(n)
            t = pd.concat(s, axis=1)
            self.add("b", n, t.mean(axis=1), published(path, n, "p_modelo_media"))
            good = pd.concat(found[n], axis=1).mean(axis=1) / published(path, n, "p_modelo_media")
            obs = pd.concat(seen[n], axis=1).mean(axis=1) / published(path, n, "tasa_observada_media")
            out[n] = {"diferencia_maxima_entre_imputaciones": float((t.max(axis=1) / t.min(axis=1) - 1).max()),
                      "tasas_observadas_contra_publicadas": [float(obs.min()), float(obs.max())],
                      "ajuste_corregido_y_mapa_publicado_contra_publicadas": [float(good.min()), float(good.max())]}
        return out


def main(argv: list[str]) -> None:
    """Write the four files."""
    train, folds, folder = (Path(a) for a in argv)
    d = pd.read_csv(train, usecols=["dep", "muni_2002", "py", "ev", *INPUTS])
    held = np.zeros(len(d))
    for g in d["dep"].unique():
        held[(d["dep"] == g).to_numpy()] = pd.read_csv(folds / f"r_{g:02d}_none_pred.csv")["p"].to_numpy()
    maps = {"best": calibration(held, d), "lost": tuple(json.loads((MAIN / "resumen.json").read_text())["mapa"])}
    b_runs = [f"b_{i:02d}" for i in range(N_IMP) if (folder / f"fit_b_{i:02d}.json").exists()]
    fits = {r: load_fit(folder, r) for r in ("main", *SINGLE, *b_runs)}
    gap = coefficients(fits, b_runs)
    r = Rates(folder, d.groupby("muni_2002")[INPUTS].first(), fits, maps)
    for run, numbers in SINGLE.items():
        if numbers:
            r.single(run, numbers)
    imputed = r.imputed(b_runs) if b_runs else {}
    head = ["corrida", "cruce", "grupos", "celdas", "publicado_min", "publicado_max", "corregido_min", "corregido_max"]
    pd.DataFrame(r.ranges, columns=head).round(4).to_csv(HERE / "razones.csv", index=False)
    pd.concat(r.long)[["corrida", "cruce", "grupo", "publicado", "corregido"]].round(7).to_csv(
        HERE / "tasas.csv", index=False)
    summary = {
        "mapa_corregido": maps["best"],
        "imputaciones": len(b_runs),
        "sd_departamento_y_municipio": {k: [round(s, 4) for s in f["best"]["sds"]] for k, f in fits.items()},
        "criterio_sobre_el_ajuste_con_sd_0_02": {
            k: round(f["best"]["criterion"] - f["lost"]["criterion"], 2) for k, f in fits.items() if "lost" in f},
        "sin: mayor diferencia de coeficiente, SD 0.02 contra publicado": gap,
        "tasas con SD 0.02 contra publicadas, min y max": r.same,
        "corrida b": imputed,
    }
    (HERE / "resumen.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
