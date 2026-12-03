"""Judge-written parity fixtures for the browser engine (M4 plan, section 5). Not production code: a gate.

engine-parity.json (part a, exact): N = 20 futures with the raw Beta draws p and standard normals z of every cell, the
noised cells, acceptance A for every offer, the fan summaries for every type x offer (channels compared), M1's four
decision summaries, and hand-built near-tie cases that exercise all three labels.

engine-reference.json (part b, statistical): K = 50 seeds x N = 200 futures on the real cells with sigma_model; per
type x offer x channel the mean of A, its 10th and 90th percentiles, p_within, and how often each channel led.

Run from the repo root:  .venv/bin/python site/fixtures/make_engine_fixtures.py [--check]
"""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from spike.src.simulator import engine as E

ENGINE = REPO / "site" / "public" / "data" / "v1" / "engine.json"
PARITY = REPO / "site" / "fixtures" / "engine-parity.json"
REFERENCE = REPO / "site" / "fixtures" / "engine-reference.json"
N_EXACT, K_SEEDS, EXACT_SEED, REF_SEED0 = 20, 50, 7, 1000
DECISIONS = ["channel", "timing", "clarity", "lock_in_months"]


def posteriors(doc: dict[str, Any]) -> dict[str, dict[str, np.ndarray]]:
    """The cell tables back as shaped arrays, exactly as engine.posterior_arrays gives them."""
    return {name: {f: np.array(t[f]).reshape(t["shape"]) for f in ("alpha", "beta", "n_w")}
            for name, t in doc["cells"].items()}


def noise(p: np.ndarray, z: np.ndarray, n_w: np.ndarray, c: dict[str, Any]) -> np.ndarray:
    """engine.draw_cells after its two random draws: clip, logit, + sd * z, inverse logit."""
    sd = np.where(n_w < c["thin_n"], max(c["sigma_model"], c["thin_floor_sd"]), c["sigma_model"])
    p = np.clip(p, c["clip"], 1 - c["clip"])
    return 1 / (1 + np.exp(-(np.log(p / (1 - p)) + sd * z)))


