"""Check scripts that were run once on files the repository does not hold, here on small made-up files.

Each answer is worked out again in this file, with other code.
"""

import ast
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats
from scipy.special import expit

from tests import mixed_models as mm
from tests.test_r_known_answers import INPUTS, KEYS, _cells, _people

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / "docs/checks"
REPLICA = CHECKS / "design-power/replica"
ONE_THREAD = dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"], "1")


def _run(script: Path, *args: object, cwd: Path = ROOT, home: Path | None = None) -> str:
    """Run a script as a person would and return what it printed."""
    env = {**os.environ, **ONE_THREAD, **({"HOME": str(home)} if home else {})}
    command = [sys.executable, str(script), *map(str, args)]
    done = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=False)  # noqa: S603
    assert done.returncode == 0, done.stderr[-2000:]
    return done.stdout


def _bands(people: list[int]) -> tuple[str, str, str]:
    """Return the size, children and elderly bands of a household from its members' ages."""
    size, kids, old = len(people), sum(a < 10 for a in people), sum(a >= 60 for a in people)
    return (
        "1-2" if size <= 2 else "3-4" if size <= 4 else "5-6" if size <= 6 else "7+",
        "0" if not kids else "1-2" if kids <= 2 else "3+",
        "1+" if old else "0",
    )


def test_without_add_back(tmp_path: Path) -> None:
    """part3_households/without_add_back.py: both counts of 2008, by type, in the development departments only."""
    r = np.random.default_rng(8)
    people, homes, gone, rows = [], [], [], []
    types = {
        tuple(t[:5]): int(t[5]) for t in pd.read_csv(ROOT / "reports/tipos_hogares/patrones.csv", dtype=str).to_numpy()
    }
    for h in range(400):
        town, area = int(r.choice([101, 905, 1701, 1201])), int(r.integers(1, 3))  # 1201 is in a department left out
        ages = [int(r.integers(20, 85)), *map(int, r.integers(0, 90, r.integers(0, 8)))]
        homes.append([town, h, 1, area, 1, 0, 0])
        people += [[town, h, 1, 1 if i == 0 else 3, 1, a, 5, "", 3] for i, a in enumerate(ages)]
        left = [
            (int(r.integers(0, 60)), int(r.choice([2005, 2008, 2012, 2018, 9999]))) for _ in range(r.integers(0, 3))
        ]
        gone += [[town, h, 1, 1, a, y] for a, y in left]
        if town == 1201:
            continue
        stayed = [a - 10 for a in ages if a >= 10]
        back = stayed + [a - (y - 2008) for a, y in left if 2008 <= y <= 2018 and a - (y - 2008) >= 0]
        flag = any(2008 <= y <= 2018 for _, y in left)
        rows += [
            ("reb", types[(str(area), "3", *_bands(back))], flag),
            ("stay", types[(str(area), "3", *_bands(stayed))], flag),
        ]
    folder = tmp_path / "Documents/Datos Guatemala/db_csv_"
    folder.mkdir(parents=True)
    key = ["MUNICIPIO", "NUM_VIVIENDA", "NUM_HOGAR"]
    for name, columns, data in (
        ("PERSONA - BDP.csv", [*key, "PCP5", "PCP6", "PCP7", "PCP12", "PCP15", "PCP17_A"], people),
        ("HOGAR_BDP.csv", [*key, "AREA", "PEI1", "PEI2", "PEI2_E"], homes),
        ("MIGRACION_BDP.csv", [*key, "PEI3", "PEI4", "PEI5"], gone),
    ):
        pd.DataFrame(data, columns=columns).to_csv(folder / name, index=False)
    want = []
    t = pd.DataFrame(rows, columns=["v", "type", "flag"])
    for v, d in t.groupby("v"):
        want.append(f"{v} N {len(d)}")
        want += [f"{k} {len(e)} {round(e['flag'].mean(), 4)}" for k, e in d.groupby("type")]
        want.append(f"emigrant hh in type3: {((d['type'] == 3) & d['flag']).sum()} of {d['flag'].sum()}")
    got = [
        " ".join(line.split())
        for line in _run(CHECKS / "part3_households/without_add_back.py", home=tmp_path).splitlines()
    ]
    assert got == want


def _irls(x: np.ndarray, y: np.ndarray, n: np.ndarray) -> np.ndarray:
    """Return a binomial regression's coefficients by Newton steps."""
    return mm.at_sds(mm.Data(y, n, x, []), np.empty(0)).beta


