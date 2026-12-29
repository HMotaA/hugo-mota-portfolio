"""Planted failures for the scripts of docs/checks that fill the fit gate's table or read a verdict (M10)."""

import csv
import importlib.util
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / "docs/checks"
TABLE = CHECKS / "fit-audit/fits.csv"


def load(path: str) -> ModuleType:
    """Load one script; the checks reuse file names, so nothing it imports from its folder may stay loaded."""
    modules, folders = set(sys.modules), list(sys.path)
    sys.path.insert(0, str((CHECKS / path).parent))
    try:
        spec = importlib.util.spec_from_file_location("guard_" + re.sub(r"\W", "_", path), CHECKS / path)
        assert spec is not None
        assert spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = folders
        for name in set(sys.modules) - modules:
            if str(CHECKS) in str(Path(getattr(sys.modules[name], "__file__", None) or "/").resolve()):
                del sys.modules[name]
    return module


@pytest.fixture(autouse=True)
def _from_the_project_root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)


def table() -> pd.DataFrame:
    return pd.read_csv(TABLE, dtype=str, keep_default_na=False)


def gate(rows: pd.DataFrame, folder: Path) -> tuple[int, str]:
    """Run the fit gate on a table with the options of .gates."""
    path = folder / "fits.csv"
    rows.to_csv(path, index=False)
    line = next(x for x in (ROOT / ".gates").read_text(encoding="utf-8").splitlines() if "scripts/fit_gate.py" in x)
    options = shlex.split(line)[3:]
    done = subprocess.run(  # noqa: S603
        [sys.executable, "scripts/fit_gate.py", str(path), *options], capture_output=True, text=True, check=False
    )
    return done.returncode, done.stdout + done.stderr


# --- fit-audit: the number of variances of a model


def test_a_dropped_variance_is_seen_after_the_counts_are_made_again(tmp_path: Path) -> None:
    collect, t = load("fit-audit/collect.py"), table()
    cut = t.drop(index=t.index[(t["fit_id"] == "P2-allthemes") & (t["component"] == "dep")])
    assert len(cut) == len(t) - 1
    cut["variances"] = collect.variances(cut.drop(columns="variances")).astype(str)
    code, said = gate(cut, tmp_path)
    assert code == 1
    assert "P2-allthemes: the model has 2 variance(s) and the table has 1" in said


def test_the_design_gives_the_published_count_of_every_fit() -> None:
    t = table()
    got = load("fit-audit/collect.py").variances(t.drop(columns="variances"))
    assert got.astype(str).tolist() == list(t["variances"])


def test_a_program_that_nobody_described_has_no_count() -> None:
    new = pd.DataFrame({"fit_id": ["NEW-1"], "tool": ["a new program"], "component": ["dep"]})
    with pytest.raises(ValueError, match=r"NEW-1.*a new program"):
        load("fit-audit/collect.py").variances(new)


# --- finding3: two programs that disagree


