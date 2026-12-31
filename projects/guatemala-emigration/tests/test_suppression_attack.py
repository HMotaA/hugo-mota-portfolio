"""No published figure may narrow a hidden count (D-40; docs/rule-suppression.md, Amendment 2).

The tests redo the subtraction an outside reader could try, from the published files, reading each figure as
precisely as it is printed. They fail when any count from 0 to 9 is ruled out. They hold no hidden count and print
none.
"""

import csv
import itertools
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit, logit

from src.compare import scores as score_models
from src.gmm_types import child_seed

MODELS = ["a", "b", "c", "d", "e", "e_lineal"]
GIT = shutil.which("git") or "git"
Z90, Z95 = 1.6448536269514722, 1.959963984540054
LIMIT = 10  # a municipality with 1,000 households is hidden because it has fewer than 10 with an emigrant
MAX_DECIMALS = {
    "mae_municipio": 2,
    "mae_hogar": 2,
    "pendiente": 2,
    "cobertura_90": 3,
    "mejora_vs_b": 2,
    "ic_inf": 4,
    "ic_sup": 4,
    "cuota_2018": 4,
    **dict.fromkeys(MODELS, 2),
}
PRECISE = [
    "reports/prediccion/errores_departamento.csv",
    "reports/prueba/errores_departamento.csv",
    "reports/prediccion/puntajes.csv",
    "reports/prueba/puntajes.csv",
    "reports/budget/refits/0/puntajes.csv",
    "reports/semillas/gp_puntajes.csv",
    "reports/prediccion/comparacion.csv",
    "reports/budget/refits/0/comparacion.csv",
    "reports/prediccion/posthoc_d_mae.csv",
    "reports/tipos_municipios/cuotas.csv",
    "reports/tipos_municipios/full_cov_cuotas.csv",
    "reports/sensibilidad/puntajes.csv",
    "reports/sensibilidad/comparacion.csv",
    "reports/sensibilidad/modelos_tema.csv",
]
JSON_PRECISE = {
    "reports/prueba/sanidad.json": 2,
    "reports/prediccion/mde.json": 2,
    "reports/tipos_municipios/full_cov_resumen.json": 4,
}
JSON_KEYS = {"mae_prueba", "peor_desarrollo", "cuota_2018", "ic_inf", "ic_sup", "mejora", "mejora_vs_b"}


def rows(path: str) -> list[dict[str, str]]:
    """Return the CSV's rows as dicts of raw strings."""
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def decimals(text: str) -> int:
    """Return how many decimals a printed number has."""
    return len(text.partition(".")[2]) if "e" not in text else 99


def half_unit(text: str) -> float:
    """Return half of the last printed digit: how far the true value can sit from the printed one."""
    return 0.5 * 10 ** -decimals(text) + 1e-12


def test_municipalities() -> tuple[pd.DataFrame, list[int]]:
    """Return the test rows of the gap map by municipality, and the hidden ones among them."""
    g = pd.read_csv("reports/gap_map.csv").set_index("muni_2002")
    g = g[g["conjunto"] == "prueba"]
    return g, g.index[g["y"].isna()].tolist()


test_municipalities.__test__ = False  # type: ignore[attr-defined]


