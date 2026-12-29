"""B-053: read the spatial stability refits and judge each model's own terms."""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src import part2 as p2

Z95 = 1.959963984540054
MAX_FAIL = 0.1
MIN_ARGS = 4
COLUMNS = ["modelo", "termino", "estimado", "ee", "ic_inf", "ic_sup", "signo_estable", "ajustes_ok",
           "ajustes_fallidos", "estable_espacial", "estable_parte2", "lectura"]


def load_refits(work: Path, grafo: str, modelos: list[str], n: int) -> tuple[pd.DataFrame, dict[str, int]]:
    """Successful refit estimates (modelo, termino, estimado, k) and failures per model; a missing refit is an error."""
    frames: list[pd.DataFrame] = []
    fails: dict[str, int] = {}
    for m in modelos:
        fails[m] = 0
        for k in range(n):
            out = work / grafo / m / f"{k:03d}.csv"
            if out.exists():
                t = pd.read_csv(out)
                frames.append(t.assign(k=k)[["modelo", "termino", "estimado", "k"]])
            elif out.with_suffix(".fail").exists():
                fails[m] += 1
            else:
                raise ValueError(f"refit missing: {grafo}/{m}/{k:03d}")
    empty = pd.DataFrame(columns=["modelo", "termino", "estimado", "k"])
    est = pd.concat(frames, ignore_index=True) if frames else empty
    return est, fails


def lectura(spatial: bool | None, part2_stable: bool) -> str:
    """Return the rule's reading: None means too many failed refits; a term not stable in Part 2 gets no reading."""
    if spatial is None:
        return "no evaluable"
    if not part2_stable:
        return ""
    return "se mantiene" if spatial else "cambia"


def stability(full: pd.DataFrame, refits: pd.DataFrame, fails: dict[str, int], part2: pd.DataFrame,
              n: int) -> pd.DataFrame:
    """One row per model and own term, in full's order, with the COLUMNS of the rule."""
    m = full[[t in p2.NODES[mm] for mm, t in zip(full["modelo"], full["termino"], strict=True)]]
    m = m[[mm in fails for mm in m["modelo"]]].reset_index(drop=True)
    stable2 = {(r.modelo, r.termino): bool(r.estable) for r in part2.itertuples()}
    rows: list[dict[str, Any]] = []
    for r in m.itertuples():
        s = refits.loc[(refits["modelo"] == r.modelo) & (refits["termino"] == r.termino), "estimado"].to_numpy()
        share = float(np.mean(np.sign(s) == np.sign(r.estimado))) if len(s) else float("nan")
        lo, hi = r.estimado - Z95 * r.ee, r.estimado + Z95 * r.ee
        part2_stable = stable2[(r.modelo, r.termino)]
        spatial = None if fails[r.modelo] > MAX_FAIL * n else bool((lo > 0 or hi < 0) and share >= p2.MIN_SIGN)
        rows.append({"modelo": r.modelo, "termino": r.termino, "estimado": r.estimado, "ee": r.ee,
                     "ic_inf": lo, "ic_sup": hi, "signo_estable": share, "ajustes_ok": len(s),
                     "ajustes_fallidos": fails[r.modelo],
                     "estable_espacial": pd.NA if spatial is None else spatial, "estable_parte2": part2_stable,
                     "lectura": lectura(spatial, part2_stable)})
    out = pd.DataFrame(rows, columns=COLUMNS)
    out["estable_espacial"] = out["estable_espacial"].astype("boolean")
    return out


def summary(t: pd.DataFrame) -> dict[str, Any]:
    """Count for one graph: terms, Part 2 stable, spatially stable, held, changed, not assessable, failed refits."""
    per_model = t.drop_duplicates("modelo")["ajustes_fallidos"]
    return {"terminos": len(t), "estables_parte2": int(t["estable_parte2"].sum()),
            "estables_espaciales": int(t["estable_espacial"].fillna(False).sum()),
            "se_mantiene": int((t["lectura"] == "se mantiene").sum()), "cambia": int((t["lectura"] == "cambia").sum()),
            "no_evaluable": int((t["lectura"] == "no evaluable").sum()), "ajustes_fallidos": int(per_model.sum())}


def main(argv: list[str]) -> int:
    """CLI: work_dir part2_csv out_dir grafo=full_csv ...; writes estabilidad_{grafo}.csv and resumen.json."""
    if len(argv) < MIN_ARGS:
        raise ValueError("expected at least 4 arguments")
    work, part2_csv, out_dir = Path(argv[0]), Path(argv[1]), Path(argv[2])
    modelos = [name for name, _ in p2.model_specs()[:10]]
    part2 = pd.read_csv(part2_csv)
    out_dir.mkdir(parents=True, exist_ok=True)
    res: dict[str, Any] = {}
    for arg in argv[3:]:
        grafo, _, full_csv = arg.partition("=")
        refits, fails = load_refits(work, grafo, modelos, p2.N_SUB)
        t = stability(pd.read_csv(full_csv), refits, fails, part2, p2.N_SUB)
        t.to_csv(out_dir / f"estabilidad_{grafo}.csv", index=False)
        res[grafo] = summary(t)
    report_text = json.dumps(res, indent=1, sort_keys=True, allow_nan=False)
    (out_dir / "resumen.json").write_text(report_text + "\n", encoding="utf-8")
    print(json.dumps(res))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