@pytest.mark.parametrize(("sd", "gap", "agree"), [(0.49, 0.0, True), (0.31, 0.0, False), (0.49, 5.0, False)])
def test_two_programs_that_differ_fail_the_gate(
    sd: float, gap: float, agree: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    hier = load("finding3/hier.py")
    monkeypatch.setattr(hier, "check", lambda _: (np.log([0.31, sd, 0.71]), -gap))
    rows = pd.DataFrame(hier.gate_rows("H", 1, np.log([0.31, 0.49, 0.71]), 0.0, {}))
    t = table()
    planted = pd.concat([t[t["fit_id"] != "F3-H-fold-01"], rows[t.columns]])
    code, said = gate(planted, tmp_path)
    assert (code == 0) is agree, said
    assert agree or "F3-H-fold-01" in said


# --- external-validation: a source without one of the departments


def test_a_source_without_a_department_stops() -> None:
    v = load("external-validation/validate.py")
    s = v.read_sources()
    first = s.index[(s["id"] == "returns_us_2017") & s["area"].str.match(r"^1 ")]
    assert len(first) == 1
    with pytest.raises(ValueError, match="returns_us_2017"):
        v.departments(s.drop(index=first))


def test_a_missing_value_has_no_verdict() -> None:
    v = load("external-validation/validate.py")
    x = np.arange(18.0)
    with pytest.raises(ValueError, match="missing"):
        v.intervals(x, np.r_[np.nan, x[1:]])
    with pytest.raises(ValueError, match="no reading"):
        v.reading_rank({"rho": np.nan, "boot_lo": 0.1, "bw_lo": 0.1})


# --- part4-jackknife and part4-coverage: rows for the fit gate


def test_the_rows_of_part4_jackknife_state_their_variances() -> None:
    rows_of = load("part4-jackknife/rows.py").rows_of
    assert [r["variances"] for r in rows_of("P4J-main", [0.6, 0.8], [0.6, 0.8], "m", "")] == [2, 2]
    assert [r["variances"] for r in rows_of("P4J-slope-Age", [0.6, 0.8, 0.1], [0.6, 0.8, 0.1], "m", "")] == [3] * 3


@pytest.mark.parametrize(
    ("name", "mine", "other"),
    [
        ("P4J-slope-Age", [0.6, 0.8], [0.6, 0.8]),
        ("P4J-main", [0.6, 0.8], [0.6]),
        ("P4J-main", [0.6, float("nan")], [0.6, 0.8]),
    ],
)
def test_part4_jackknife_stops_without_a_variance(name: str, mine: list[float], other: list[float]) -> None:
    with pytest.raises(ValueError, match=name):
        load("part4-jackknife/rows.py").rows_of(name, mine, other, "m", "")


def confirmed(slope: str, sds: list[float], exact: list[float]) -> dict[str, object]:
    return {"slope": slope, "sds": sds, "exact_sds": exact, "score": 1.0, "exact_score": 1.0}


def test_the_rows_of_part4_coverage_state_their_variances() -> None:
    pytest.importorskip("numba")
    gate_rows = load("part4-coverage/confirm.py").gate_rows
    columns = list(table().columns)
    full = gate_rows(confirmed("none", [0.6, 0.8], [0.6, 0.8]), columns)
    assert [r["variances"] for r in full] == ["2", "2"]
    assert [r["variances"] for r in gate_rows(confirmed("Age", [0.6, 0.8, 0.1], [0.6, 0.8, 0.1]), columns)] == ["3"] * 3
    for sds, exact in (([0.6, 0.8], [0.6, 0.8]), ([0.6, 0.8, 0.1], [0.6, 0.8]), ([0.6, 0.8, float("nan")], [1.0] * 3)):
        with pytest.raises(ValueError, match="P4C-slope-Age"):
            gate_rows(confirmed("Age", sds, exact), columns)


# --- part3-lean: the proof covers every sentence


def test_every_sentence_of_part3_lean_has_a_proof_row() -> None:
    def sentences(name: str) -> set[str]:
        with (CHECKS / "part3-lean" / name).open(encoding="utf-8", newline="") as f:
            return {r["sentence"] for r in csv.DictReader(f)}

    assert sentences("proof.csv") == sentences("verdicts.csv") == {f"S{i}" for i in range(1, 24)}


def test_the_added_proof_rows_quote_the_published_tables() -> None:
    p = pd.read_csv(CHECKS / "part3-lean/proof.csv").set_index("number")["published"]
    ratio = json.loads((ROOT / "reports/tipos_municipios/razon.json").read_text(encoding="utf-8"))["ic"]
    assert [p[f"95% interval of the ratio, published types, {e}"] for e in ("low", "high")] == ratio
    better = pd.read_csv(CHECKS / "fit-audit/two_types_ratio.csv").iloc[0]
    got = [p[f"95% interval of the ratio, longer search, {e}"] for e in ("low", "high")]
    assert got == [better["ic_inf"], better["ic_sup"]]
    k = pd.read_csv(ROOT / "reports/tipos_hogares/seleccion_k.csv").set_index("k").loc[3]
    assert p["smallest type, households"] == k["tamano_min"]
    assert p["median agreement of 200 refits, three types"] == round(k["ari_mediana"], 3)
    c = pd.read_csv(ROOT / "reports/tipos_hogares/cuotas.csv")
    c = c[c["corrida"] == "principal"].set_index("tipo")["cuota"]
    assert [p[f"type {i}'s share, next to type 3 (%)"] for i in (1, 2)] == [round(100 * c[i], 1) for i in (1, 2)]
    e = pd.read_csv(ROOT / "reports/emigrantes/emigrantes_sexo_edad.csv").set_index(["sexo", "edad"])
    for sex, said in (("hombre", "boys"), ("mujer", "girls")):
        r = e.loc[(sex, "<15")]
        assert p[f"rise among {said} under 15 (times)"] == round(r["2013-2018"] / r["2008-2012"], 1)
