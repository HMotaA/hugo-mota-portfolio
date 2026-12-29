"""Tests for scripts/m4_score.py (M4 error budget scorer): placeholder draws only, no census microdata."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
from pathlib import Path
from types import ModuleType

import pandas as pd
import pytest

from src.eval_sets import printed_checks

ROOT = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("m4_score", ROOT / "scripts" / "m4_score.py")
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m4 = _load()
PART2 = pd.read_csv(ROOT / "reports/part2_models.csv")
COMP = pd.read_csv(ROOT / "reports/prediccion/comparacion.csv")


def test_input_columns_reads_quoted_columns() -> None:
    themes = {"themes": {"X": {"shares": {"s": {"num": ["b2__chorro", "a10__total"], "den": "b2__total_hogares"}}}}}
    assert m4.input_columns(themes) == {"b2__chorro", "a10__total", "b2__total_hogares"}


def test_input_columns_on_real_themes_excludes_a3() -> None:
    cols = m4.input_columns(json.loads((ROOT / "config/themes.json").read_text(encoding="utf-8")))
    assert "d5__tierra" in cols
    assert not any(c.startswith("a3__") for c in cols)


@pytest.mark.parametrize(
    ("changed", "expected"),
    [
        ({"D5|Zacapa|3|tierra": 10}, True),
        ({"D5|San Marcos|3|tierra": 10}, False),  # test department
        ({"D4|Zacapa|3|teja": 10}, False),  # not a model input
        ({"A10|Zacapa|0|total": 1, "D4|Zacapa|3|teja": 10}, True),  # A10 lower-cases to a10
        ({}, False),
    ],
)
def test_touches_inputs(changed: dict[str, int], expected: bool) -> None:
    cols = {"d5__tierra", "a10__total"}
    assert m4.touches_inputs(changed, cols, {"San Marcos"}) is expected


def test_grade_published_holds_everywhere() -> None:
    res = m4.grade(PART2, COMP)
    assert all(h for h, _ in res.values())
    assert res["border"][1] == pytest.approx(-0.517306, abs=1e-6)
    assert res[m4.P1_CLAIM][1] == 0.32  # published at 2 decimals (D-40)


def _set(df: pd.DataFrame, modelo: str, termino: str, col: str, value: object) -> pd.DataFrame:
    out = df.copy()
    out.loc[(out["modelo"] == modelo) & (out["termino"] == termino), col] = value
    return out


def test_grade_plants_fail() -> None:
    assert not m4.grade(_set(PART2, "Education", "Education", "ic_inf", -0.01), COMP)["education"][0]
    assert not m4.grade(_set(PART2, "Earlier", "emig_previa_1992_2002_pct", "signo_estable", 0.79), COMP)["earlier"][0]
    assert not m4.grade(_set(PART2, "Urban", "Urban__urbana", "estimado", 0.29), COMP)["urban"][0]
    directo = _set(PART2, "Geography_directo", "dist_frontera_mx_km", "ic_sup", 0.01)
    assert not m4.grade(directo, COMP)["border"][0]
    assert m4.grade(directo, COMP)["earlier"][0]
    beats = COMP.copy()
    beats.loc[beats["modelo"] == "d", ["mejora_vs_b", "ic_inf"]] = [0.5, 0.01]
    assert not m4.grade(PART2, beats)[m4.P1_CLAIM][0]
    near = COMP.copy()
    near.loc[near["modelo"] == "d", ["mejora_vs_b", "ic_inf"]] = [0.49, 0.01]
    assert m4.grade(PART2, near)[m4.P1_CLAIM][0]


def test_grade_ignores_stored_flags() -> None:
    lying = _set(PART2, "Urban", "Urban__urbana", "estable", False)
    assert m4.grade(lying, COMP)["urban"][0]
    flag = COMP.assign(supera_b=True)
    assert m4.grade(PART2, flag)[m4.P1_CLAIM][0]


def test_grade_missing_values_do_not_hold() -> None:
    nan_p2 = _set(PART2, "Earlier", "emig_previa_1992_2002_pct", "estimado", float("nan"))
    assert not m4.grade(nan_p2, COMP)["earlier"][0]
    nan_p1 = COMP.copy()
    nan_p1.loc[nan_p1["modelo"] == "c", "ic_inf"] = float("nan")
    assert not m4.grade(PART2, nan_p1)[m4.P1_CLAIM][0]


def test_grade_refuses_duplicate_row() -> None:
    with pytest.raises(ValueError, match="found 2 times"):
        m4.grade(pd.concat([PART2, PART2.iloc[[7]]]), COMP)


INPUT_PAIR = ("D5|Zacapa|3|tierra", "D5|Zacapa|4|tierra")  # a model input column in a development department
OTHER_PAIR = ("D4|Zacapa|3|teja", "D4|Zacapa|4|teja")  # not a model input
OTHER_MOVERS = set(range(100, 130))  # draws that move the other pair (30), so the moving count is in the band
INDEX = [json.loads(x) for x in (ROOT / "data/cells/index.jsonl").read_text(encoding="utf-8").splitlines()]
PUBLISHED = {r["cell_id"]: r["value"] for r in INDEX}


def _write_draw(tmp: Path, d: int, changed: dict[str, int]) -> str:
    text = json.dumps({"draw": d, "changed": changed, "columns_kept_published": d % 3}, sort_keys=True) + "\n"
    (tmp / f"data/budget/draws/draw_{d}.json").write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _project(
    tmp: Path, refits: dict[int, bool], off: dict[int, int] | None = None, movers: set[int] = OTHER_MOVERS
) -> None:
    """Build a placeholder project: 200 draws. Draws in refits move the input pair (+1, -1) and are refitted with
    education held or not; draws in movers move the other pair; `off` adds a shift to the input cell alone.
    """
    for rel in (
        "config/themes.json",
        "config/test_departments.json",
        "reports/part2_models.csv",
        "reports/prediccion/comparacion.csv",
        "data/cells/index.jsonl",
    ):
        (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp / rel)
    shutil.copytree(ROOT / "data/ine2002", tmp / "data/ine2002")
    (tmp / "data/budget/draws").mkdir(parents=True)
    cands = [{"cell_id": a, "others": [["V", PUBLISHED[a] + 1]]} for a, _ in (INPUT_PAIR, OTHER_PAIR)]
    cands += [{"cell_id": b, "others": [["Q", PUBLISHED[b] - 1]]} for _, b in (INPUT_PAIR, OTHER_PAIR)]
    (tmp / "data/budget/candidates.jsonl").write_text("".join(json.dumps(c) + "\n" for c in cands), encoding="utf-8")
    filled = _fill_empties()
    manifest = []
    for d in range(1, 201):
        changed = dict(filled)
        pair = INPUT_PAIR if d in refits else OTHER_PAIR if d in movers else None
        if pair:
            changed |= {pair[0]: PUBLISHED[pair[0]] + 1, pair[1]: PUBLISHED[pair[1]] - 1}
        if d in (off or {}):
            changed[INPUT_PAIR[0]] = PUBLISHED[INPUT_PAIR[0]] + 1 + (off or {})[d]
            changed.pop(INPUT_PAIR[1], None)
        manifest.append({"draw": d, "sha256": _write_draw(tmp, d, changed)})
    (tmp / "data/budget/draws/manifest.json").write_text(json.dumps({"run_seed": 1, "draws": manifest}))
    for d in [0, *refits]:
        folder = tmp / f"reports/budget/refits/{d}"
        folder.mkdir(parents=True)
        held = refits.get(d, True)
        _set(PART2, "Education", "Education", "ic_inf", PART2.loc[7, "ic_inf"] if held else -0.01).to_csv(
            folder / "part2_models.csv", index=False
        )
        COMP.to_csv(folder / "comparacion.csv", index=False)


def _fill_empties() -> dict[str, int]:
    """Give each empty cell its column's residual, split as evenly as integers allow, so every total holds."""
    checks = printed_checks(ROOT / "data/ine2002")
    out: dict[str, int] = {}
    for key in {(r["cuadro"], r["departamento"], r["variable"]) for r in INDEX if r["value"] is None}:
        cells = [r for r in INDEX if (r["cuadro"], r["departamento"], r["variable"]) == key]
        empty = sorted(r["cell_id"] for r in cells if r["value"] is None)
        residual = checks[key] - sum(r["value"] for r in cells if r["value"] is not None)
        for i, cid in enumerate(empty):
            out[cid] = residual // len(empty) + (1 if i < residual % len(empty) else 0)
    return out