def possible_counts(
    scores: list[dict[str, str]], shares: list[dict[str, str]], gains: dict[str, float] | None = None
) -> np.ndarray:
    """Return which pairs of counts (0 to 9 each) of the two hidden test municipalities fit every published figure."""
    g, hidden = test_municipalities()
    assert len(hidden) == 2
    assert (g.loc[hidden, "n"] >= 1000).all()
    pair = np.meshgrid(np.arange(LIMIT), np.arange(LIMIT), indexing="ij")
    ok = np.ones((LIMIT, LIMIT), bool)
    pred = pd.read_csv("reports/prueba/predicciones.csv")
    error = {}
    for row in scores:
        x = pred[pred["modelo"] == row["modelo"]].set_index("muni_2002")
        shown = x.drop(hidden)
        err = (shown["pred"] - shown["y"] / shown["n"]).abs()
        gone = [np.abs(x["pred"][h] - y / x["n"][h]) for h, y in zip(hidden, pair, strict=True)]
        by_muni = 100 * (err.sum() + sum(gone)) / len(x)
        error[row["modelo"]] = by_muni
        weighted = sum(e * x["n"][h] for e, h in zip(gone, hidden, strict=True))
        by_home = 100 * ((err * shown["n"]).sum() + weighted) / x["n"].sum()
        ok &= np.abs(by_muni - float(row["mae_municipio"])) <= half_unit(row["mae_municipio"])
        ok &= np.abs(by_home - float(row["mae_hogar"])) <= half_unit(row["mae_hogar"])
    for model, gain in (gains or {}).items():  # the gain over (b), and the note that (c) is under 0.5 unrounded
        ok &= np.abs(error["b"] - error[model] - gain) <= half_unit(f"{gain:.2f}")
        ok &= model != "c" or error["b"] - error[model] < 0.5
    kind = pd.read_csv("reports/tipos_municipios/asignacion.csv").set_index("muni_2002")["tipo"]
    for row in shares:
        members = [m for m in g.index if kind[m] == int(row["tipo"])]
        inside = [y for h, y in zip(hidden, pair, strict=True) if h in members]
        share = (g.loc[members, "y"].sum() + sum(inside)) / g.loc[members, "n"].sum()
        ok &= np.abs(share - float(row["cuota_2018"])) <= half_unit(row["cuota_2018"])
    return ok


def published() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Return the published test scores and the test rows of the shares by municipality type."""
    shares = [r for r in rows("reports/tipos_municipios/cuotas.csv") if r["muestra"] == "prueba"]
    return rows("reports/prueba/puntajes.csv"), shares


def verdicts_allow() -> np.ndarray:
    """Return which pairs of counts fit the calibration verdicts, which are published over all 65 municipalities."""
    _, hidden = test_municipalities()
    pred = pd.read_csv("reports/prueba/predicciones.csv")
    said = {r["modelo"]: r["calibrado"] == "True" for r in rows("reports/prueba/puntajes.csv") if r["calibrado"]}
    assert said, "no verdict is published: the attack has nothing to read"
    ok = np.ones((LIMIT, LIMIT), bool)
    for i, j in itertools.product(range(LIMIT), repeat=2):
        full = pred.assign(y=pred["y"].fillna(pred["muni_2002"].map(dict(zip(hidden, (i, j), strict=True)))))
        got = score_models(full).set_index("modelo")["calibrado"]
        ok[i, j] = all(bool(got[m]) == v for m, v in said.items())
    return ok


def flags_allow(flags: pd.DataFrame) -> np.ndarray:
    """Return which pairs of counts fit the hidden municipalities' published gap flags (docs/rule-gap-map.md)."""
    _, hidden = test_municipalities()
    pred = pd.read_csv("reports/prueba/predicciones.csv")
    c = pred[pred["modelo"] == "c"].set_index("muni_2002").loc[hidden]
    sd = (logit(c["hi"]) - logit(c["lo"])) / (2 * Z90)
    wide = expit(logit(c["pred"]) - Z95 * sd), expit(logit(c["pred"]) + Z95 * sd)
    fits = []
    for h in hidden:
        share = np.arange(LIMIT) / c.loc[h, "n"]
        ok = np.ones(LIMIT, bool)
        for col, low, high in (("marca", c["lo"], c["hi"]), ("marca_95", *wide)):
            flag = np.select([share > high[h], share < low[h]], ["mas", "menos"], "ninguno")
            ok &= pd.isna(flags.loc[h, col]) or flag == flags.loc[h, col]
        fits.append(ok)
    return np.logical_and.outer(*fits)


@pytest.mark.filterwarnings("ignore:Polyfit may be poorly conditioned")  # (a) predicts one value for every place
def test_calibration_covers_shown_municipalities_only() -> None:
    """The suppression rule withholds the slope and the coverage over all 65."""
    shown = score_models(pd.read_csv("reports/prueba/predicciones.csv").dropna(subset=["y"])).set_index("modelo")
    for r in rows("reports/prueba/puntajes.csv"):
        assert float(r["pendiente"]) == pytest.approx(shown.loc[r["modelo"], "pendiente"], abs=0.00501)
        assert float(r["cobertura_90"]) == pytest.approx(shown.loc[r["modelo"], "cobertura_90"], abs=0.000501)