def test_hostile_review(tmp_path: Path) -> None:
    """municipal-history/hostile_review.py: the errors with history and the urban share's slopes, on made-up counts."""
    d = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    r = np.random.default_rng(6)
    dep, n = d["departamento"].to_numpy(), d["hogares"].to_numpy(float)
    urban, size = (
        d["a1__urbana"] / d["a1__poblacion_total"],
        d["a3__poblacion_locales_particulares"] / d["b1__total_hogares"],
    )
    real = -3.5 + r.normal(0, 0.5, 30)[dep] + r.normal(0, 0.7, len(d)) - 0.8 * urban.to_numpy()
    k, y = (r.binomial(n.astype(int), expit(real + r.normal(0, 0.2, len(d)))).astype(float) for _ in range(2))
    work = tmp_path / "gtm-work/municipal-history"
    work.mkdir(parents=True)
    pd.DataFrame(
        {
            "muni_2002": d["muni_2002"],
            "departamento": dep,
            "early": k,
            "late": y,
            "late09": y,
            "both_periods": 0,
            "n": n,
        }
    ).astype(int).to_csv(work / "municipal_history.csv", index=False)
    script = tmp_path / "hostile_review.py"  # the same script without its last loop, 240 simulated studies
    text = (CHECKS / "municipal-history/hostile_review.py").read_text(encoding="utf-8")
    head, loop = text.split("# where harsh must be to match\n")
    assert loop.count("for ") == 2
    script.write_text(head.replace("parents[1]", "parents[0]"), encoding="utf-8")
    shutil.copy(CHECKS / "plain_errors.py", tmp_path)
    said = _run(script, home=tmp_path)
    hist, out = np.log((k + 0.5) / (n - k + 0.5)), np.log((y + 0.5) / (n - y + 0.5))
    seen = d["hogares_emig_2008_2018"].to_numpy(
        float
    )  # the script scores the study's own outcome, from the public table
    error = np.zeros(len(d))
    for g in np.unique(dep):
        tr = dep != g
        x = np.column_stack([np.ones(len(d)), (hist - hist[tr].mean()) / hist[tr].std()])
        error[~tr] = 100 * abs(expit(x[~tr] @ _irls(x[tr], seen[tr], n[tr])) - seen[~tr] / n[~tr])
    assert float(said.split()[1]) == pytest.approx(error.mean(), abs=6e-3)
    hot = mm.one_hot(dep)
    u, s = urban.to_numpy() / urban.std(), size.to_numpy() / size.std()

    def slopes(*x: np.ndarray) -> list[float]:
        return list(np.linalg.lstsq(np.column_stack([*x, hot]), out, rcond=None)[0][: len(x)])

    words = said.replace("\n", " ").split()
    numbers = [float(w) for a, w in pairwise(words) if a in ("x1", "x2", "x3")]
    want = [*slopes(u), *slopes(u, hist), *slopes(u, hist, s), *slopes(hist, s)]
    np.testing.assert_allclose(numbers, want, atol=6e-4)
    inner = [v - hot @ np.linalg.lstsq(hot, v, rcond=None)[0] for v in (u, hist, out)]
    a, b, c = inner[0] @ inner[0], inner[0] @ inner[1], 0.5 * inner[1] @ inner[1]
    half = (inner[0] @ inner[2] * c - b * (inner[1] @ inner[2])) / (a * c - b * b)
    line = next(x for x in said.splitlines() if "if reliability 0.5" in x)
    assert float(line.split("[")[1].split()[0]) == pytest.approx(half, abs=6e-4)


def _moments(folder: Path) -> tuple[np.ndarray, np.ndarray]:
    """Write made-up moments of the inputs for the replica's worlds, and return the two covariance matrices."""
    r = np.random.default_rng(4)
    sizes = [14] * 14 + [18, 18, 17, 17]
    z = stats.norm.ppf((np.arange(18) + 0.5) / 18)
    a, b = r.normal(size=(2, 12, 12)) * 0.15
    between, within = np.eye(12) * 0.35 + a @ a.T, np.eye(11) * 0.6 + b[:11] @ b[:11].T
    (folder / "moments.json").write_text(
        json.dumps(
            {
                "sizes": sizes,
                "z": list(z),
                "Sb": between.tolist(),
                "Sw": within.tolist(),
                "logn_mean": 8.9,
                "logn_sd": 0.8,
            }
        ),
        encoding="utf-8",
    )
    return between, within


