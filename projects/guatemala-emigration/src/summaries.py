"""Second readings of the prediction comparison: the GP length-scale rule (plan §5 (e)) and errors per department."""

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from src.cli import arguments

TOP = 3
SHARE = 0.8


def length_scale_rule(notes: dict[str, Any], run: str, top: int, share: float) -> pd.DataFrame:
    """Per input: folds where it ranks in the top `top` by 1 / length scale, and whether that share reaches `share`."""
    counts: dict[str, int] = {}
    for fold in sorted(notes):
        ls = notes[fold][run]["length_scales"]
        for name in ls:
            counts.setdefault(name, 0)
        for name in sorted(ls, key=lambda k: (ls[k], k))[:top]:
            counts[name] += 1
    n = len(notes)
    out = pd.DataFrame({"entrada": list(counts), "pliegues_top": list(counts.values())})
    out["proporcion"] = out["pliegues_top"] / n
    out["se_lee"] = out["proporcion"] >= share
    return out.sort_values(["pliegues_top", "entrada"], ascending=[False, True]).reset_index(drop=True)


def per_department(pred: pd.DataFrame) -> pd.DataFrame:
    """Mean absolute error in points per held-out department and model, with the department's municipality count.

    Raises ValueError on a missing count: the published predictions blank the hidden ones (D-35), and a mean that
    skips them is another number.
    """
    if pred[["pred", "y", "n"]].isna().any(axis=None):
        raise ValueError("per_department: a prediction or count is missing; run it on the complete predictions")
    err = pred.assign(error=(100 * (pred["pred"] - pred["y"] / pred["n"])).abs())
    wide = err.pivot_table(index="departamento", columns="modelo", values="error", aggfunc="mean")
    wide.columns.name = None
    wide.insert(0, "municipios", err[err["modelo"] == "b"].groupby("departamento").size())
    return wide.reset_index()


def main(argv: list[str]) -> int:
    """CLI: prediction_dir; writes escalas_gp.csv and errores_departamento.csv into it."""
    (prediction_dir,) = arguments(argv, "prediction_dir")
    d = Path(prediction_dir)
    notes = json.loads((d / "ajustes.json").read_text(encoding="utf-8"))
    rule = length_scale_rule(notes, "e", TOP, SHARE)
    rule.to_csv(d / "escalas_gp.csv", index=False)
    per_department(pd.read_csv(d / "predicciones.csv")).to_csv(d / "errores_departamento.csv", index=False)
    print(json.dumps({"se_leen": rule.loc[rule["se_lee"], "entrada"].tolist()}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