def test_main_counts_and_downgrades(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    refits = {d: False for d in range(1, 22)} | {150: True}  # education fails in 21 draws: 179 of 200
    _project(tmp_path, refits)
    monkeypatch.setattr(m4, "ROOT", tmp_path)
    assert m4.main(["abc1234"]) == 0
    claims = pd.read_csv(tmp_path / "reports/budget/claims.csv").set_index("claim")
    assert claims.loc["education", "holds"] == 179
    assert bool(claims.loc["education", "downgraded"])
    assert claims.loc["border", "holds"] == 200
    assert not bool(claims.loc["border", "downgraded"])
    assert (claims["rule_commit"] == "abc1234").all()
    result = json.loads((tmp_path / "results/budget/run_result.json").read_text())
    assert result["refit_draws"] == [*range(1, 22), 150]


def test_main_boundary_180_not_downgraded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _project(tmp_path, {d: False for d in range(1, 21)})  # fails in exactly 20 draws (10%): 180 of 200
    monkeypatch.setattr(m4, "ROOT", tmp_path)
    m4.main(["abc1234"])
    claims = pd.read_csv(tmp_path / "reports/budget/claims.csv").set_index("claim")
    assert claims.loc["education", "holds"] == 180
    assert not bool(claims.loc["education", "downgraded"])


def test_main_refuses_bad_commit() -> None:
    with pytest.raises(SystemExit):
        m4.main(["not-a-commit"])


def _rewrite(tmp: Path, d: int, edit: dict[str, int | None]) -> None:
    """Edit one draw's changed cells (None removes one) and update its manifest hash."""
    draw = json.loads((tmp / f"data/budget/draws/draw_{d}.json").read_text())
    for cid, v in edit.items():
        if v is None:
            draw["changed"].pop(cid)
        else:
            draw["changed"][cid] = v
    manifest = json.loads((tmp / "data/budget/draws/manifest.json").read_text())
    manifest["draws"][d - 1]["sha256"] = _write_draw(tmp, d, draw["changed"])
    (tmp / "data/budget/draws/manifest.json").write_text(json.dumps(manifest))


def test_main_sampler_checks_on_clean_draws(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _project(tmp_path, {})
    monkeypatch.setattr(m4, "ROOT", tmp_path)
    assert m4.main(["abc1234"]) == 0
    result = json.loads((tmp_path / "results/budget/run_result.json").read_text())
    assert result["columns_off"] == 0
    assert result["moving_draws"] == 30
    assert result["sampler_pass"] is True
    assert result["columns_kept_total"] == sum(d % 3 for d in range(1, 201))
    assert result["columns_kept_max"] == 2
    assert result["refit_draws"] == []


def test_main_stops_on_a_do_nothing_sampler(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _project(tmp_path, {}, movers=set())  # only the empty cells are filled: 0 moving draws
    monkeypatch.setattr(m4, "ROOT", tmp_path)
    assert m4.main(["abc1234"]) == 1
    result = json.loads((tmp_path / "results/budget/run_result.json").read_text())
    assert result["sampler_pass"] is False
    assert result["moving_draws"] == 0
    assert not (tmp_path / "reports/budget/claims.csv").exists()


def test_main_stops_above_the_band(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _project(tmp_path, {}, movers=set(range(1, 60)))  # 59 moving draws
    monkeypatch.setattr(m4, "ROOT", tmp_path)
    assert m4.main(["abc1234"]) == 1


def test_band_edges_pass(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for n in (22, 58):
        root = tmp_path / str(n)
        _project(root, {}, movers=set(range(1, n + 1)))
        monkeypatch.setattr(m4, "ROOT", root)
        assert m4.main(["abc1234"]) == 0


def test_b1_counts_a_column_off_its_total(tmp_path: Path) -> None:
    _project(tmp_path, {7: True, 9: True}, off={7: 0, 9: 0})  # input cell +1 without its partner's -1
    assert m4.check_draws(tmp_path)["columns_off"] == 2


def test_b1_counts_an_empty_cell_left_empty(tmp_path: Path) -> None:
    _project(tmp_path, {})
    cid = sorted(k for k in _fill_empties() if k.startswith("A3|Chiquimula"))[0]
    _rewrite(tmp_path, 4, {cid: None})
    assert m4.check_draws(tmp_path)["columns_off"] == 1


def test_refuses_a_value_that_is_not_a_candidate(tmp_path: Path) -> None:
    _project(tmp_path, {})
    _rewrite(tmp_path, 3, {OTHER_PAIR[0]: PUBLISHED[OTHER_PAIR[0]] + 2, OTHER_PAIR[1]: PUBLISHED[OTHER_PAIR[1]] - 2})
    with pytest.raises(ValueError, match="not another of its candidates"):
        m4.check_draws(tmp_path)


def test_refuses_a_change_equal_to_the_published_value(tmp_path: Path) -> None:
    _project(tmp_path, {})
    _rewrite(tmp_path, 3, {OTHER_PAIR[0]: PUBLISHED[OTHER_PAIR[0]]})
    with pytest.raises(ValueError, match="not another of its candidates"):
        m4.check_draws(tmp_path)


def test_refuses_a_negative_empty_cell(tmp_path: Path) -> None:
    _project(tmp_path, {})
    cid = sorted(_fill_empties())[0]
    _rewrite(tmp_path, 5, {cid: -1})
    with pytest.raises(ValueError, match="not a non-negative integer"):
        m4.check_draws(tmp_path)


def test_b1_refuses_a_bad_hash(tmp_path: Path) -> None:
    _project(tmp_path, {})
    p = tmp_path / "data/budget/draws/draw_12.json"
    p.write_text(p.read_text().replace('"draw": 12', '"draw": 12 '), encoding="utf-8")
    with pytest.raises(ValueError, match="draw 12 does not match its manifest hash"):
        m4.check_draws(tmp_path)


def test_b1_refuses_an_unknown_cell(tmp_path: Path) -> None:
    _project(tmp_path, {})
    _rewrite(tmp_path, 2, {"Z9|Nowhere|0|x": 1})
    with pytest.raises(ValueError, match="cell not in the index"):
        m4.check_draws(tmp_path)


def test_refuses_a_manifest_missing_a_draw(tmp_path: Path) -> None:
    _project(tmp_path, {})
    manifest = json.loads((tmp_path / "data/budget/draws/manifest.json").read_text())
    manifest["draws"].pop(50)
    (tmp_path / "data/budget/draws/manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="does not list draws 1 to 200"):
        m4.check_draws(tmp_path)


def test_refuses_a_file_holding_another_draw(tmp_path: Path) -> None:
    _project(tmp_path, {})
    text = (tmp_path / "data/budget/draws/draw_8.json").read_text().replace('"draw": 8', '"draw": 9')
    (tmp_path / "data/budget/draws/draw_8.json").write_text(text, encoding="utf-8")
    manifest = json.loads((tmp_path / "data/budget/draws/manifest.json").read_text())
    manifest["draws"][7]["sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    (tmp_path / "data/budget/draws/manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="draw file 8 holds draw 9"):
        m4.check_draws(tmp_path)


def test_refuses_a_draw0_refit_that_does_not_reproduce(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _project(tmp_path, {})
    _set(PART2, "Urban", "Urban__urbana", "estimado", -0.2928).to_csv(
        tmp_path / "reports/budget/refits/0/part2_models.csv", index=False
    )
    monkeypatch.setattr(m4, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="does not reproduce"):
        m4.main(["abc1234"])


def test_refuses_a_missing_draw0_refit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _project(tmp_path, {})
    shutil.rmtree(tmp_path / "reports/budget/refits/0")
    monkeypatch.setattr(m4, "ROOT", tmp_path)
    with pytest.raises(FileNotFoundError):
        m4.main(["abc1234"])


def test_main_refuses_a_missing_refit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _project(tmp_path, {5: True})
    shutil.rmtree(tmp_path / "reports/budget/refits/5")
    monkeypatch.setattr(m4, "ROOT", tmp_path)
    with pytest.raises(FileNotFoundError):
        m4.main(["abc1234"])


def test_main_part1_verdict_changes_not_downgrade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _project(tmp_path, {d: True for d in range(1, 22)})
    beats = COMP.copy()
    beats.loc[beats["modelo"] == "d", ["mejora_vs_b", "ic_inf"]] = [0.6, 0.1]
    for d in range(1, 22):
        beats.to_csv(tmp_path / f"reports/budget/refits/{d}/comparacion.csv", index=False)
    monkeypatch.setattr(m4, "ROOT", tmp_path)
    m4.main(["abc1234"])
    claims = pd.read_csv(tmp_path / "reports/budget/claims.csv").set_index("claim")
    assert claims.loc[m4.P1_CLAIM, "holds"] == 179
    assert not bool(claims.loc[m4.P1_CLAIM, "downgraded"])
    assert bool(claims.loc[m4.P1_CLAIM, "verdict_changes_stated"])
    assert claims.loc[m4.P1_CLAIM, "estimate_p97_5"] == pytest.approx(0.6)


def test_refuses_published_value_even_when_listed_as_candidate(tmp_path: Path) -> None:
    _project(tmp_path, {})
    cell = OTHER_PAIR[0]
    path = tmp_path / "data/budget/candidates.jsonl"
    lines = [json.loads(x) for x in path.read_text().splitlines()]
    for c in lines:
        if c["cell_id"] == cell:
            c["others"].append(["V", PUBLISHED[cell]])  # a published value listed among the others
    path.write_text("".join(json.dumps(c) + "\n" for c in lines))
    _rewrite(tmp_path, 3, {cell: PUBLISHED[cell]})
    with pytest.raises(ValueError, match="not another of its candidates"):
        m4.check_draws(tmp_path)


def test_main_stops_below_the_band(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _project(tmp_path, {}, movers=set(range(1, 22)))  # 21 moving draws
    monkeypatch.setattr(m4, "ROOT", tmp_path)
    assert m4.main(["abc1234"]) == 1


@pytest.mark.parametrize("rows", [COMP.iloc[:4], COMP.iloc[:0], pd.concat([COMP, COMP.iloc[[0]]])])
def test_grade_refuses_a_comparison_without_the_published_models(rows: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="not the published models"):
        m4.grade(PART2, rows)