STUB = '''"""Stands for proc.py: no model is fitted here."""
import numpy as np
def predict(z, X, dep, fold, k, n, models="abcdef"):
    return {m: np.full(len(k), k.sum() / n.sum()) for m in models}
def verdict(out, k, n, cl, rng, B=2000, extra=None):
    err = {**{m: 100 * abs(p - k / n) for m, p in out.items()}, **(extra or {})}
    return {m: float(e.mean()) for m, e in err.items()}, {}, {}
'''


@pytest.fixture
def replica(tmp_path: Path) -> Path:
    """Copy the replica's scripts beside made-up moments, with a stand-in for the models."""
    folder = tmp_path / "checks/design-power/replica"
    folder.mkdir(parents=True)
    shutil.copy(CHECKS / "plain_errors.py", tmp_path / "checks")
    for name in ("run.py", "check.py", "world.py", "factor.json"):
        shutil.copy(REPLICA / name, folder)
    (folder / "proc.py").write_text(STUB, encoding="utf-8")
    _moments(folder)
    return folder


def test_replica_run(replica: Path) -> None:
    """design-power/replica/run.py: each dataset from its own seed, and the errors of the two perfect predictors."""
    _run(replica / "run.py", "out.jsonl", 0, 1, 0, 2, "A", "line:0", "line:0.5", "rand:0", cwd=replica)
    saved = {
        (j["c"], j["i"]): j["v"]
        for j in map(json.loads, (replica / "out.jsonl").read_text(encoding="utf-8").splitlines())
    }
    assert len(saved) == 6
    spec = importlib.util.spec_from_file_location("replica_world", replica / "world.py")
    assert spec
    assert spec.loader
    world = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(world)
    factor = json.loads((replica / "factor.json").read_text(encoding="utf-8"))["A"]
    for cell, gain in (("line:0", 0.0), ("line:0.5", 0.5)):
        made = world.World(factor, "line", gain)
        for i in range(2):
            d = made.draw(np.random.default_rng([2026, ord("A"), 1, int(100 * gain), i]))
            share = d["k"] / d["n"]
            for name in ("orz", "orx"):
                want = 100 * np.abs(d["oracle_" + name[-1]] - share).mean()
                assert saved[(cell, i)][name] == pytest.approx(want, abs=1e-9)
            assert saved[(cell, i)]["a"] == pytest.approx(
                100 * np.abs(d["k"].sum() / d["n"].sum() - share).mean(), abs=1e-9
            )


def test_replica_check(replica: Path) -> None:
    """design-power/replica/check.py: all three true gains are looked at, and a larger one needs a stronger signal."""
    lines = [x.split() for x in _run(replica / "check.py", cwd=replica).splitlines()]
    amps = {float(x[0]): float(x[2]) for x in lines if x[1:2] == ["amp"]}
    assert list(amps) == [0.5, 1.0, 1.5]
    assert 0 < amps[0.5] < amps[1.0] < amps[1.5]
    assert [x[0] for x in lines if "sec" in x] == ["c", "d", "e", "f"]


@pytest.mark.parametrize(
    ("script", "function"), [("ablate.py", "white"), ("ablate2.py", "white"), ("world.py", "weights")]
)
def test_replica_weights(tmp_path: Path, script: str, function: str) -> None:
    """The signal's weights: variance 1, the department share asked for, and a second index unrelated to the first."""
    between, within = _moments(tmp_path)
    a = between[0, 1:] / between[0, 0]
    sbz = between[1:, 1:] - np.outer(a, between[0, 1:])
    tree = ast.parse((REPLICA / script).read_text(encoding="utf-8"))
    tree.body = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == function]
    names = {"np": np, "W": type("W", (), {"SBZ": sbz, "SW": within}), "T": sbz + within, "SBZ": sbz, "SW": within}
    exec(compile(tree, script, "exec"), names)  # noqa: S102 - the script's own function, without running the script
    r = np.random.default_rng(3)
    for _ in range(20):
        first = names[function](r, 0.3, None)
        second = names[function](r, 0.45, first)
        for w, share in ((first, 0.3), (second, 0.45)):
            assert w @ (sbz + within) @ w == pytest.approx(1, abs=1e-9)
            assert w @ sbz @ w == pytest.approx(share, abs=1e-8)
        assert abs(first @ sbz @ second) < 1e-8
        assert abs(first @ within @ second) < 1e-8