def offers(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """The 16 offers in engine order: timing, clarity, lock-in, rate (row-major)."""
    lv = doc["levels"]
    return [{"timing": a, "clarity": b, "lock_in_months": d, "rate_pct": e}
            for a in lv["timing"] for b in lv["clarity"] for d in lv["lock_in_months"] for e in lv["rate_pct"]]


def fan_slice(A: np.ndarray, t: int, o: int) -> np.ndarray:
    """futures x channels for type t and offer index o (A has shape n, T, C, Tau, K, L, Rt)."""
    tau, k, lk, r = np.unravel_index(o, A.shape[3:])
    return A[:, t, :, tau, k, lk, r]


def summary(v: np.ndarray, c: dict[str, Any]) -> dict[str, Any]:
    """engine.regret_summary for one futures x options matrix, with every option's p_within."""
    s = E.regret_summary(v[:, None, :], c["delta"])[0]
    top = v.max(axis=1)
    p_all = [float(((top - v[:, j]) <= c["delta"] + c["tie_eps"]).mean()) for j in range(v.shape[1])]
    return {"mean": s["mean"], "best": s["best"], "p_within": s["p_within"], "label": s["label"],
            "equivalent": s["equivalent"], "p_within_all": p_all}


def draws(post: dict[str, Any], rng: np.random.Generator, n: int) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """The two draws of engine.draw_cells per table, in the engine's order: R, then B, then S; Beta then normal."""
    out = {}
    for name in ("R", "B", "S"):
        cell = post[name]
        p = rng.beta(cell["alpha"], cell["beta"], size=(n, *cell["alpha"].shape))
        z = rng.standard_normal(size=p.shape)
        out[name] = (p, z)
    return out


def near_ties(c: dict[str, Any]) -> list[dict[str, Any]]:
    """Hand-built futures x options matrices with gaps placed 1e-6 either side of delta, so p_within lands near the
    0.8 and 0.5 thresholds and all three labels come up. Option X is the base; option Y is just over delta above X,
    just under delta above X, or far below X; option Z is far below."""
    d, gap = c["delta"], 1e-6
    rng = np.random.default_rng(11)
    cases = []
    for target in (0.85, 0.79, 0.65, 0.51, 0.49, 0.3):
        n = 100
        within = round(target * n)
        x = rng.uniform(0.05, 0.3, n)
        y = x + d + gap                              # X out by just over delta
        y[: within // 3] = x[: within // 3] + d - gap  # X in by just under delta
        y[within // 3: within] = x[within // 3: within] - 0.05  # X clearly on top
        v = np.stack([x, y, x - 0.05], axis=1)
        cases.append({"values": v.tolist(), "summary": summary(v, c)})
    return cases


def exact_fixture(doc: dict[str, Any]) -> dict[str, Any]:
    c, post = doc["constants"], posteriors(doc)
    rng = np.random.default_rng(EXACT_SEED)
    raw = draws(post, rng, N_EXACT)
    cells = {name: noise(p, z, post[name]["n_w"], c) for name, (p, z) in raw.items()}
    A = E.acceptance(cells["R"], cells["S"], cells["B"])
    fan = [[summary(fan_slice(A, t, o), c) for o in range(16)] for t in range(doc["n_types"])]
    m1 = {d: E.regret_summary(E.decision_values(A, d), c["delta"]) for d in DECISIONS}
    return {
        "n": N_EXACT, "seed": EXACT_SEED, "numpy": np.__version__, "offers": offers(doc),
        "raw": {name: {"p": p.ravel().tolist(), "z": z.ravel().tolist()} for name, (p, z) in raw.items()},
        "cells": {name: v.ravel().tolist() for name, v in cells.items()},
        "A": A.ravel().tolist(), "A_shape": list(A.shape),
        "fan": fan, "m1": m1, "near_ties": near_ties(c),
    }


def reference(doc: dict[str, Any]) -> dict[str, Any]:
    c, post = doc["constants"], posteriors(doc)
    T, C = doc["n_types"], 4
    mean = np.zeros((K_SEEDS, T, 16, C))
    q10 = np.zeros((K_SEEDS, T, 16, C))
    q90 = np.zeros((K_SEEDS, T, 16, C))
    pw = np.zeros((K_SEEDS, T, 16, C))
    lead = np.zeros((K_SEEDS, T, 16), dtype=int)
    for k in range(K_SEEDS):
        rng = np.random.default_rng(REF_SEED0 + k)
        raw = draws(post, rng, c["n_scenarios"])
        cells = {name: noise(p, z, post[name]["n_w"], c) for name, (p, z) in raw.items()}
        A = E.acceptance(cells["R"], cells["S"], cells["B"])
        for t in range(T):
            for o in range(16):
                v = fan_slice(A, t, o)
                s = summary(v, c)
                mean[k, t, o] = v.mean(axis=0)
                q10[k, t, o], q90[k, t, o] = np.percentile(v, 10, axis=0), np.percentile(v, 90, axis=0)
                pw[k, t, o] = s["p_within_all"]
                lead[k, t, o] = s["best"]
    stat = lambda x: {"mean": x.mean(axis=0).ravel().tolist(), "sd": x.std(axis=0, ddof=1).ravel().tolist()}
    leaders = [[sorted({int(lead[k, t, o]) for k in range(K_SEEDS)}) for o in range(16)] for t in range(T)]
    labels = []
    for t in range(T):
        row = []
        for o in range(16):
            p = pw[:, t, o, :][np.arange(K_SEEDS), lead[:, t, o]]
            lab = np.where(p >= c["robust"], "Robust", np.where(p >= c["leaning"], "Leaning", "Depends on assumptions"))
            vals, counts = np.unique(lab, return_counts=True)
            top = vals[counts.argmax()]
            row.append({"label": str(top), "share": float(counts.max() / K_SEEDS)})
        labels.append(row)
    return {"k": K_SEEDS, "n": c["n_scenarios"], "seed0": REF_SEED0, "numpy": np.__version__,
            "shape": [T, 16, C], "mean": stat(mean), "q10": stat(q10), "q90": stat(q90), "p_within": stat(pw),
            "leaders": leaders, "labels": labels}


def render(doc: dict[str, Any]) -> tuple[str, str]:
    return (json.dumps(exact_fixture(doc), separators=(",", ":")) + "\n",
            json.dumps(reference(doc), separators=(",", ":")) + "\n")


def same(a: Any, b: Any, rel: float = 1e-9, abs_: float = 1e-12) -> bool:
    """Equal up to floating-point noise: numbers within rel / abs tolerance, everything else (labels, leaders,
    shapes, keys, the numpy version) exactly. Byte equality fails across platforms (CI on Linux vs macOS)."""
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= max(abs_, rel * max(abs(a), abs(b)))
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y, rel, abs_) for x, y in zip(a, b, strict=True))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k], rel, abs_) for k in a)
    return bool(a == b)


def main(argv: list[str]) -> int:
    parity, ref = render(json.loads(ENGINE.read_text()))
    if "--check" in argv:
        stale = [p.name for p, text in ((PARITY, parity), (REFERENCE, ref))
                 if not p.exists() or not same(json.loads(p.read_text()), json.loads(text))]
        if stale:
            print(f"stale fixtures: {stale}; run site/fixtures/make_engine_fixtures.py", file=sys.stderr)
        return 1 if stale else 0
    PARITY.write_text(parity)
    REFERENCE.write_text(ref)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
