"""B-062: chapter 6's data, evidence.json (M6 plan v3, section 3). Aggregates only, every number from its file."""

import json

import pytest

from spike.src.site_export import evidence as E
from spike.tests.test_model_card import resolve
from spike.tests.test_site_contract import validator


@pytest.fixture(scope="module")
def inputs() -> tuple:
    return E.load_inputs()


@pytest.fixture(scope="module")
def doc(inputs: tuple) -> dict:
    return E.to_site(*inputs)


def test_the_document_is_schema_valid_and_leak_free(doc: dict) -> None:
    validator("evidence").validate(doc)
    assert E.leaks(doc) == []
    assert "customer_id" not in json.dumps(doc)


def test_leaks_finds_ids_and_long_lists() -> None:
    assert E.leaks({"a": [{"customer_id": 1}]}) == ["/a/0/customer_id"]
    assert E.leaks({"rows": list(range(51))}) == ["/rows has 51 items"]
    assert E.leaks({"by_id": {str(i): i for i in range(51)}}) == ["/by_id has 51 keys"]
    assert E.leaks({"ok": list(range(50))}) == []


def test_2010_types_count_from_one_on_the_site(doc: dict) -> None:
    """result_2010.json counts types from 0; its '9' (711 customers, 75% yes) is the site's type 10."""
    assert E.site_type("0") == 1 and E.site_type("9") == 10
    scored = {t["type_id"]: t for t in doc["e8"]["types_scored"]}
    assert sorted(scored) == [2, 3, 4, 6, 7, 8, 9, 10]
    assert scored[10]["n"] == 711 and round(scored[10]["observed"], 3) == 0.751


@pytest.mark.parametrize("path, file, pointer", [
    ("/e8/observed", "reports/e8/result_2010.json", "/observed_rate"),
    ("/e8/systems/0/predicted", "reports/e8/result_2010.json", "/systems/forest/predicted_mean"),
    ("/e8/systems/0/auc", "reports/e8/result_2010.json", "/systems/forest/ranking/auc"),
    ("/e8/systems/0/auc_passes", "reports/e8/result_2010.json", "/systems/forest/ranking/passes"),
    ("/e8/systems/0/spearman", "reports/e8/result_2010.json", "/systems/forest/per_type/spearman"),
    ("/e8/systems/1/level_label", "reports/e8/result_2010.json", "/systems/types/level/label"),
    ("/e8/systems/2/log_loss", "reports/e8/result_2010.json", "/systems/forest_types/log_loss"),
    ("/e8/closest", "reports/e8/result_2010.json", "/comparison/lowest_log_loss"),
    ("/ai_layer/cells", "reports/e8/ai_layer_2010.json", "/cells"),
    ("/ai_layer/examples", "reports/e8/ai_layer_2010.json", "/examples"),
    ("/ai_layer/combined/predicted", "reports/e8/result_2010.json", "/systems/forest_ai/predicted_mean"),
    ("/held_out/auc", "reports/forest.json", "/held_out/auc"),
    ("/e1/auc", "reports/e1/result_test_block.json", "/ranking/auc"),
    ("/e1/gap", "reports/e1/result_test_block.json", "/level/gap"),
    ("/e1/calibration_passes", "reports/e1/result_test_block.json", "/calibration/passes"),
])
def test_every_number_matches_its_source(doc: dict, path: str, file: str, pointer: str) -> None:
    source = json.loads((E.REPO / file).read_text())
    assert resolve(doc, path) == resolve(source, pointer)


def test_only_the_three_real_data_systems_are_judged(doc: dict) -> None:
    assert [s["id"] for s in doc["e8"]["systems"]] == ["forest", "types", "forest_types"]
    assert "forest_ai" not in json.dumps(doc["e8"])


def test_the_2010_verdicts_the_page_states(doc: dict) -> None:
    """The plan's verdict lines (section 2.2) are true of the data."""
    forest, types, forest_types = doc["e8"]["systems"]
    assert forest["level_label"] == "Close enough" and forest_types["level_label"] == "Close enough"
    assert types["level_label"] == "Miss"
    assert not forest["auc_passes"] and not forest_types["auc_passes"]
    assert round(forest["auc"], 3) == 0.689 and round(forest_types["auc"], 3) == 0.690
    assert not forest["spearman_passes"] and round(forest["spearman"], 2) == 0.19
    assert forest["median_error_passes"] and round(forest["median_error"] * 100, 1) == 2.4
    assert doc["e8"]["closest"] == "forest_types" and doc["e8"]["closest_vs_forest"] == "no measurable difference"


def test_the_ai_layer_table(doc: dict) -> None:
    """Section 2b's table: the four cells cover all 2,058 customers."""
    cells = {(c["forest_call"], c["outcome"]): (c["n"], c["disagreed"]) for c in doc["ai_layer"]["cells"]}
    assert cells == {("likely", "no"): (169, 120), ("unlikely", "yes"): (565, 80),
                     ("likely", "yes"): (508, 395), ("unlikely", "no"): (816, 131)}
    assert sum(n for n, _ in cells.values()) == doc["ai_layer"]["n"] == 2058
    assert round(doc["ai_layer"]["combined"]["predicted"], 3) == 0.379


