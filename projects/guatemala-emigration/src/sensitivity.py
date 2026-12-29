"""The three promised sensitivity runs on Part 2's theme models and Part 1's comparison (docs/rule-sensitivity.md)."""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from src import compare, part2
from src.cli import arguments

TARGET = "hogares_emig_2008_2018"
BAR = "supera_b"
ROUND_MODELS = {"estimado": 4, "ic_inf": 4, "ic_sup": 4, "publicado": 4, "publicado_inf": 4, "publicado_sup": 4}
ROUND_GAINS = {"mejora_vs_b": 2, "ic_inf": 2, "ic_sup": 2, "publicado": 2, "publicado_inf": 2, "publicado_sup": 2}
ROUND_SCORES = {"mae_municipio": 2, "mae_hogar": 2, "pendiente": 2, "cobertura_90": 3}
MODEL_COLS = [
    "corrida",
    "modelo",
    "termino",
    "estimado",
    "ic_inf",
    "ic_sup",
    "signo_estable",
    "estable",
    "publicado",
    "publicado_inf",
    "publicado_sup",
    "cambio",
    "motivo",
    "se_movio",
]
GAIN_COLS = [
    "corrida",
    "modelo",
    "mejora_vs_b",
    "ic_inf",
    "ic_sup",
    "supera_b",
    "publicado",
    "publicado_inf",
    "publicado_sup",
    "cambio",
    "motivo",
    "se_movio",
]


def variants(data: pd.DataFrame, parents: set[int]) -> dict[str, pd.DataFrame]:
    """Return the four input tables by run name; the target column always keeps the name the models read."""
    return {
        "base": data.copy(),
        "sin_divididos": data[~data["muni_2002"].isin(parents)].reset_index(drop=True),
        "ventana_2009": data.assign(**{TARGET: data["hogares_emig_2009_2018"]}),
        "cota_superior": data.assign(**{TARGET: data["hogares_emig_cota_sup"]}),
    }


def run_variant(frame: pd.DataFrame, inputs: list[str]) -> dict[str, pd.DataFrame]:
    """Run both published pipelines on one table in a temporary folder; return models, scores and gains only."""
    geo, themes, glmm, glmm_pred, neighbours = inputs
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        frame.to_csv(t / "datos.csv", index=False)
        part2.main([str(t / "datos.csv"), geo, themes, glmm, str(t / "modelos.csv")])
        compare.main([str(t / "datos.csv"), geo, themes, glmm_pred, neighbours, str(t / "pred")])
        return {
            "modelos": pd.read_csv(t / "modelos.csv"),
            "puntajes": pd.read_csv(t / "pred" / "puntajes.csv"),
            "comparacion": pd.read_csv(t / "pred" / "comparacion.csv"),
        }


def check_control(got: dict[str, pd.DataFrame], published: dict[str, Path]) -> None:
    """Raise ValueError unless the control run gives every published number, at the decimals it was published with."""
    places: dict[str, dict[str, int]] = {"modelos": {}, "puntajes": ROUND_SCORES, "comparacion": ROUND_GAINS}
    for name, path in published.items():
        shown, mine = pd.read_csv(path), got[name]
        if shown.shape != mine.shape or list(shown.columns) != list(mine.columns):
            raise ValueError(f"control run: {name} has another shape than {path}")
        for col in shown.columns:
            if pd.api.types.is_float_dtype(shown[col]):
                limit = 0.5 * 10.0 ** -places[name].get(col, 6) + 1e-9
                same = (shown[col] - mine[col]).abs() <= limit
            else:
                same = shown[col] == mine[col]
            if not same.all():
                raise ValueError(f"control run: {name}, column {col} differs from {path}")


def changes(new: pd.DataFrame, base: pd.DataFrame, keys: list[str], value: str) -> pd.DataFrame:
    """Put the published estimate beside each row and say whether the finding changed, why, and whether it moved."""
    old = base[[*keys, value, "ic_inf", "ic_sup", *([BAR] if BAR in base else [])]].rename(
        columns={value: "publicado", "ic_inf": "publicado_inf", "ic_sup": "publicado_sup", BAR: "publicado_supera"}
    )
    out = new.merge(old, on=keys, how="left", validate="one_to_one")
    clear = (out["ic_inf"] > 0) | (out["ic_sup"] < 0)
    clear_old = (out["publicado_inf"] > 0) | (out["publicado_sup"] < 0)
    tests = {"signo": np.sign(out[value]) != np.sign(out["publicado"]), "intervalo": clear != clear_old}
    if BAR in out:
        tests["umbral"] = out[BAR] != out["publicado_supera"]
    out["motivo"] = ["+".join(k for k, t in tests.items() if t.iloc[i]) for i in range(len(out))]
    out["cambio"] = out["motivo"] != ""
    out["se_movio"] = (out[value] - out["publicado"]).abs() > 0.5 * out["publicado"].abs()
    return out


def main(argv: list[str]) -> int:
    """CLI: data crosswalk geo themes glmm glmm_pred neighbours models_csv scores_csv gains_csv out_dir."""
    data, crosswalk, geo, themes, glmm, glmm_pred, neighbours, models_csv, scores_csv, gains_csv, out_dir = arguments(
        argv, "data crosswalk geo themes glmm glmm_pred neighbours models_csv scores_csv gains_csv out_dir"
    )
    inputs = [geo, themes, glmm, glmm_pred, neighbours]
    parents = set(pd.read_csv(crosswalk)["cod_padre_2018"])
    published = {"modelos": Path(models_csv), "puntajes": Path(scores_csv), "comparacion": Path(gains_csv)}
    tables = variants(pd.read_csv(data), parents)
    base = run_variant(tables.pop("base"), inputs)
    check_control(base, published)
    models, gains, scores = [], [], [base["puntajes"].assign(corrida="base")]
    for name, frame in tables.items():
        got = run_variant(frame, inputs)
        models.append(changes(got["modelos"], base["modelos"], ["modelo", "termino"], "estimado").assign(corrida=name))
        gains.append(changes(got["comparacion"], base["comparacion"], ["modelo"], "mejora_vs_b").assign(corrida=name))
        scores.append(got["puntajes"].assign(corrida=name))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    m, g, s = (pd.concat(x, ignore_index=True) for x in (models, gains, scores))
    m[MODEL_COLS].round(ROUND_MODELS).to_csv(out / "modelos_tema.csv", index=False)
    g[GAIN_COLS].round(ROUND_GAINS).to_csv(out / "comparacion.csv", index=False)
    s[["corrida", *[c for c in s.columns if c != "corrida"]]].round(ROUND_SCORES).to_csv(
        out / "puntajes.csv", index=False
    )
    print(json.dumps({"cambios_modelos": int(m["cambio"].sum()), "cambios_mejoras": int(g["cambio"].sum())}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
