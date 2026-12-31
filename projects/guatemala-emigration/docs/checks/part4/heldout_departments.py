"""Held-out events against the winner's raw held-out predictions, per department; both maps (amendment 1 evidence)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

import pandas as pd

sys.path.insert(0, ".")
from src import part4_final as fn  # noqa: E402

name = json.load(open("sealed/part4/bakeoff_out/ganador.json"))["ganador"]
d = pd.concat([pd.read_parquet(f, columns=["dep", "ev", "py", name]) for f in plain_errors.files("sealed/part4/bakeoff", "fold_*.parquet")])
g = d.assign(exp=d[name] * d["py"]).groupby("dep")[["ev", "exp", "py"]].sum()
g["observado_sobre_esperado"] = g["ev"] / g["exp"]
print(f"winner: {name}; held-out events {d['ev'].sum():,.0f}, raw expected {g['exp'].sum():,.0f}")
print(g.round(2).to_string())
print("pooled 18-department map (a, b):", tuple(round(x, 4) for x in fn.pooled_map(name, fn.FOLDS_DIR)))
print("pre-registered 3-department map (a, b):", tuple(round(x, 4) for x in json.load(open("sealed/part4/probabilidades_prereg/resumen.json"))["mapa"]))
