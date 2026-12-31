"""Simulate the study's comparison many times. Run from the project folder.

Quick look, under a minute: .venv/bin/python docs/checks/design-power/run.py quick
Everything, several hours with 4 processes: .venv/bin/python docs/checks/design-power/run.py all WORK [PROCESSES]
Two datasets of every cell made again: .venv/bin/python docs/checks/design-power/run.py again WORK
WORK is a folder outside the repository: one line per dataset (26 MB), and a stopped run goes on where it was.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: F401 - a missing file or argument is told in one line

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import power_models as pm
import power_world as pw

PROCESSES = 4
FIVE = ["a", "b", "c", "d", "e", "el"]
ONE = ["b", "c"]
MAX_SINGLE = 80  # above this many departments, folds are 40 groups of whole departments
SCREEN: dict[str, dict[str, Any]] = {
    "signal mostly within": {"ratio_mult": 0.25}, "signal mostly between": {"ratio_mult": 3.0},
    "department share halved": {"share_mult": 0.5}, "department share times 1.5": {"share_mult": 1.5},
    "heavy tails": {"tail": 3}, "no size pattern": {"_size_slope": 0.0}, "step": {"form": "step"},
    "combination": {"form": "product"}, "spread times 0.92": {"_spread": 0.92},
}  # fmt: skip
CLOSER = {"vary": 0.235, "alike": 0.4}  # amendment 4: weights that differ by department, neighbours that are alike
STRONG = {"vary": 0.326, "alike": 0.6}
Cell = dict[str, Any]


def cell(  # noqa: PLR0913 - what defines a cell
    datasets: int, stream: int, gain: float, options: dict[str, Any], models: list[str], folds: str = "department"
) -> Cell:
    """Describe one cell; `stream` is the seed's second part, so cells of a stream share their datasets."""
    return {"datasets": datasets, "stream": stream, "gain": gain, "options": options, "models": models, "folds": folds}


def cells(c: pw.World) -> dict[str, Cell]:
    """Return every cell of the check, by name: question | what changes | departments | true gain."""
    out: dict[str, Cell] = {}
    for g in (0, 0.25, 0.5, 1, 1.5, 2):
        out[f"power|today|18|{g}"] = cell(400, 1, g, {}, FIVE)
    for g in (0, 0.5, 1, 2):
        out[f"random folds|today|18|{g}"] = cell(200, 1, g, {}, [*FIVE, "cre"], "random")
    for name, o in SCREEN.items():
        out[f"power|{name}|18|1"] = cell(150, 1, 1, o, FIVE)
    for name, gains in {
        "step": {0.5: 100, 1.5: 100}, "combination": {0: 50, 0.5: 100, 1.5: 100},
        "no size pattern": {0: 100, 0.5: 100, 1.5: 50, 2: 50},
    }.items():  # fmt: skip
        for g, n in gains.items():
            out[f"power|{name}|18|{g}"] = cell(n, 1, g, SCREEN[name], FIVE)
    return out | designs(c) | closer(c)


def designs(c: pw.World) -> dict[str, Cell]:
    """Return the cells of question 2: one model named in advance, (c)."""
    out, o = {}, c["other"]
    for d in (18, 22, 30, 40, 60, 80, 120, 160, 240, 320):
        for g in (0, 0.5, 1):
            out[f"design|today|{d}|{g}"] = cell(1000 if d <= MAX_SINGLE else 500, 2, g, {}, ONE)
    history = {"_history": True, "z_muni": o["history_within"]}
    changes = {
        "second period": {"persistence": o["persistence"]}, "listing noise removed": {"noise_off": o["listing_noise"]},
        "half the noise removed": {"noise_off": o["half_noise"]}, "own history as baseline": history,
        "twice the municipalities": {"times": 2}, "four times the municipalities": {"times": 4},
    }  # fmt: skip
    for d in (18, 22, 30, 40, 60, 80, 120):
        for name, options in changes.items():
            if d <= MAX_SINGLE or "times" not in options:
                out[f"design|{name}|{d}|0.5"] = cell(600, 2, 0.5, options, ONE)
        out[f"design|own history as baseline|{d}|0"] = cell(600, 2, 0, history, ONE)
        for name in ("step", "no size pattern"):
            out[f"design|{name}|{d}|0.5"] = cell(600, 3, 0.5, SCREEN[name], ONE)
    for d in (34, 36, 38, 40, 42, 44):
        out[f"design|today, repeated|{d}|0.5"] = cell(3000, 3, 0.5, {}, ONE)
    return out


