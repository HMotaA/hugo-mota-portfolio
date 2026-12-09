# Brief B-012: second readings of the prediction comparison (exact-code brief: the rule is pre-registered)

## Goal
Create `src/summaries.py` exactly as written below. The tests in `tests/test_summaries.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_summaries.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or any file in `src/`.**

## Context
The Gaussian process (model e) has one length scale per input; the plan reads an input as important only if it ranks
in the top 3 by shortest length scale in at least 80% of the 18 folds. This file applies that rule and tabulates each
model's error per held-out department.

## File: `src/summaries.py` (copy exactly; end the file with a newline)
```python
"""Second readings of the prediction comparison: the GP length-scale rule (plan §5 (e)) and errors per department."""

import json
import sys
from pathlib import Path

import pandas as pd

TOP = 3
SHARE = 0.8


def length_scale_rule(notes: dict, run: str, top: int, share: float) -> pd.DataFrame:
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
    """Mean absolute error in points per held-out department and model, with the department's municipality count."""
    err = pred.assign(error=(100 * (pred["pred"] - pred["y"] / pred["n"])).abs())
    wide = err.pivot_table(index="departamento", columns="modelo", values="error", aggfunc="mean")
    wide.columns.name = None
    wide.insert(0, "municipios", err[err["modelo"] == "b"].groupby("departamento").size())
    return wide.reset_index()


def main(argv: list[str]) -> int:
    """CLI: prediction_dir; writes escalas_gp.csv and errores_departamento.csv into it."""
    d = Path(argv[0])
    notes = json.loads((d / "ajustes.json").read_text(encoding="utf-8"))
    rule = length_scale_rule(notes, "e", TOP, SHARE)
    rule.to_csv(d / "escalas_gp.csv", index=False)
    per_department(pd.read_csv(d / "predicciones.csv")).to_csv(d / "errores_departamento.csv", index=False)
    print(json.dumps({"se_leen": rule.loc[rule["se_lee"], "entrada"].tolist()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/summaries.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_summaries.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