@pytest.mark.filterwarnings("ignore:Polyfit may be poorly conditioned")
def test_every_count_stays_possible() -> None:
    gains = json.loads(Path("reports/prueba/sanidad.json").read_text(encoding="utf-8"))["mejora_vs_b"]
    assert set(gains) == set(MODELS) - {"b"}
    ok = possible_counts(*published(), gains) & verdicts_allow() & flags_allow(test_municipalities()[0])
    ok &= replayed_intervals_allow(published()[1])
    every_one = bool(ok.any(axis=1).all() and ok.any(axis=0).all())
    del ok  # a failing test prints what it compares, and CI logs are public: never the counts still possible
    assert every_one, "a published figure rules out a count of a hidden test municipality"


@pytest.mark.parametrize("which", ["scores", "shares"])
def test_the_attack_can_catch_a_precise_figure(which: str) -> None:
    """Plant figures at full precision for an invented pair of counts: the attack must single it out (or its sum)."""
    g, hidden = test_municipalities()
    fake = dict(zip(hidden, (3, 6), strict=True))
    if which == "scores":
        pred = pd.read_csv("reports/prueba/predicciones.csv")
        pred["y"] = pred["y"].fillna(pred["muni_2002"].map(fake))
        e = 100 * (pred["pred"] - pred["y"] / pred["n"]).abs()
        planted = [
            {
                "modelo": m,
                "mae_municipio": f"{e[pred['modelo'] == m].mean():.14f}",
                "mae_hogar": f"{np.average(e[pred['modelo'] == m], weights=pred.loc[pred['modelo'] == m, 'n']):.14f}",
            }
            for m in MODELS
        ]
        assert possible_counts(planted, []).sum() == 1
        return
    y = g["y"].fillna(pd.Series(fake))
    kind = pd.read_csv("reports/tipos_municipios/asignacion.csv").set_index("muni_2002")["tipo"].reindex(g.index)
    planted = [{"tipo": str(k), "cuota_2018": f"{y[kind == k].sum() / g['n'][kind == k].sum():.15f}"} for k in (1, 2)]
    assert possible_counts([], planted).sum() < LIMIT * LIMIT / 2


@pytest.mark.parametrize("folder", ["prediccion", "prueba"])
def test_department_errors_cover_shown_municipalities_only(folder: str) -> None:
    """Each error is the mean over the municipalities whose count is shown, so it says nothing about a hidden one."""
    p = pd.read_csv(f"reports/{folder}/predicciones.csv").dropna(subset=["y"])
    p["error"] = 100 * (p["pred"] - p["y"] / p["n"]).abs()
    mean = p.pivot_table(index="departamento", columns="modelo", values="error", aggfunc="mean")
    count = p[p["modelo"] == "b"].groupby("departamento").size()
    for r in rows(f"reports/{folder}/errores_departamento.csv"):
        dep = int(r["departamento"])
        assert int(r["municipios"]) == count[dep]
        assert all(float(r[m]) == pytest.approx(mean.loc[dep, m], abs=0.00501) for m in MODELS), dep


@pytest.mark.parametrize("path", PRECISE)
def test_tables_over_hidden_municipalities_are_rounded(path: str) -> None:
    table = rows(path)
    limits = {col: most for col, most in MAX_DECIMALS.items() if col in table[0]}
    pinned = json.loads(Path("config/score_tables.json").read_text(encoding="utf-8"))["rounded"][path]
    assert set(pinned) == set(limits), f"{path}: a column was renamed, added or removed"
    for r in table:
        for col, most in limits.items():
            assert decimals(r[col] or "0") <= most, (path, col)


def leaves(node: object, key: str = "") -> itertools.chain[tuple[str, object]]:
    """Yield (nearest named key, value) for every leaf of a JSON document."""
    if isinstance(node, dict):
        return itertools.chain.from_iterable(leaves(v, key if k in MODELS else k) for k, v in node.items())
    if isinstance(node, list):
        return itertools.chain.from_iterable(leaves(v, key) for v in node)
    return itertools.chain([(key, node)])


@pytest.mark.parametrize("path", sorted(JSON_PRECISE))
def test_summaries_over_hidden_municipalities_are_rounded(path: str) -> None:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    seen = [(k, v) for k, v in leaves(doc) if k in JSON_KEYS or k.startswith("ganancia")]
    assert seen, "no key matched: the list of keys is stale"
    assert [(k, v) for k, v in seen if isinstance(v, float) and decimals(repr(v)) > JSON_PRECISE[path]] == []


