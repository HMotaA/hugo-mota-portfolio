"""The short findings after the desk (M8 T-804, B-101): every number read from a results report file."""

import json
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from src.site_export import significant, write_json

PART2 = "reports/part2_models.csv"
SPATIAL = "reports/espacial/sensibilidad_espacial.csv"
BUDGET = "reports/budget/claims.csv"
TYPE_SHARES = "reports/tipos_municipios/cuotas.csv"
TYPE_PROFILES = "reports/tipos_municipios/perfiles.csv"
TYPE_SUMMARY = "reports/tipos_municipios/resumen.json"
PREDICTION = "reports/prediccion/comparacion.csv"
PART4 = "reports/probabilidades/resumen.json"
REMITTANCES = "reports/remesas/resumen.json"
READERS = "reports/extraction/scores.csv"
CLAIMS = {
    "dist_frontera_mx_km": "border",
    "Urban__urbana": "urban",
    "emig_previa_1992_2002_pct": "earlier",
    "Education": "education",
}
TOP_INPUTS = 3
READER_KEYS = ("qwen", "claude_blind")
N_ARGS = 2


def holm(p: list[float]) -> list[float]:
    """Return Holm-adjusted p-values in input order: ascending p times (m - rank), running maximum, capped at 1."""
    order = sorted(range(len(p)), key=lambda i: p[i])
    adjusted = [0.0] * len(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(p) - rank) * p[i]))
        adjusted[i] = running
    return adjusted


def holding(models: pd.DataFrame, spatial: pd.DataFrame, budget: pd.DataFrame) -> list[dict[str, Any]]:
    """Return the stable rows of the theme models (not "_directo"), ordered by Holm-adjusted p, smallest first.

    p is the two-sided normal p of estimado / ee, over every theme-model row; holm() adjusts them together.
    razon_odds_ic is the interval on the odds-ratio scale, from the unrounded log-odds bounds.
    z_espacial is estimado / ee of the same term in the same model with the spatial term. lecturas is [holds, of]
    of the budget claim CLAIMS names. Every float is rounded by significant().
    """
    rows = models[~models["modelo"].astype(str).str.endswith("_directo")].to_dict("records")
    adjusted = holm([math.erfc(abs(r["estimado"] / r["ee"]) / math.sqrt(2)) for r in rows])
    out: list[tuple[float, dict[str, Any]]] = []
    for r, h in zip(rows, adjusted, strict=True):
        if not bool(r["estable"]):
            continue
        sp = spatial[(spatial["modelo"] == r["modelo"]) & (spatial["termino"] == r["termino"])].iloc[0]
        claim = budget[budget["claim"] == CLAIMS[str(r["termino"])]].iloc[0]
        out.append(
            (
                h,
                {
                    "termino": str(r["termino"]),
                    "estimado": significant(r["estimado"]),
                    "ic": [significant(r["ic_inf"]), significant(r["ic_sup"])],
                    "razon_odds": significant(math.exp(r["estimado"])),
                    "razon_odds_ic": [significant(math.exp(r["ic_inf"])), significant(math.exp(r["ic_sup"]))],
                    "holm": significant(h),
                    "z_espacial": significant(sp["estimado"] / sp["ee"]),
                    "lecturas": [int(claim["holds"]), int(claim["of"])],
                },
            )
        )
    return [row for _, row in sorted(out, key=lambda x: x[0])]


def types(shares: pd.DataFrame, profiles: pd.DataFrame, summary: dict[str, Any]) -> dict[str, Any]:
    """Return the municipal types: k, stable, the development shares per type and the TOP_INPUTS inputs that differ.

    grupos has one row per type in type order (development rows only); diferencias holds the inputs with the largest
    absolute gap between type 2 and type 1 profiles, largest first (ties in file order).
    """
    dev = shares[shares["muestra"] == "desarrollo"].sort_values("tipo")
    prof = profiles.set_index("tipo")
    gap = (prof.loc[2] - prof.loc[1]).abs().sort_values(ascending=False, kind="stable")
    return {
        "k": int(summary["k"]),
        "estable": bool(summary["estable"]),
        "municipios": int(dev["municipios"].sum()),
        "grupos": [
            {
                "tipo": int(r["tipo"]),
                "municipios": int(r["municipios"]),
                "cuota": significant(r["cuota_2018"]),
                "ic": [significant(r["ic_inf"]), significant(r["ic_sup"])],
            }
            for _, r in dev.iterrows()
        ],
        "diferencias": [
            {"entrada": str(k), "tipo_1": significant(prof.loc[1, k]), "tipo_2": significant(prof.loc[2, k])}
            for k in gap.index[:TOP_INPUTS]
        ],
    }


def findings(root: Path) -> dict[str, Any]:
    """Return the six short findings: tipos, se_sostiene, prediccion, parte4, remesas and lectores."""
    doc = {n: json.loads((root / n).read_text(encoding="utf-8")) for n in (TYPE_SUMMARY, PART4, REMITTANCES)}
    pred = pd.read_csv(root / PREDICTION)
    best = pred.loc[pred["mejora_vs_b"].idxmax()]
    p4, rem = doc[PART4], doc[REMITTANCES]
    scores = pd.read_csv(root / READERS, comment="#").set_index("reader")
    return {
        "tipos": types(pd.read_csv(root / TYPE_SHARES), pd.read_csv(root / TYPE_PROFILES), doc[TYPE_SUMMARY]),
        "se_sostiene": holding(pd.read_csv(root / PART2), pd.read_csv(root / SPATIAL), pd.read_csv(root / BUDGET)),
        "prediccion": {
            "modelos": len(pred),
            "mejor": str(best["modelo"]),
            "mejora": significant(best["mejora_vs_b"]),
            "ic": [significant(best["ic_inf"]), significant(best["ic_sup"])],
            "supera": bool(pred["supera_b"].any()),
        },
        "parte4": {
            "eventos": int(p4["eventos_ventana"]),
            "persona_anios": int(p4["persona_anios_ventana"]),
            "ganador": str(p4["ganador"]),
        },
        "remesas": {k: int(rem[k]) for k in ("hogares_si", "hogares_no", "municipios", "municipios_mostrados")},
        "lectores": [
            {
                "lector": k,
                "celdas": int(scores.loc[k, "rep_eligible"]),
                "errores": int(scores.loc[k, "rep_wrong"]),
                "superior": significant(scores.loc[k, "rep_upper"]),
            }
            for k in READER_KEYS
        ],
    }


def main(argv: list[str]) -> int:
    """CLI: project_root out_dir; writes hallazgos.json and prints how many stable rows it holds."""
    if len(argv) != N_ARGS:
        raise ValueError(f"usage: site_findings <project_root> <out_dir>; got {len(argv)} arguments")
    data = findings(Path(argv[0]))
    write_json(data, Path(argv[1]) / "hallazgos.json")
    sys.stdout.write(json.dumps({"se_sostiene": len(data["se_sostiene"])}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
