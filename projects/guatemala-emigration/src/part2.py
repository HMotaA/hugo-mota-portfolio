"""Part 2: one binomial multilevel model per theme (pre-registration §3), with department means, and its stability."""

import itertools
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.cli import arguments
from src.fits import finite
from src.predict_base import complete
from src.rlog import run_rscript
from src.themes import build_indices, load_config

SEED = 20261208
N_SUB = 200
DROP = 3
MIN_SIGN = 0.8
WORKERS = 8
EARLIER = "emig_previa_1992_2002_pct"
NODES = {
    "Geography": ["dist_capital_km", "dist_frontera_mx_km"], "Identity": ["Identity__maya", "Identity__idioma_maya"],
    "Urban": ["Urban__urbana"], "Earlier": [EARLIER], "Age": ["Age"], "Education": ["Education"], "Farm": ["Farm"],
    "Labour": ["Labour"], "Housing": ["Housing"], "Services": ["Services"],
}
PARENTS = {
    "Geography": [], "Identity": ["Geography"], "Urban": ["Earlier", "Geography"], "Earlier": ["Geography", "Identity"],
    "Age": ["Earlier", "Identity", "Urban"], "Education": ["Earlier", "Identity", "Urban"],
    "Farm": ["Earlier", "Geography", "Identity", "Urban"], "Labour": ["Earlier", "Education", "Farm", "Urban"],
    "Housing": ["Earlier", "Farm", "Identity", "Urban"], "Services": ["Earlier", "Identity", "Urban"],
}
EFFECT = "efecto total, dentro de departamentos"
WITHIN = "asociación ajustada, dentro de departamentos"
LABEL = {
    "Geography": EFFECT, "Identity": EFFECT, "Urban": EFFECT, "Labour": EFFECT,
    "Earlier": "asociación ajustada, entre 18 departamentos",
    "Education": WITHIN, "Housing": WITHIN, "Services": WITHIN, "Farm": WITHIN, "Age": WITHIN,
}


def model_frame(data: pd.DataFrame, geo: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    """Z-scored inputs (development fit), department means of municipal inputs, outcome counts and keys."""
    idx, _ = build_indices(data, config, pd.Series(True, index=data.index))
    x = idx.merge(geo[["muni_2002", "dist_capital_km", "dist_frontera_mx_km"]], on="muni_2002", how="left",
                  validate="one_to_one")
    x[EARLIER] = data[EARLIER].to_numpy()
    cols = [c for node in NODES.values() for c in node]
    for c in cols:
        x[c] = (x[c] - x[c].mean()) / x[c].std(ddof=0)
    x["departamento"] = data["departamento"].to_numpy()
    for c in cols:
        if c != EARLIER:
            x["m_" + c] = x.groupby("departamento")[c].transform("mean")
    x["y"] = data["hogares_emig_2008_2018"].to_numpy()
    x["n"] = data["hogares"].to_numpy()
    complete(x[[*cols, "departamento", "y", "n"]])
    return x


def theme_terms(theme: str, extra: list[str]) -> list[str]:
    """Return a theme's variables, its parents', the extra ones, then the department mean of each but EARLIER."""
    own = NODES[theme] + [c for p in PARENTS[theme] for c in NODES[p]] + extra
    return own + ["m_" + c for c in own if c != EARLIER]


def model_specs() -> list[tuple[str, list[str]]]:
    """One (name, terms) per theme: its variables, its parents' variables, department means; plus two direct models."""
    specs = [(theme, theme_terms(theme, [])) for theme in PARENTS]
    return specs + [(f"{theme}_directo", theme_terms(theme, [EARLIER])) for theme in ("Geography", "Identity")]


def fit(frame: pd.DataFrame, specs: list[tuple[str, list[str]]], r_script: Path, engine: str) -> pd.DataFrame:
    """Write the frame and spec to a temporary folder, run the R fitter with the engine, return its table."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        frame.to_csv(t / "d.csv", index=False)
        (t / "s.tsv").write_text("".join(f"{n}\t{','.join(v)}\n" for n, v in specs), encoding="utf-8")
        run_rscript(["Rscript", str(r_script), str(t / "d.csv"), str(t / "s.tsv"), str(t / "o.csv"), engine])
        out = pd.read_csv(t / "o.csv")
    finite(out[["estimado", "ee"]].to_numpy(), sum(len(v) for _, v in specs), "model estimates")
    return out


def subsets(depts: list[int], n_sub: int, drop: int, seed: int) -> list[tuple[int, ...]]:
    """n_sub distinct department triples to drop, drawn without repeats from all combinations (seed stream 2)."""
    combos = list(itertools.combinations(sorted(depts), drop))
    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(3)[2])
    pick = rng.choice(len(combos), n_sub, replace=False)
    return [combos[i] for i in sorted(pick)]


def summarise(main: pd.DataFrame, subs: list[pd.DataFrame], specs: list[tuple[str, list[str]]]) -> pd.DataFrame:
    """Keep each model's own variables; add 95% interval, label, sign-agreement share and the stability call."""
    own = {name: set(NODES[name.replace("_directo", "")]) for name, _ in specs}
    m = main[[t in own[mo] for mo, t in zip(main["modelo"], main["termino"], strict=True)]].copy()
    m["ic_inf"] = m["estimado"] - 1.959963984540054 * m["ee"]
    m["ic_sup"] = m["estimado"] + 1.959963984540054 * m["ee"]
    m["etiqueta"] = [LABEL[mo.replace("_directo", "")] + (" (directo, con emigración previa)" if "_directo" in mo
                     else "") for mo in m["modelo"]]
    agree = []
    for _, r in m.iterrows():
        signs = [np.sign(s.loc[(s["modelo"] == r["modelo"]) & (s["termino"] == r["termino"]), "estimado"].iloc[0])
                 for s in subs]
        agree.append(float(np.mean(np.array(signs) == np.sign(r["estimado"]))))
    m["signo_estable"] = agree
    m["estable"] = ((m["ic_inf"] > 0) | (m["ic_sup"] < 0)) & (m["signo_estable"] >= MIN_SIGN)
    return m.reset_index(drop=True)


def main(argv: list[str]) -> int:
    """CLI: dataset_csv geo_csv themes_json r_script out_csv; prints a one-line JSON summary."""
    given = arguments(argv, "data_csv geo_csv themes_json r_script out_csv")
    data_csv, geo_csv, themes_json, r_script, out_csv = (Path(a) for a in given)
    data = pd.read_csv(data_csv)
    frame = model_frame(data, pd.read_csv(geo_csv), load_config(themes_json))
    specs = model_specs()
    main_fit = fit(frame, specs, r_script, "gam")
    drops = subsets(sorted(frame["departamento"].unique().tolist()), N_SUB, DROP, SEED)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        subs = list(pool.map(lambda dr: fit(frame[~frame["departamento"].isin(dr)], specs, r_script, "bam"), drops))
    out = summarise(main_fit, subs, specs)
    out.to_csv(out_csv, index=False)
    print(json.dumps({"filas": len(out), "estables": int(out["estable"].sum())}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