@pytest.fixture
def paths() -> object:
    """Leave the import path and the modules of a check as they were."""
    before, loaded = list(sys.path), set(sys.modules)
    yield None
    sys.path[:] = before
    for name in set(sys.modules) - loaded:
        if not name.startswith(("numpy", "scipy", "pandas", "sklearn")):
            sys.modules.pop(name)


def _load(path: Path) -> object:
    """Import a script from its path."""
    spec = importlib.util.spec_from_file_location("loaded_" + path.stem, path)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.filterwarnings("ignore")
def test_fragility(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, paths: object) -> None:
    """part4-robustness/fragility.py: at each department SD, the other SD searched again, the criterion and Holm."""
    monkeypatch.syspath_prepend(str(CHECKS / "part4-replication"))
    monkeypatch.syspath_prepend(str(CHECKS / "part4-variance"))
    monkeypatch.syspath_prepend(str(CHECKS / "part4-robustness"))
    monkeypatch.delitem(sys.modules, "report", raising=False)  # another check's report.py, left by an earlier test
    script = _load(CHECKS / "part4-robustness/fragility.py")
    d = _people()
    d["muni_2002"] = d["dep"] * 100 + d["muni_2002"] % 100
    d[["muni_2002", *INPUTS]].to_csv(tmp_path / "train.csv", index=False)
    d[["muni_2002", "dep", *KEYS, "py", "ev"]].to_parquet(tmp_path / "sin.parquet")
    model, names = _cells(d)
    top = mm.best(model, [0.5, 0.5])
    (tmp_path / "fit_sin.json").write_text(json.dumps({"best": {"sds": list(top.sds)}}), encoding="utf-8")
    (tmp_path / "docs/checks/part4-robustness").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    script.main([str(tmp_path / "train.csv"), str(tmp_path)])
    out = pd.read_csv(tmp_path / "docs/checks/part4-robustness/fragilidad.csv")
    assert sorted(out["sd_departamento"]) == pytest.approx(sorted([0.4, 0.5, 0.6, 0.7, 0.95, round(top.sds[0], 4)]))
    first = len(names) - len(INPUTS)
    for row in out.to_dict("records"):
        fit = mm.at_sds(model, np.array([row["sd_departamento"], row["sd_municipio"]]))
        for move in (0.9, 0.98, 1.02, 1.1):  # the other SD is at its best
            other = mm.at_sds(model, np.array([row["sd_departamento"], move * row["sd_municipio"]]))
            assert fit.score <= other.score
        assert row["criterio_bajo_el_mejor"] == pytest.approx(fit.score - top.score, abs=3e-4)
        p = 2 * stats.norm.sf(np.abs(fit.beta[first : len(names)] / np.sqrt(np.diag(fit.cov))[first : len(names)]))
        order, high = np.argsort(p), 0.0
        for rank, j in enumerate(order):
            high = max(high, min(1.0, (12 - rank) * p[j]))
            assert row[INPUTS[j]] == pytest.approx(high, abs=2e-3), INPUTS[j]


def test_neighbour_audit_draws(monkeypatch: pytest.MonkeyPatch, paths: object) -> None:
    """neighbour-intervals/audit/fitted.py: the counts of a simulated study, made again from the same seed."""
    folder = CHECKS / "neighbour-intervals/audit"
    monkeypatch.syspath_prepend(str(folder))
    script = _load(folder / "fitted.py")
    script.m.setup()
    monkeypatch.setattr(script.m, "analyse", lambda y: (y,))
    g = script.m.G
    for place, name, town, dep, near in ((2, "exp50", 0.49, 0.40, 0.69), (3, "exp150", 0.52, 0.33, 0.70)):
        r = np.random.default_rng([778, place, 5])
        logit = np.full(len(g["f"]), g["mu"]) + dep * r.normal(size=18)[g["code"]] + town * r.normal(size=266)
        logit += near * g["root"][name] @ r.normal(size=266)
        for condition in [c for _, c in g["conds"] if c != "emig_previa_1992_2002_pct"]:
            heavy = r.standard_t(df=3, size=18)[g["code"]]  # variance 3
            logit += 0.17 * heavy / 3**0.5 * g["f"][condition].to_numpy(float)
        label, y = script.one((name, 5))
        assert label == name
        assert (y == r.binomial(g["n"].astype(int), expit(logit))).all()