def closer(c: pw.World) -> dict[str, Cell]:
    """Return the cells of amendment 4: worlds whose intervals are as wide as the study's."""
    out, o = {}, c["other"]
    for g in (0, 0.25, 0.5, 1, 1.5, 2):
        out[f"closer power|today|18|{g}"] = cell(400, 1, g, CLOSER, FIVE)
        out[f"spread of (c)|today|18|{g}"] = cell(400, 1, g, {}, ONE)
    for g in (0.5, 1, 1.5):
        out[f"closer power|combination|18|{g}"] = cell(150, 1, g, CLOSER | SCREEN["combination"], FIVE)
    for g in (0.5, 1):
        out[f"closer power|strong|18|{g}"] = cell(200, 1, g, STRONG, FIVE)
    for g in (0, 0.5, 1):
        out[f"closer random folds|today|18|{g}"] = cell(200, 1, g, CLOSER, [*FIVE, "cre"], "random")
    changes: dict[str, dict[str, Any]] = {
        "today": {}, "twice the municipalities": {"times": 2}, "four times the municipalities": {"times": 4},
        "second period": {"persistence": o["persistence"]},
        "own history as baseline": {"_history": True, "z_muni": o["history_within"]},
    }  # fmt: skip
    for d in (18, 22, 30, 40, 60, 80, 120, 160, 240):
        for name, options in changes.items():
            if d <= MAX_SINGLE or name == "today":
                n = 500 if d > MAX_SINGLE else 1000 if name == "today" else 600
                for g in (0, 0.5, 1) if name == "today" else (0.5,):
                    out[f"closer design|{name}|{d}|{g}"] = cell(n, 2, g, CLOSER | options, ONE)
    return out


SIGNALS: dict[tuple[Any, ...], float] = {}


def world(c: pw.World, gain: float, options: dict[str, Any]) -> tuple[pw.World, float, dict[str, Any]]:
    """Apply a cell's changes to the settings; return them, the signal that is worth the gain, and what is left."""
    c, o = dict(c), dict(options)
    c["size_slope"] = o.pop("_size_slope", c["size_slope"])
    times = o.pop("_spread", 1)
    c["sd_dep"], c["sd_muni"] = c["sd_dep"] * times, c["sd_muni"] * times
    if o.pop("_history", False):
        shrink = c["other"]["history"]["sd_dep"] / c["sd_dep"]
        c |= c["other"]["history"]
        if "vary" in o:
            o["vary"] *= shrink
    form = o.get("form", "linear")
    key = (gain, c["sd_dep"], c["size_slope"], form)
    if key not in SIGNALS:
        SIGNALS[key] = pw.signal_for(c, gain, form)
    return c, SIGNALS[key], o


def one(job: tuple[str, int, Cell, pw.World]) -> tuple[str, dict[str, Any]]:
    """Make one dataset, predict every held-out place and compare each model with (b)."""
    name, i, q, settings = job
    c, signal, o = world(settings, q["gain"], q["options"])
    d = pw.make(np.random.default_rng([pw.SEED, q["stream"], i]), c, signal, departments=int(name.split("|")[2]), **o)
    g = np.random.default_rng([pw.SEED, 77, i])
    folds = d["dep"]
    if q["folds"] == "random":
        folds = g.permutation(np.arange(len(d["y"])) % 18)
    elif d["D"] > MAX_SINGLE:
        folds = g.permutation(np.arange(d["D"]) % 40)[d["dep"]]
    p = pm.predict(d, folds, q["models"], g)
    known = {"known_z": d["known_z"], "known_all": d["known_all"]}
    r = pm.compare(d, p | known, g, by_place=q["folds"] == "random")
    if "a" in q["models"]:
        r["planted"] = pm.compare(d, {"b": d["known_z"], "known_all": d["known_all"]}, g)["known_all"]
    if name.startswith(("closer", "spread")):
        r["sd"] = {m: between(d, p, m) for m in p if m != "b"}
    return name, r | {"i": i}


