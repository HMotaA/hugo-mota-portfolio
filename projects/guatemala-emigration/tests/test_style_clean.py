"""Style debt (M9, from brief B-119): a cleared module has no ruff finding, and every exemption in it says why."""

import importlib
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import quality_ratchet as qr  # noqa: E402

CLEARED: list[str] = [
    "compare",
    "dagchecks",
    "dataset",
    "emigrant_tables",
    "gap_map",
    "geo2018",
    "gmm_full_check",
    "household_assets",
    "household_types_run",
    "knn_graph",
    "lca",
    "lookalikes",
    "lookalikes_run",
    "mde",
    "part2",
    "part4_bakeoff",
    "part4_final",
    "part4_locked",
    "part4_outputs",
    "part4_robust",
    "part4_tables",
    "person_years",
    "predict_ml_posthoc",
    "rebuild",
    "remittances",
    "residual_checks",
    "rlog",
    "seed_check",
    "spatial",
    "spatial_refits",
    "spatial_stability",
    "step9",
    "summaries",
    "suppress",
    "target2018",
    "types_muni",
]
# The only rules a cleared module may exempt: a command's one result line, a long list of explicit inputs, SQL built
# from our own constants, and the call to our own R scripts.
EXEMPT = {"T201", "PLR0913", "S608", "S603"}
# Limits and codes that B-119 onwards gave a name: the values the published results were computed with.
PINS: dict[str, dict[str, float]] = {
    "compare": {"SLOPE_MIN": 0.8, "SLOPE_MAX": 1.2, "COVER_MIN": 0.80, "COVER_MAX": 0.97},
    "dagchecks": {"MIN_POWER": 0.8},
    "emigrant_tables": {"FIRST_YEAR": 2008, "SPLIT_YEAR": 2012, "LAST_YEAR": 2018, "NOT_DECLARED": 9999},
    "gap_map": {"N_ARGS": 4},
    "gmm_full_check": {"HIGH_TYPE": 2, "N_ARGS": 6},
    "knn_graph": {"FAR_KM": 100},
    "lookalikes": {"RURAL": 2},
    "part2": {"MIN_SIGN": 0.8},
    "part4_outputs": {"N_ARGS": 8},
    "part4_robust": {"N_ARGS": 10},
    "remittances": {"NO": 2, "N_ARGS": 4},
    "residual_checks": {"ALPHA": 0.05},
    "seed_check": {"SLOPE_MIN": 0.8, "SLOPE_MAX": 1.2, "COVER_MIN": 0.80, "COVER_MAX": 0.97},
    "spatial": {"ALPHA": 0.05},
    "spatial_refits": {"MIN_ARGS": 7},
    "spatial_stability": {"MIN_ARGS": 4},
    "suppress": {"INFEASIBLE": 2, "UNBOUNDED": 3, "N_ARGS": 3},
}


@pytest.fixture(scope="module")
def findings() -> dict[str, dict[str, int]]:
    """Ruff findings per file and rule, as the ratchet counts them."""
    pytest.importorskip("ruff")
    found = qr.collect("ruff", ROOT)
    assert isinstance(found, dict)
    return found


@pytest.mark.parametrize("name", CLEARED)
def test_module_has_no_style_finding(name: str, findings: dict[str, dict[str, int]]) -> None:
    """No ruff finding is left, under the project's full rule set."""
    assert findings.get(f"src/{name}.py", {}) == {}


@pytest.mark.parametrize("name", CLEARED)
def test_every_exemption_says_why(name: str) -> None:
    """Each noqa names one allowed rule and gives a reason; a bare or a new kind of exemption fails."""
    text = (ROOT / "src" / f"{name}.py").read_text(encoding="utf-8")
    assert "ruff: noqa" not in text
    for line in (x for x in text.splitlines() if "noqa" in x):
        found = re.search(r"  # noqa: ([A-Z]+[0-9]+) - (\S.{10,})$", line)
        assert found is not None, line
        assert found.group(1) in EXEMPT, line


@pytest.mark.parametrize("name", [m for m in CLEARED if m in PINS])
def test_named_limits_keep_their_values(name: str) -> None:
    """A named limit holds the number it replaced."""
    module = importlib.import_module(f"src.{name}")
    assert {k: getattr(module, k) for k in PINS[name]} == PINS[name]
