"""Publish Part 4's promised Brier scores and reliability curves from the sealed bake-off aggregates (prereg-part4 §3).

Usage: python scripts/part4_scores.py [SOURCE_DIR] [OUT_DIR]. No model is refitted. A reliability group must hold at
least 1,000 person-years and 10 departures (docs/rule-suppression.md); the script stops otherwise.
"""

import sys
from pathlib import Path

import pandas as pd

SOURCE, OUT = "sealed/part4/bakeoff_out", "reports/part4_comparacion"
MIN_PERSON_YEARS, MIN_EVENTS = 1000, 10
SCORES = {"log_loss": 6, "brier": 7, "pendiente": 3, "intercepto": 3}


def main(argv: list[str]) -> int:
    """Write puntajes.csv and fiabilidad.csv, rounded."""
    source, out = Path(argv[0] if argv else SOURCE), Path(argv[1] if len(argv) > 1 else OUT)
    scores = pd.read_csv(source / "comparacion.csv")
    curve = pd.read_csv(source / "fiabilidad.csv")
    used = scores.sort_values("version").drop_duplicates("modelo", keep="last").set_index("modelo")["version"]
    curve["version"] = curve["modelo"].map(used)  # the curve is drawn after the map wherever one was fitted
    curve["salidas"] = (curve["persona_anios"] * curve["tasa_observada"]).round().astype(int)
    if (curve["persona_anios"] < MIN_PERSON_YEARS).any() or (curve["salidas"] < MIN_EVENTS).any():
        raise ValueError("a reliability group is under the suppression limits")
    curve["pct_predicho"] = (100 * curve["p_media"]).round(4)
    curve["pct_observado"] = (100 * curve["tasa_observada"]).round(4)
    curve["persona_anios"] = curve["persona_anios"].astype(int)
    curve["grupo"] = curve["decil"] + 1
    out.mkdir(parents=True, exist_ok=True)
    scores.round(SCORES).to_csv(out / "puntajes.csv", index=False)
    cols = ["modelo", "version", "grupo", "persona_anios", "salidas", "pct_predicho", "pct_observado"]
    curve[cols].to_csv(out / "fiabilidad.csv", index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
