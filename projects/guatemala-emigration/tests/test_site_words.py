"""Numbers typed into the site's sentences, each recomputed from the published file it comes from."""

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def words(name: str) -> str:
    """Return a file as one line."""
    return " ".join((ROOT / name).read_text(encoding="utf-8").split())


def _passes(row: dict) -> bool:
    """Whether a sealed answer passed every automatic check that applies to its kind."""
    if not row["valid"] or row["wording"] or row["suppressed"]:
        return False
    if row["kind"].startswith("trap"):
        return bool(row["refused"])
    number = row["number_found"] or row["kind"] not in ("numeric", "scan")
    return bool(row["answered"] and row["cited"] and number)


def test_desk_line_counts_the_answers_that_passed() -> None:
    rows = json.loads((ROOT / "results/agent/sealed.json").read_text(encoding="utf-8"))["rows"]
    good = sum(_passes(r) for r in rows)
    text = words("site/src/desk/DeskTickets.tsx")
    assert f"the {good} of {len(rows)} answers" in text
    assert f"The {len(rows) - good} that failed" in text


def test_gap_map_note_states_the_model_s_slope_and_coverage() -> None:
    slope = pd.read_csv(ROOT / "reports/prediccion/puntajes.csv").set_index("modelo").loc["c", "pendiente"]
    groups = json.loads((ROOT / "reports/gap_map_resumen.json").read_text(encoding="utf-8"))["por_conjunto"]
    flags = groups["desarrollo"]["marca"]
    dev = 100 * flags["ninguno"] / sum(flags.values())
    test = 100 * pd.read_csv(ROOT / "reports/prueba/puntajes.csv").set_index("modelo").loc["c", "cobertura_90"]
    assert f"slope is {slope:.2f} (limits 0.8 to 1.2)" in words("site/src/map/FigureTables.tsx")
    for page in ("site/src/map/FigureTables.tsx", "docs/results-part3-municipios.md"):  # D-40: the shown ones only
        covered = r"covered ([\d.]+)% of development(?: municipalities)? and ([\d.]+)% of the 63 test"
        found = re.search(covered, words(page))
        assert found, page
        assert (float(found[1]), float(found[2])) == (round(dev, 1), round(test, 1)), page


def test_limits_state_the_undercount_range_of_the_readme() -> None:
    """tests/test_cluster_intervals.py ties the README's range to the undercount script."""
    assert "miss 37% to 57% of the matching arrivals" in words("site/src/limits/Limits.tsx")
    assert "37% to 57%" in words("README.md")
