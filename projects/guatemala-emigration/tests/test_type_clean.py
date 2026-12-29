"""Type debt (M9, briefs B-113 to B-118): each cleared module has no mypy finding and no `type: ignore` hiding one."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import quality_ratchet as qr  # noqa: E402

CLEARED: list[str] = [
    "compare",
    "dagchecks",
    "gap_map",
    "geo2018",
    "gmm_full_check",
    "gmm_types",
    "household_assets",
    "household_types",
    "household_types_run",
    "lca",
    "lookalikes_run",
    "mde",
    "part2",
    "part4_bakeoff",
    "part4_data",
    "part4_final",
    "part4_folds",
    "part4_ml",
    "part4_outputs",
    "part4_robust",
    "part4_score",
    "part4_tables",
    "person_years",
    "predict_base",
    "predict_ml",
    "predict_ml_posthoc",
    "residual_checks",
    "rlog",
    "seed_check",
    "spatial",
    "spatial_refits",
    "spatial_stability",
    "step9",
    "summaries",
    "suppress",
    "themes",
]


@pytest.fixture(scope="module")
def findings() -> dict[str, dict[str, int]]:
    """Mypy findings per file and rule, as the ratchet counts them."""
    pytest.importorskip("mypy")
    found = qr.collect("mypy", ROOT)
    assert isinstance(found, dict)
    return found


@pytest.mark.parametrize("name", CLEARED)
def test_module_has_no_type_finding(name: str, findings: dict[str, dict[str, int]]) -> None:
    """The module is typed, not silenced."""
    assert findings.get(f"src/{name}.py", {}) == {}
    assert "type: ignore" not in (ROOT / "src" / f"{name}.py").read_text(encoding="utf-8")