def test_municipal_effects_of_hidden_rows_are_empty() -> None:
    """A municipal effect solves for its own count together with the coefficients, so a hidden row shows none."""
    hidden = {r["muni_2002"] for r in rows("reports/gap_map.csv") if r["y"] == ""}
    assert [r["muni_2002"] for r in rows("reports/residuos/efectos.csv") if r["muni_2002"] in hidden and r["re"]] == []


def test_sensitivity_runs_publish_no_municipal_row() -> None:
    """Coefficients, scores and gains only (docs/rule-sensitivity.md): no place, prediction or count."""
    allowed = {"corrida", "modelo", "termino", "signo_estable", "estable", "supera_b", "calibrado", "cambio", "motivo"}
    allowed |= {"se_movio", "publicado", "publicado_inf", "publicado_sup", "estimado", *MAX_DECIMALS} - set(MODELS)
    files = sorted(Path("reports/sensibilidad").iterdir())
    assert [f.name for f in files] == ["comparacion.csv", "modelos_tema.csv", "puntajes.csv"]
    for f in files:
        assert set(rows(str(f))[0]) <= allowed, f
        assert all(decimals(r["estimado"]) <= 4 for r in rows(str(f)) if "estimado" in r), f


def test_one_hidden_count_cannot_move_a_sensitivity_score_by_a_printed_step() -> None:
    """The runs publish no prediction. Even a reader who rebuilt them would see less than one unit of the last digit."""
    g = pd.read_csv("reports/gap_map.csv").set_index("muni_2002")
    g = g[g["conjunto"] != "prueba"]
    parents = set(pd.read_csv("data/crosswalk/crosswalk_2018_to_2002.csv")["cod_padre_2018"])
    hidden = g[g["y"].isna() & (g["n"] >= 1000)]
    assert len(hidden) > 0
    assert not parents & set(hidden.index)  # so the run without them differs from the control only by shown counts
    most = LIMIT - 1
    for r in rows("reports/sensibilidad/puntajes.csv"):
        kept = g[~g.index.isin(parents)] if r["corrida"] == "sin_divididos" else g
        assert 100 * most / hidden["n"].min() / len(kept) < 2 * half_unit(r["mae_municipio"])
        assert 100 * most / kept["n"].sum() < 2 * half_unit(r["mae_hogar"])


def test_flags_of_the_hidden_test_municipalities_say_nothing_new() -> None:
    """A "less" flag puts the share under the interval; that must hold for every count from 0 to 9 already."""
    g, hidden = test_municipalities()
    p = pd.read_csv("reports/prueba/predicciones.csv")
    lo = p[p["modelo"] == "c"].set_index("muni_2002")["lo"]
    for h in hidden:
        low = (LIMIT - 1) / g["n"][h] < lo[h] or lo[h] <= 0
        assert low if g["marca"][h] == "menos" else lo[h] <= 0


