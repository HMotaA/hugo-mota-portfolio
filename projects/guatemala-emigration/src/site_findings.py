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
SPATIAL_KNN5 = "reports/espacial_knn5/sensibilidad_espacial.csv"
BUDGET = "reports/budget/claims.csv"
TYPE_SHARES = "reports/tipos_municipios/cuotas.csv"
TYPE_PROFILES = "reports/tipos_municipios/perfiles.csv"
TYPE_SUMMARY = "reports/tipos_municipios/resumen.json"
TYPE_RATIO = "reports/tipos_municipios/razon.json"
PREDICTION = "reports/prediccion/comparacion.csv"
DETECTABLE = "reports/prediccion/mde.json"
PART4 = "reports/probabilidades/resumen.json"
PART4_COEFFICIENTS = "docs/checks/part4-variance/coeficientes_modelo.csv"  # the corrected fit
MUNICIPAL_INPUTS = 12
REMITTANCES = "reports/remesas/resumen.json"
READERS = "reports/extraction/scores.csv"
DOCUMENTS = (TYPE_SUMMARY, TYPE_RATIO, DETECTABLE, PART4, REMITTANCES)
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


def spatial_z(spatial: pd.DataFrame, row: dict[Any, Any]) -> float:
    """Return estimado / ee of the row's term in the row's model with a spatial term, rounded by significant()."""
    sp = spatial[(spatial["modelo"] == row["modelo"]) & (spatial["termino"] == row["termino"])].iloc[0]
    return significant(sp["estimado"] / sp["ee"])


def holding(
    models: pd.DataFrame, spatial: pd.DataFrame, knn5: pd.DataFrame, budget: pd.DataFrame
) -> list[dict[str, Any]]:
    """Return the stable rows of the theme models (not "_directo"), ordered by Holm-adjusted p, smallest first.

    p is the two-sided normal p of estimado / ee, over every theme-model row; holm() adjusts them together.
    razon_odds_ic is the interval on the odds-ratio scale, from the unrounded log-odds bounds.
    z_espacial and z_espacial_knn5 are spatial_z() on the Delaunay and the k = 5 neighbour graph. lecturas is
    [holds, of] of the budget claim CLAIMS names. Every float is rounded by significant().
    """
    rows = models[~models["modelo"].astype(str).str.endswith("_directo")].to_dict("records")
    adjusted = holm([math.erfc(abs(r["estimado"] / r["ee"]) / math.sqrt(2)) for r in rows])
    out: list[tuple[float, dict[str, Any]]] = []
    for r, h in zip(rows, adjusted, strict=True):
        if not bool(r["estable"]):
            continue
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
                    "z_espacial": spatial_z(spatial, r),
                    "z_espacial_knn5": spatial_z(knn5, r),
                    "lecturas": [int(claim["holds"]), int(claim["of"])],
                },
            )
        )
    return [row for _, row in sorted(out, key=lambda x: x[0])]


def types(
    shares: pd.DataFrame, profiles: pd.DataFrame, summary: dict[str, Any], ratio: dict[str, Any]
) -> dict[str, Any]:
    """Return the municipal types: k, stable, the development shares per type and the TOP_INPUTS inputs that differ.

    grupos has one row per type in type order (development rows only); diferencias holds the inputs with the largest
    absolute gap between type 2 and type 1 profiles, largest first (ties in file order). razon is type 2's share over
    type 1's, with its interval over resampled departments and [type 2 higher, departments with both types].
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
        "razon": {
            "valor": float(ratio["razon"]),
            "ic": [float(x) for x in ratio["ic"]],
            "departamentos": [int(ratio["tipo_2_mayor"]), int(ratio["departamentos_con_ambos"])],
        },
    }


def urban_holm(coefficients: pd.DataFrame) -> float:
    """Return the urban share's Holm-adjusted p among Part 4's municipal inputs, the last MUNICIPAL_INPUTS rows."""
    rows = coefficients.tail(MUNICIPAL_INPUTS).to_dict("records")
    adjusted = holm([math.erfc(abs(r["estimado"] / r["ee"]) / math.sqrt(2)) for r in rows])
    return significant(adjusted[[r["termino"] for r in rows].index("Urban__urbana")])


def findings(root: Path) -> dict[str, Any]:
    """Return the six short findings: tipos, se_sostiene, prediccion, parte4, remesas and lectores."""
    doc = {n: json.loads((root / n).read_text(encoding="utf-8")) for n in DOCUMENTS}
    pred = pd.read_csv(root / PREDICTION)
    best = pred.loc[pred["mejora_vs_b"].idxmax()]
    p4, rem = doc[PART4], doc[REMITTANCES]
    detectable = [float(m["mde"]) for m in doc[DETECTABLE]["modelos"].values()]
    scores = pd.read_csv(root / READERS, comment="#").set_index("reader")
    return {
        "tipos": types(
            pd.read_csv(root / TYPE_SHARES), pd.read_csv(root / TYPE_PROFILES), doc[TYPE_SUMMARY], doc[TYPE_RATIO]
        ),
        "se_sostiene": holding(*(pd.read_csv(root / n) for n in (PART2, SPATIAL, SPATIAL_KNN5, BUDGET))),
        "prediccion": {
            "modelos": len(pred),
            "mejor": str(best["modelo"]),
            "mejora": significant(best["mejora_vs_b"]),
            "ic": [significant(best["ic_inf"]), significant(best["ic_sup"])],
            "supera": bool(pred["supera_b"].any()),
            "detecta": [round(min(detectable), 2), round(max(detectable), 2)],
        },
        "parte4": {
            "eventos": int(p4["eventos_ventana"]),
            "persona_anios": int(p4["persona_anios_ventana"]),
            "ganador": str(p4["ganador"]),
            "urbana_holm": urban_holm(pd.read_csv(root / PART4_COEFFICIENTS)),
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