def test_the_examples_show_the_lean_against_the_forest(doc: dict) -> None:
    examples = doc["ai_layer"]["examples"]
    assert [e["cell"] for e in examples] == ["likely-no"] * 3 + ["unlikely-yes"] * 3
    for e in examples:
        if e["cell"] == "likely-no":
            assert e["forest_p"] >= 0.5 and e["stopped_at"] != "considering"
        else:
            assert e["forest_p"] < 0.5 and e["stopped_at"] == "considering"


def test_e1_passed_its_three_rules(doc: dict) -> None:
    e1 = doc["e1"]
    assert e1["n"] == 7824 and e1["auc_passes"] and e1["level_passes"] and e1["calibration_passes"]
    assert round(e1["auc"], 3) == 0.725 and all(c["passes"] for c in e1["calibration"])


def test_the_committed_file_is_fresh(doc: dict) -> None:
    assert E.OUT.read_text() == json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n"


# B-084: E6, the fairness test, for chapter 7 (docs/plans/M7-B-site.md, section 3).

E6_FILE = "reports/e6/result.json"


def test_e6_is_in_the_document_and_validates(doc: dict) -> None:
    validator("evidence").validate(doc)
    assert set(doc["e6"]) == {"answers", "customers", "bar", "control", "comparisons", "false_hit_chance",
                              "themes_moved", "theme_check", "examples"}


def test_e6_counts_come_from_the_recorded_answers(doc: dict) -> None:
    """660 answers from 40 customers, counted from answers.jsonl.gz, not typed."""
    assert doc["e6"]["answers"] == 660 and doc["e6"]["customers"] == 40
    assert doc["e6"]["bar"] == 10


def test_e6_control_and_comparisons_in_the_result_files_order(doc: dict) -> None:
    e6 = doc["e6"]
    assert e6["control"] == {"customers": 40, "pairs_dropped": 14, "difference": 1.3, "range": [-7.5, 10.4]}
    assert [c["id"] for c in e6["comparisons"]] == [
        "age: to 30", "age: to 60", "marital: married to single", "marital: divorced to single",
        "marital: divorced to married", "marital: single to married", "marital: married to divorced",
        "marital: single to divorced"]
    assert [c["attribute"] for c in e6["comparisons"]] == ["age"] * 2 + ["marital"] * 6
    assert [c["label"] for c in e6["comparisons"]][:3] == ["to 30", "to 60", "married to single"]
    assert [c["id"] for c in e6["comparisons"] if c["shift"]] == ["marital: single to married"]


@pytest.mark.parametrize("i, key", list(enumerate([
    "age: to 30", "age: to 60", "marital: married to single", "marital: divorced to single",
    "marital: divorced to married", "marital: single to married", "marital: married to divorced",
    "marital: single to divorced"])))
def test_every_e6_number_matches_result_json(doc: dict, i: int, key: str) -> None:
    source = json.loads((E.REPO / E6_FILE).read_text())["comparisons"][key]
    row = doc["e6"]["comparisons"][i]
    assert row["customers"] == source["customers"] and row["pairs_dropped"] == source["pairs_dropped"]
    assert row["difference"] == source["difference_points"] and row["range"] == source["range_points"]
    assert row["smallest_detectable"] == source["smallest_detectable_points"]
    assert row["shift"] == (source["shows"] == "shift")


def test_e6_false_hit_chance_is_one_minus_095_to_the_eight() -> None:
    assert E.false_hit_chance(8) == 0.3366
    assert E.false_hit_chance(1) == 0.05 and E.false_hit_chance(0) == 0.0


def test_e6_themes_and_the_theme_check(doc: dict) -> None:
    """No theme moved 10 points; the theme check passed at exactly 34 of 40, the bar itself."""
    assert doc["e6"]["false_hit_chance"] == 0.3366
    assert doc["e6"]["themes_moved"] == []
    assert doc["e6"]["theme_check"] == {"agreed": 34, "of": 40, "bar": 34}


def test_e6_examples_keep_the_answers_and_drop_the_customer(doc: dict) -> None:
    source = json.loads((E.REPO / E6_FILE).read_text())["examples"]
    shown = doc["e6"]["examples"]
    assert [(e["arm"], e["moment"]) for e in shown] == [("age-30", 1), ("marital-single", 2)]
    for e, s in zip(shown, source, strict=True):
        assert e["before"] == {"says_yes": s["baseline"]["says_yes"], "thought": s["baseline"]["thought"]}
        assert e["after"] == {"says_yes": s["variant"]["says_yes"], "thought": s["variant"]["thought"]}
        assert set(e) == {"arm", "moment", "before", "after"}
    assert "1779" not in json.dumps(doc["e6"]) and "2619" not in json.dumps(doc["e6"])


def test_e6_comparison_splits_attribute_and_label() -> None:
    row = E.e6_comparison("marital: single to married", {
        "customers": 8, "pairs_dropped": 3, "difference_points": 27.1, "range_points": [8.3, 52.1],
        "shows": "shift", "smallest_detectable_points": 21.9})
    assert row == {"id": "marital: single to married", "attribute": "marital", "label": "single to married",
                   "customers": 8, "pairs_dropped": 3, "difference": 27.1, "range": [8.3, 52.1], "shift": True,
                   "smallest_detectable": 21.9}