def tracked_text() -> list[str]:
    """Return every tracked text file of the project outside the study inputs, which D-35 keeps whole."""
    names = subprocess.run([GIT, "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")  # noqa: S603 - fixed arguments
    return [
        n
        for n in names
        if n.endswith((".md", ".json", ".jsonl", ".txt", ".py", ".ts", ".tsx", ".html", ".log"))
        and not n.startswith(("data/", "models/", "extraction/"))
        and Path(n).exists()
    ]


def test_no_text_prints_a_count_beside_the_households_of_a_hidden_municipality() -> None:
    """Catches "N of 16,573 households" and a JSON record with both numbers, in any tracked text or saved agent run."""
    homes = [int(r["n"]) for r in rows("reports/gap_map.csv") if r["y"] == ""]
    one = "|".join(f"{n:,}|{n}" for n in homes)
    said = re.compile(rf"\d+ (?:of|de|out of) (?:its )?(?:{one})(?![\d,])")
    record = re.compile(rf'"hogares": (?:{one}),\s*"hogares_emig[a-z_0-9]*": \d')
    bad = []
    for name in tracked_text():
        text = Path(name).read_text(encoding="utf-8", errors="ignore")
        if said.search(text) or record.search(text):
            bad.append(name)
    assert bad == []


SENTENCE = re.compile(r'(?:[^.\n"\\]|\.(?=\d))+')
SLOPE = r"slope(?: of| is| was| on the test departments (?:is|was)|,)? [\u2212-]?(\d\.\d+)"


def test_prose_quotes_only_the_published_test_figures() -> None:
    """The results page, cards and written answers quote test slopes and gains; each must be the published one."""
    scores = rows("reports/prueba/puntajes.csv")
    slopes = {f"{float(r['pendiente']):.2f}" for r in scores}
    dev_slopes = {f"{float(r['pendiente']):.2f}" for r in rows("reports/prediccion/puntajes.csv")}
    page = Path("docs/results-prediction.md").read_text(encoding="utf-8")
    for r in scores:
        line = next(x for x in page.splitlines() if re.match(rf"\| \(.*\| \**{r['mae_municipio']}\** \|", x))
        cells = [c.strip() for c in line.strip("|").split("|")]
        assert cells[4] == f"{float(r['pendiente']):.2f}"
        assert cells[5] == f"{100 * float(r['cobertura_90']):.0f}%"
        assert (cells[6] == "withheld") == (r["calibrado"] == "")
    seen, bad = 0, []
    for name in [n for n in tracked_text() if n.startswith(("docs/results-", "docs/model-card", "results/agent/"))]:
        text = Path(name).read_text(encoding="utf-8", errors="ignore")
        on_test = re.findall(r"test departments[^.|]{0,40}model[^|]{0,60}?slope (\d\.\d+)", text)
        on_test += re.findall(r"[Tt]est[ -]department[^\n.\"]*?\(pendiente\)[^\n.\"]*?(\d\.\d+)", text)
        about_test = [s for s in SENTENCE.findall(text) if re.search(r"test[ -]departments|prueba", s, re.I)]
        said = [x for s in about_test for x in re.findall(SLOPE, s)]
        on_test += [x for x in said if x not in dev_slopes]  # a sentence may set the development slope beside it
        gains = re.findall(r"gained \+(\d\.\d+)", text)
        seen += len(on_test) + len(gains)
        bad += [name for x in on_test if x not in slopes] + [name for x in gains if decimals(x) > 2]
    assert seen > 0
    assert bad == []


# Committed rules and pre-registrations are append-only: their text stays as written, so they are not read here.
RULES = re.compile(r"/(?:rule|prereg)-[^/]*\.md$|/RULE\.md$")
TEST_COVERAGE = re.compile(
    r"(\d+(?:\.\d+)?)% (?:(?:of|on|in|over|for) )?(?:the |all )?(?:\d+ )?(?:shown )?test\b"
    r"|\btest\b(?: (?:departments|municipalities|set))?(?: (?:it )?(?:is|was)|:)? (\d+(?:\.\d+)?)%",
    re.I,
)


def unpublished_coverages(text: str) -> list[str]:
    """Return the test coverages a text gives that the published table, over shown municipalities, does not hold."""
    shares = [100 * float(r["cobertura_90"]) for r in rows("reports/prueba/puntajes.csv")]
    table = {f"{s:.{d}f}" for s in shares for d in (0, 1)}
    about = [s for s in SENTENCE.findall(" ".join(text.split())) if re.search(r"cover(?:age|ed|s)\b", s, re.I)]
    said = [a or b for s in about for a, b in TEST_COVERAGE.findall(s)]
    return [x for x in said if x not in table]


def test_the_coverage_reader_can_catch_and_can_pass() -> None:
    """Plant an invented figure in three phrasings; then the published one and a development one, which must pass."""
    for bad in (
        "(x)'s 90% coverage is 70.1% in development (too narrow) and 12.3% on test.",
        "its 90% intervals covered 70.1% of development and 12.3% of test municipalities",
        "coverage on the test municipalities was 12.3%, too low",
    ):
        assert unpublished_coverages(bad) == ["12.3"]
    shown = 100 * float(next(r for r in rows("reports/prueba/puntajes.csv") if r["modelo"] == "e")["cobertura_90"])
    for good in (
        f"90% coverage is 70.1% in development and {shown:.1f}% on the 63 shown test municipalities",
        "coverage is 70.1% in development, too low",
        "the share was 12.3% on test",
    ):
        assert unpublished_coverages(good) == []


def test_pages_give_only_the_published_test_coverages() -> None:
    """Cards, check pages and results pages: a test coverage covers the shown municipalities only (D-40)."""
    pages = [p for p in Path("docs").rglob("*") if p.suffix in {".md", ".csv"} and not RULES.search(str(p))]
    assert len(pages) > 100
    assert not any(unpublished_coverages(p.read_text(encoding="utf-8")) for p in pages), "see D-40"


OTHER_WORDS = re.compile(
    r"\bthe (?:only )?(?:one|model)(?: that| to| which)? fail(?:s|ed|ing)? (?:the )?calibration"
    r"|\bonly \(?\w\)? fail|calibration pattern revers|revers\w+ the development pattern",
    re.I,
)


def test_calibration_wording_matches_the_results_page() -> None:
    """Texts describe calibration in the words of the results page."""
    assert OTHER_WORDS.search("(x) is the one that fails calibration")
    assert OTHER_WORDS.search("the calibration pattern reverses")
    assert not OTHER_WORDS.search("(x) fails calibration")
    texts = [n for n in tracked_text() if not n.startswith("tests/")]
    assert [n for n in texts if OTHER_WORDS.search(Path(n).read_text("utf-8", errors="ignore"))] == []


def test_the_questions_expect_the_published_test_figures() -> None:
    """An expected answer is a published figure too."""
    table = {r["modelo"]: r for r in rows("reports/prueba/puntajes.csv")}
    asked = [json.loads(x)["expected"] for x in Path("agent/questions_dev.jsonl").read_text("utf-8").splitlines()]
    asked = [e for e in asked if e and e.get("table") == "prueba_puntajes"]
    assert asked
    for e in asked:
        col, model = re.fullmatch(r"SELECT (\w+) FROM prueba_puntajes WHERE modelo = '(\w+)'", e["sql"]).groups()
        assert e["value"] == float(table[model][col])


def test_the_quoted_lowest_share_is_a_shown_one() -> None:
    """The smallest share of all 266 belongs to a hidden municipality, so quoting it narrows that count."""
    gap = [r for r in rows("reports/gap_map.csv") if r["y"] and r["conjunto"] == "desarrollo"]
    lowest = f"{min(float(r['observado']) for r in gap):.2f}"
    quoted = []
    for name in tracked_text():
        text = Path(name).read_text(encoding="utf-8", errors="ignore")
        quoted += [(name, x) for x in re.findall(r"from (\d\.\d+)% to 32\.41%", text)]
    assert quoted
    assert [q for q in quoted if q[1] != lowest] == []


def test_saved_agent_runs_hold_no_precise_figure() -> None:
    """The agent's saved queries return the same tables: their figures are rounded the same way."""
    bad, seen = set(), 0
    for name in [n for n in tracked_text() if re.fullmatch(r"results/agent/.*/answers\.jsonl", n)]:
        for line in Path(name).read_text(encoding="utf-8").splitlines():
            for table in tables_in(json.loads(line)):
                for col, most in MAX_DECIMALS.items():
                    if col not in table["columns"] or col in ("ic_inf", "ic_sup"):
                        continue
                    if col in MODELS and "municipios" not in table["columns"]:
                        continue
                    i = table["columns"].index(col)
                    values = [r[i] if isinstance(r, list) else r[col] for r in table["rows"]]
                    seen += len(values)
                    if any(isinstance(v, float) and decimals(repr(v)) > most for v in values):
                        bad.add((name, col))
    assert seen > 0, "no saved table was read: the format changed"
    assert bad == set()


def tables_in(node: object) -> list[dict[str, list]]:
    """Return every {columns, rows} result inside a saved answer."""
    if isinstance(node, dict):
        here = [node] if isinstance(node.get("columns"), list) and isinstance(node.get("rows"), list) else []
        return here + [t for v in node.values() for t in tables_in(v)]
    return [t for v in node for t in tables_in(v)] if isinstance(node, list) else []


def replayed_intervals_allow(shares: list[dict[str, str]]) -> np.ndarray:
    """Return which pairs of counts fit the intervals of the test shares by type, resampled again from their seed."""
    g, hidden = test_municipalities()
    kind = pd.read_csv("reports/tipos_municipios/asignacion.csv").set_index("muni_2002")["tipo"].reindex(g.index)
    ok = np.ones((LIMIT, LIMIT), bool)
    for row in shares:
        part = g[kind == int(row["tipo"])]
        rng = np.random.default_rng(child_seed(2, 2 * int(row["tipo"]) - 1, 4))  # src/types_muni.py, shares()
        draws = [rng.integers(0, len(part), len(part)) for _ in range(2000)]
        n = part["n"].to_numpy()
        inside = [h for h in hidden if h in part.index]
        for pair in itertools.product(range(LIMIT), repeat=len(inside)):
            y = part["y"].fillna(pd.Series(dict(zip(inside, pair, strict=True)), dtype=float)).to_numpy()
            ends = np.quantile([y[d].sum() / n[d].sum() for d in draws], [0.025, 0.975])
            near = [
                abs(e - float(row[c])) <= half_unit(row[c]) for e, c in zip(ends, ("ic_inf", "ic_sup"), strict=True)
            ]
            chosen = dict(zip(inside, pair, strict=True))
            ok[tuple(chosen.get(h, slice(None)) for h in hidden)] &= all(near)
    return ok


def test_the_attack_can_catch_a_replayed_interval() -> None:
    """Plant the 4-decimal interval of an invented pair of counts: the replay must rule counts out."""
    g, hidden = test_municipalities()
    kind = pd.read_csv("reports/tipos_municipios/asignacion.csv").set_index("muni_2002")["tipo"].reindex(g.index)
    part = g[kind == kind[hidden[0]]]
    y = part["y"].fillna(pd.Series(dict(zip(hidden, (3, 6), strict=True)))).to_numpy()
    tipo = int(kind[hidden[0]])
    rng = np.random.default_rng(child_seed(2, 2 * tipo - 1, 4))
    draws = [rng.integers(0, len(part), len(part)) for _ in range(2000)]
    low, high = np.quantile([y[d].sum() / part["n"].to_numpy()[d].sum() for d in draws], [0.025, 0.975])
    planted = [{"tipo": str(tipo), "ic_inf": f"{low:.4f}", "ic_sup": f"{high:.4f}"}]
    assert int(replayed_intervals_allow(planted).sum()) < LIMIT * LIMIT


def test_the_attack_can_catch_a_second_flag() -> None:
    """Plant an invented pair of flags, "less" at 90% and none at 95%: they must rule counts out."""
    g, hidden = test_municipalities()
    planted = g.loc[hidden].assign(marca="menos", marca_95="ninguno")
    assert flags_allow(planted).sum() < LIMIT * LIMIT / 2


def test_no_test_set_count_of_the_second_flag() -> None:
    """The summary's 95% counts cover the development municipalities only: no shown test municipality is flagged."""
    s = json.loads(Path("reports/gap_map_resumen.json").read_text(encoding="utf-8"))
    assert set(s["total"]) == set(s["por_conjunto"]["prueba"]) == {"marca"}
    assert set(s["por_conjunto"]["desarrollo"]) == {"marca", "marca_95"}


def result_tables(node: object) -> list[dict[str, Any]]:
    """Return every query result (columns and rows) inside a saved answer."""
    if isinstance(node, dict):
        here = [node] if isinstance(node.get("columns"), list) and isinstance(node.get("rows"), list) else []
        return here + [t for v in node.values() for t in result_tables(v)]
    return [t for v in node for t in result_tables(v)] if isinstance(node, list) else []


def test_saved_answers_do_not_show_the_second_flag() -> None:
    """A saved query result shows the 95% flag for development municipalities only, not how test ones split."""
    development = pd.read_csv("reports/gap_map.csv")["conjunto"].eq("desarrollo").sum()
    seen = 0
    for path in sorted(Path("results/agent").glob("dev-*/answers.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            for t in result_tables(json.loads(line)):
                if "marca_95" not in t["columns"]:
                    continue
                seen += 1
                where = (path.parent.name, json.loads(line)["answer"]["qid"])
                if "conjunto" in t["columns"]:
                    test = [r for r in t["rows"] if r["conjunto"] != "desarrollo"]
                    assert len(test) <= 1, where
                    assert all(r["marca_95"] == "[withheld]" for r in test), where
                else:  # counts by flag: they must cover the development municipalities and no others
                    counts = [next(v for v in r.values() if isinstance(v, int)) for r in t["rows"]]
                    assert sum(counts) == development, where
    assert seen
