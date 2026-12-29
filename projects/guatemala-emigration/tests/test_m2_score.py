"""Dry run of scripts/m2_score.py (the M2 rule's analysis script) on placeholder readings built from the labels.

No network output is read: every reading here is the label itself, with planted errors, so the scorer's numbers can
be checked by hand. Uses the committed cell index, M1 sets and M1 readings (aggregates only).
"""

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("torch", reason="torch is installed on the Mac only (requirements-extra.lock, M2)")

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("m2_score", ROOT / "scripts" / "m2_score.py")
assert spec is not None
assert spec.loader is not None
ms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ms)

CROPS = ROOT / "data/cells/crops"
NO_CROPS = "no data/cells/crops: the crops of the scan are not in the repository"
PLANTED = {"seed1": 20, "seed2": 30, "seed3": 25, "seed1_repeat": 21, "seed1_noa1": 40, "svm": 100}


def _jl(rel):
    return [json.loads(x) for x in (ROOT / rel).read_text(encoding="utf-8").splitlines() if x]


def _build(tmp, repeat_cer=None):
    if not CROPS.exists():
        pytest.skip(NO_CROPS)
    runs, out = tmp / "runs", tmp / "out"
    index = {r["cell_id"]: r for r in _jl("data/cells/index.jsonl")}
    htruth = {r["cell_id"]: r["truth"] for r in _jl("data/eval/hard_set.jsonl")}
    rep = [r["cell_id"] for r in _jl("data/eval/representative.jsonl")]
    cells = {r["cell_id"] for r in _jl("data/eval/read_list.jsonl")} | {
        c for c, r in index.items() if r["value"] is not None and str(r["estado"]).startswith("verificado")
    }
    for run, k in PLANTED.items():
        wrong = set(rep[:: len(rep) // k][:k])  # spread over the set, as real errors are
        rows = []
        for c in sorted(cells):
            v = htruth.get(c, index[c]["value"] if c in index else None)
            if v is None:
                continue
            if c in wrong:
                v += 1
            rows.append({"cell_id": c, "text": f"{v:,}", "value": v, "prob": 0.99, "prob_t1": 0.9})
        (runs / run).mkdir(parents=True)
        (runs / run / "preds.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        cer = repeat_cer if run == "seed1_repeat" and repeat_cer is not None else 0.01 + k / 10000
        card = {"best_val_cer": cer, "best_epoch": 10, "temperature": 1.2}
        (runs / run / "card.json").write_text(json.dumps(card), encoding="utf-8")
        (runs / run / "speed.json").write_text(json.dumps({"device": "mps", "seconds_per_1000": 0.5}), encoding="utf-8")
    assert ms.main([str(runs), str(out)]) == 0
    return json.loads((out / "results/reader/run_result.json").read_text(encoding="utf-8")), out


@pytest.fixture(scope="module")
def scored(tmp_path_factory):
    return _build(tmp_path_factory.mktemp("m2"))


def test_repeat_outside_the_gate_is_flagged(tmp_path):
    res, _ = _build(tmp_path, repeat_cer=0.0135)
    assert res["repeatability"]["gap"] == pytest.approx(0.0015)
    assert res["repeatability"]["within"] is False


def test_median_seed_and_planted_counts(scored):
    res, _ = scored
    assert res["median_seed"] == "seed3"
    assert res["seed_order_by_rep_error"] == ["seed1", "seed3", "seed2"]
    assert res["network"]["rep_n"] == 2500
    assert res["network"]["rep_wrong"] == 25
    assert res["network"]["rep_error"] == pytest.approx(0.01)
    rep = [r["cell_id"] for r in _jl("data/eval/representative.jsonl")]
    page = {r["cell_id"]: r["page"] for r in _jl("data/cells/index.jsonl")}
    wrong = set(rep[:: len(rep) // 25][:25])
    boot = ms.ev.page_bootstrap([page[c] for c in rep], [[int(c in wrong) for c in rep]])
    expected = max(ms.ev.wilson(25, 2500)[1], float(ms.np.percentile(boot, 97.5)))
    assert res["network"]["rep_upper"] == pytest.approx(expected)
    assert res["svm"]["rep_wrong"] == 100
    assert res["network_minus_svm"]["diff"] == pytest.approx(-0.03)
    assert res["network_minus_svm"]["reading"] == "meaningful difference"


def test_hard_set_and_bars(scored):
    res, _ = scored
    assert res["network"]["hard_exact"] == 1.0
    assert res["verdicts"]["R2"] == "pass"
    assert res["verdicts"]["R5"] == "pass"
    assert res["verdicts"]["R1"] == ("pass" if res["network"]["rep_upper"] <= 0.015 else "miss")


def test_calibration_numbers(scored):
    res, _ = scored
    net = res["network"]
    assert net["ece"] == pytest.approx(abs(0.99 - net["accuracy"]), abs=1e-9)
    assert net["ece_t1"] == pytest.approx(abs(0.9 - net["accuracy"]), abs=1e-9)
    assert net["mean_prob"] == pytest.approx(0.99)
    assert res["verdicts"]["R3"] == "pass"


def test_repeatability_and_r4(scored):
    res, _ = scored
    assert res["repeatability"]["gap"] == pytest.approx(0.0001)
    assert res["repeatability"]["within"] is True
    r4 = res["R4"]
    assert r4["covered_new"] > r4["covered_old"]
    assert r4["verdict"] in ("pass", "miss")


def test_reports_carry_the_rule_commit(scored):
    _, out = scored
    for name in ("scores", "seeds", "robustness", "error_types"):
        lines = (out / f"reports/reader/{name}.csv").read_text(encoding="utf-8").splitlines()
        assert lines[0].startswith("rule_commit,")
        assert all(line.startswith(ms.RULE_COMMIT + ",") for line in lines[1:])


def test_robustness_rows(scored):
    _, out = scored
    rows = (out / "reports/reader/robustness.csv").read_text(encoding="utf-8")
    assert "seed1 without verificado A1" in rows
    assert ",2500,40," in rows
    assert ",2500,21," in rows


@pytest.mark.parametrize(
    ("readings", "value"),
    [
        ([1, 1, None], 1),
        ([1, None, None], None),
        ([1, 2, None], None),
        ([1, 1, 2, 2], None),
        ([1, 1, 1, 2], 1),
        ([None, None, None], None),
    ],
)
def test_vote(readings, value):
    assert ms.vote(readings) == value


def test_ece_by_hand():
    assert ms.ece([0.95, 0.95, 0.05, 0.05], [1, 0, 0, 0]) == pytest.approx(0.5 * 0.45 + 0.5 * 0.05)
    assert ms.ece([1.0, 0.0], [1, 0]) == 0.0
    assert ms.ece([0.62, 0.66], [1, 0]) == pytest.approx(0.14)


def test_old_vote_matches_m1_scoring(scored):
    """M1's vote, rebuilt here, gets as many representative cells right as M1's own committed scoring."""
    res, _ = scored
    m1 = json.loads((ROOT / "results/extraction/run_result.json").read_text(encoding="utf-8"))
    r4 = res["R4"]
    right_old = r4["covered_old"] - round(r4["error_old"] * r4["covered_old"])
    # M1 keeps its published scores (D-41, D-44). Two representative cells corrected since were hits counted as misses.
    lists = ("correcciones_filas_2002.csv", "correcciones_columnas_2002.csv")
    fixes = pd.concat([pd.read_csv(ROOT / "data/ine2002" / name, dtype=str) for name in lists])
    fixed = {"|".join(r) for r in fixes[["cuadro", "departamento", "fila", "variable"]].itertuples(index=False)}
    corrected = fixed & {r["cell_id"] for r in _jl("data/eval/representative.jsonl")}
    assert corrected == {"A8|San Marcos|26|r13_no_especificada", "C2|Jutiapa|15|actividad_economica_urbana"}
    assert right_old == m1["readers"]["vote3"]["all_cells"]["right"] + len(corrected)


@pytest.mark.skipif(not CROPS.exists(), reason=NO_CROPS)
def test_predict_reads_the_read_list_and_every_test_page_cell():
    spec_p = importlib.util.spec_from_file_location("m2_predict", ROOT / "scripts" / "m2_predict.py")
    assert spec_p is not None
    assert spec_p.loader is not None
    mp = importlib.util.module_from_spec(spec_p)
    spec_p.loader.exec_module(mp)
    cells = mp.cells_to_read()
    ids = [c["cell_id"] for c in cells]
    assert ids == sorted(set(ids))
    read_list = {r["cell_id"] for r in _jl("data/eval/read_list.jsonl")}
    pages = json.loads((ROOT / "data/eval/page_split.json").read_text(encoding="utf-8"))["pages"]
    test = {
        r["cell_id"]
        for r in _jl("data/cells/index.jsonl")
        if pages.get(str(r["page"])) == "test" and r["box"] is not None and r["estado"].startswith("verificado")
    }
    assert set(ids) == read_list | test
    assert all((CROPS / c["crop"]).exists() for c in cells)


def test_r5_needs_a_vision_reading_of_every_hard_cell() -> None:
    """Without Vision's readings its error read as 100%, so R5 passed whatever the network did."""
    sets = ms.load_sets()
    vision = dict.fromkeys(sets.hard_cells, -1)
    assert ms.vision_error(sets, vision) == 1.0
    vision.pop(sets.hard_cells[0])
    with pytest.raises(ValueError, match=f"no reading of 1 of {len(sets.hard_cells)} hard cells"):
        ms.vision_error(sets, vision)


def test_main_stops_without_visions_readings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The whole report used to be written without Vision's readings, with R5 passed against an error of 100%."""
    kept = {r: v for r, v in ms.m1.load_reads().items() if r != "vision_ocr"}
    monkeypatch.setattr(ms.m1, "load_reads", lambda: kept)
    monkeypatch.setattr(ms, "edge_ink", lambda _crop: False)  # the crops are not in the repository
    with pytest.raises(ValueError, match="vision_ocr has no reading of 209 of 209 hard cells"):
        _build(tmp_path)
    assert not (tmp_path / "out").exists()