def between(d: pm.Data, p: dict[str, np.ndarray], model: str) -> float:
    """Return the SD of a model's average gain between departments, weighted by their municipalities."""
    n = np.bincount(d["dep"]).astype(float)
    gain = np.bincount(d["dep"], pm.errors(d, p["b"]) - pm.errors(d, p[model])) / n
    return float(np.sqrt(np.average((gain - np.average(gain, weights=n)) ** 2, weights=n)))


def read(work: Path, name: str) -> list[dict[str, Any]]:
    """Return a cell's finished datasets in order."""
    path = work / (name.replace("|", "__").replace(" ", "_") + ".jsonl")
    if not path.exists():
        return []
    rows = {r["i"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}
    return [rows[i] for i in sorted(rows)]


def everything(work: Path, processes: int) -> None:
    """Run what is missing of every cell, in blocks of 50 datasets."""
    c = pw.settings()
    work.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name, q in cells(c).items():
        done = {r["i"] for r in read(work, name)}
        jobs += [(name, i, q, c) for i in range(q["datasets"]) if i not in done]
    jobs.sort(key=lambda j: (j[1] // 50, j[0]))
    sys.stdout.write(f"{len(jobs)} datasets to make\n")
    with ProcessPoolExecutor(processes) as pool:
        for name, r in pool.map(one, jobs, chunksize=2):
            with (work / (name.replace("|", "__").replace(" ", "_") + ".jsonl")).open("a", encoding="utf-8") as f:
                f.write(json.dumps(r) + "\n")


def largest_gap(a: object, b: object) -> float:
    """Return the largest difference between two records of a dataset; records that hold other models are refused."""
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            raise ValueError("the two records do not hold the same models")
        return max(largest_gap(a[k], b[k]) for k in a)
    return float(np.max(np.abs(np.asarray(a) - np.asarray(b))))


def again(work: Path, each: int = 2) -> None:
    """Make some datasets of every cell again, drawn at random, and write how far they are from the saved ones."""
    c, rng, jobs = pw.settings(), np.random.default_rng(6), []
    for name, q in cells(c).items():
        jobs += [(name, int(i), q, c) for i in rng.choice(q["datasets"], each, replace=False)]
    gaps: dict[str, list[float]] = {"first worlds": [], "amendment 4": []}
    with ProcessPoolExecutor(PROCESSES) as pool:
        for (name, i, _, _), (_, r) in zip(jobs, pool.map(one, jobs), strict=True):
            saved = {x["i"]: x for x in read(work, name)}[i]
            gaps["amendment 4" if name.startswith(("closer", "spread")) else "first worlds"].append(
                largest_gap(r, saved)
            )
    lines = [f"{k},{len(v) // each},{len(v)},{max(v):.1e}" for k, v in gaps.items()]
    text = "\n".join(["part,cells,datasets,largest_difference", *lines]) + "\n"
    (pw.HERE / "again.csv").write_text(text, encoding="utf-8")
    sys.stdout.write(text)


def quick(datasets: int = 60) -> list[tuple[float, float, float]]:
    """Show the planted checks and (c) alone, on the first datasets of question 1."""
    c, out = pw.settings(), []
    sys.stdout.write("true gain | known coefficients show | (c) passes | (c) shows\n")
    for gain in (0, 0.5, 1, 2):
        rows = [
            one(("power|today|18|", i, cell(datasets, 1, gain, {}, ["a", "b", "c"]), c))[1] for i in range(datasets)
        ]
        planted = float(np.mean([r["planted"][0] for r in rows]))
        share = float(np.mean([pm.passes(r["c"]) for r in rows]))
        out.append((gain, planted, share))
        sys.stdout.write(f"{gain} | {planted:.2f} | {share:.0%} | {np.mean([r['c'][0] for r in rows]):.2f}\n")
    return out


def main(argv: list[str]) -> None:
    """Run the quick look or everything."""
    step = argv[0]
    if step == "quick":
        quick()
    elif step == "all":
        everything(Path(argv[1]), int(argv[2]) if argv[2:] else PROCESSES)
    elif step == "again":
        again(Path(argv[1]))
    else:
        raise ValueError(step, argv)


if __name__ == "__main__":
    main(sys.argv[1:])
