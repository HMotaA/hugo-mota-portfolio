"""M4 T-403 (judge): score the error budget's claims over the 200 draws (docs/prereg-error-budget.md).

Reads the draw files written by src/budget_draws.py (data/budget/draws/draw_<d>.json, ignored), the published Part 2
and Part 1 results, and the refits of the draws whose model inputs differ from the published ones
(reports/budget/refits/<d>/). Writes reports/budget/claims.csv and results/budget/run_result.json, each citing the
rule commit. No census microdata is read; the draws hold 2002 report values only.
Usage: python scripts/m4_score.py <rule_commit>
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.eval_sets import printed_checks

ROOT = Path(__file__).resolve().parents[1]
N_DRAWS = 200
DOWNGRADE_BELOW = 180  # a claim failing in more than 10% of 200 draws is downgraded
P2_CLAIMS = {  # claim id -> the (modelo, termino) rows of reports/part2_models.csv graded "stable"
    "border": [("Geography", "dist_frontera_mx_km"), ("Geography_directo", "dist_frontera_mx_km")],
    "urban": [("Urban", "Urban__urbana")],
    "earlier": [("Earlier", "emig_previa_1992_2002_pct")],
    "education": [("Education", "Education")],
}
P1_CLAIM = "part1_no_model_beats_b"
P1_MODELS = {"a", "c", "d", "e", "e_lineal"}  # the models compared with (b) in reports/prediccion/comparacion.csv
EMPTY = 10**12  # stands for an empty cell left empty in the B1 sums
MOVING_BAND = (22, 58)  # 99.9% binomial range of moving draws: 200 draws, p = 0.195446 (scripts/m4_inventory.py)
THRESHOLD = 0.5  # Part 1: a model beats (b) with a gain of at least 0.5 points and a 95% interval above zero


def input_columns(themes: dict[str, Any]) -> set[str]:
    """Return every dataset column ('<cuadro>__<variable>') that a theme in config/themes.json reads."""
    return set(re.findall(r'"([a-d]\d+__[a-z0-9_]+)"', json.dumps(themes)))


def touches_inputs(changed: dict[str, int], columns: set[str], test_departments: set[str]) -> bool:
    """Return True when a draw changes a cell of a model input column in a development department."""
    for cell_id in changed:
        cuadro, dept, _fila, variable = cell_id.split("|")
        if f"{cuadro.lower()}__{variable}" in columns and dept not in test_departments:
            return True
    return False


def _draw_values(draw: dict[str, Any], d: int, value: dict[str, int | None], allowed: dict[str, set[int]]) -> bool:
    """Refuse an entry that is not another candidate of its cell; return True if a filled cell moved."""
    for cid, v in draw["changed"].items():
        if cid not in value:
            raise ValueError(f"draw {d} changes a cell not in the index: {cid}")
        if value[cid] is None:
            if not isinstance(v, int) or v < 0:
                raise ValueError(f"draw {d} gives empty cell {cid} a value that is not a non-negative integer")
        elif v == value[cid] or v not in allowed.get(cid, set()):
            raise ValueError(f"draw {d} gives {cid} the value {v}, not another of its candidates")
    return any(value[cid] is not None for cid in draw["changed"])


def draw_manifest(root: Path) -> list[dict[str, Any]]:
    """Return the manifest's entries; raise unless it lists every draw once, in order."""
    manifest = json.loads((root / "data/budget/draws/manifest.json").read_text(encoding="utf-8"))
    if [m["draw"] for m in manifest["draws"]] != list(range(1, N_DRAWS + 1)):
        raise ValueError(f"the manifest does not list draws 1 to {N_DRAWS}")
    return list(manifest["draws"])


def load_draw(root: Path, entry: dict[str, Any]) -> dict[str, Any]:
    """Return one draw; raise when its file does not match the manifest's hash or holds another draw."""
    raw = (root / f"data/budget/draws/draw_{entry['draw']}.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError(f"draw {entry['draw']} does not match its manifest hash")
    draw: dict[str, Any] = json.loads(raw)
    if draw["draw"] != entry["draw"]:
        raise ValueError(f"draw file {entry['draw']} holds draw {draw['draw']}")
    return draw


def candidates(root: Path) -> dict[str, set[int]]:
    """Return cell -> the other values a draw may give it."""
    lines = (root / "data/budget/candidates.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["cell_id"]: {int(v) for _, v in r["others"]} for r in map(json.loads, lines)}


def columns_off(
    base: Counter[tuple[str, str, str]],
    checks: dict[tuple[str, str, str], int],
    moves: dict[str, int],
    key: dict[str, tuple[str, str, str]],
) -> int:
    """Return how many columns miss their printed total once the moves are added to the published sums."""
    sums = dict(base)
    for cid, change in moves.items():
        sums[key[cid]] += change
    return sum(total != checks[k] for k, total in sums.items())


def check_draws(root: Path) -> dict[str, int]:
    """Check every draw (B1 and the sampler checks); return columns off their total, moving draws and kept columns."""
    index = [json.loads(x) for x in (root / "data/cells/index.jsonl").read_text(encoding="utf-8").splitlines() if x]
    checks = printed_checks(root / "data/ine2002")
    entries, allowed = draw_manifest(root), candidates(root)
    key = {r["cell_id"]: (r["cuadro"], r["departamento"], r["variable"]) for r in index}
    value = {r["cell_id"]: r["value"] for r in index}
    filled = {cid: EMPTY if v is None else v for cid, v in value.items()}
    base: Counter[tuple[str, str, str]] = Counter()
    for cid, k in key.items():  # an empty cell left empty counts as EMPTY, which breaks its column's total
        base[k] += filled[cid]
    stats = {"columns_off": 0, "moving_draws": 0, "columns_kept_total": 0, "columns_kept_max": 0}
    for m in entries:
        draw = load_draw(root, m)
        stats["moving_draws"] += _draw_values(draw, m["draw"], value, allowed)
        kept = int(draw["columns_kept_published"])
        stats["columns_kept_total"] += kept
        stats["columns_kept_max"] = max(stats["columns_kept_max"], kept)
        stats["columns_off"] += columns_off(base, checks, {c: v - filled[c] for c, v in draw["changed"].items()}, key)
    return stats


def check_refit0(root: Path) -> None:
    """Refuse to score unless the draw-0 refit reproduces the published Part 2 and Part 1 results to 6 decimals."""
    pairs = (
        (
            "reports/part2_models.csv",
            "reports/budget/refits/0/part2_models.csv",
            ["modelo", "termino"],
            ["estimado", "ic_inf", "ic_sup", "signo_estable"],
        ),
        (
            "reports/prediccion/comparacion.csv",
            "reports/budget/refits/0/comparacion.csv",
            ["modelo"],
            ["mejora_vs_b", "ic_inf", "ic_sup"],
        ),
    )
    for pub_rel, refit_rel, keys, nums in pairs:
        pub = pd.read_csv(root / pub_rel).set_index(keys).sort_index()
        new = pd.read_csv(root / refit_rel).set_index(keys).sort_index()
        if list(pub.index) != list(new.index):
            raise ValueError(f"{refit_rel} does not hold the published rows")
        if not np.allclose(pub[nums].to_numpy(float), new[nums].to_numpy(float), rtol=0, atol=5e-7):
            raise ValueError(f"{refit_rel} does not reproduce {pub_rel} to 6 decimals")


def _holds(part2: pd.DataFrame, modelo: str, termino: str, sign: int) -> tuple[bool, float]:
    """Return whether one Part 2 row holds with the published sign, and its estimate."""
    r = part2[(part2["modelo"] == modelo) & (part2["termino"] == termino)]
    if len(r) != 1:
        raise ValueError(f"part2 row {modelo}/{termino} found {len(r)} times")
    e, lo, hi, agree = (float(r[c].iloc[0]) for c in ("estimado", "ic_inf", "ic_sup", "signo_estable"))
    ok = not np.isnan([e, lo, hi, agree]).any() and (lo > 0 or hi < 0) and agree >= 0.8  # noqa: PLR2004
    return bool(ok and np.sign(e) == sign), e


def grade(part2: pd.DataFrame, comp: pd.DataFrame) -> dict[str, tuple[bool, float]]:
    """Return {claim: (holds, estimate)} for one draw's Part 2 rows and Part 1 comparison.

    Grades are recomputed from the numbers, never read from the stored flags. A Part 2 claim holds when each of its
    rows has a 95% interval that excludes 0, sign agreement of at least 0.8 and the published sign (negative for
    border and urban, positive for earlier and education); its estimate is the first row's. The Part 1 claim holds
    when no model has a gain of at least 0.5 with its interval above 0; its estimate is the best gain over (b). Any
    missing number grades the claim as not holding.
    """
    sign = {"border": -1, "urban": -1, "earlier": 1, "education": 1}
    out: dict[str, tuple[bool, float]] = {}
    for claim, rows in P2_CLAIMS.items():
        got = [_holds(part2, modelo, termino, sign[claim]) for modelo, termino in rows]
        out[claim] = (all(held for held, _ in got), got[0][1])
    if len(comp) != len(P1_MODELS) or set(comp["modelo"]) != P1_MODELS:
        raise ValueError(f"comparison rows {sorted(comp['modelo'])} are not the published models")
    nums = comp[["mejora_vs_b", "ic_inf", "ic_sup"]].astype(float)
    beats = bool(((nums["mejora_vs_b"] >= THRESHOLD) & (nums["ic_inf"] > 0)).any())
    out[P1_CLAIM] = (not bool(nums.isna().any().any()) and not beats, float(nums["mejora_vs_b"].max()))
    return out


def grade_draws(published: dict[str, tuple[bool, float]]) -> tuple[dict[str, list[tuple[bool, float]]], list[int]]:
    """Return every claim's grade in each draw, and the draws that were refitted because a model input moved."""
    columns = input_columns(json.loads((ROOT / "config/themes.json").read_text(encoding="utf-8")))
    test = set(json.loads((ROOT / "config/test_departments.json").read_text(encoding="utf-8"))["test_departments"])
    per_claim: dict[str, list[tuple[bool, float]]] = {c: [] for c in published}
    refit = []
    for d in range(1, N_DRAWS + 1):
        draw = json.loads((ROOT / f"data/budget/draws/draw_{d}.json").read_text(encoding="utf-8"))
        res = published  # identical model inputs and fixed seeds: the published results (checked on draw 0)
        if touches_inputs(draw["changed"], columns, test):
            refit.append(d)
            folder = ROOT / f"reports/budget/refits/{d}"
            res = grade(pd.read_csv(folder / "part2_models.csv"), pd.read_csv(folder / "comparacion.csv"))
        for c, v in res.items():
            per_claim[c].append(v)
    return per_claim, refit


def claim_row(rule: str, claim: str, published: float, grades: list[tuple[bool, float]]) -> dict[str, Any]:
    """Return one claim's row: in how many draws it holds, its estimate's spread and whether it is downgraded."""
    holds = int(sum(bool(h) for h, _ in grades))
    lo, hi = np.quantile(np.array([e for _, e in grades]), [0.025, 0.975])
    return {
        "rule_commit": rule,
        "claim": claim,
        "holds": holds,
        "of": N_DRAWS,
        "estimate_published": round(published, 6),
        "estimate_p2_5": round(float(lo), 6),
        "estimate_p97_5": round(float(hi), 6),
        "downgraded": claim != P1_CLAIM and holds < DOWNGRADE_BELOW,
        "verdict_changes_stated": claim == P1_CLAIM and holds < DOWNGRADE_BELOW,
    }


def write_claims(rows: list[dict[str, Any]]) -> None:
    """Write reports/budget/claims.csv."""
    out = ROOT / "reports/budget/claims.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main(argv: list[str]) -> int:
    """Grade every draw, write the claims table and the run result, and print a one-line summary."""
    if len(argv) != 1 or not re.fullmatch(r"[0-9a-f]{7,40}", argv[0]):
        raise SystemExit("usage: m4_score.py <rule_commit>")
    rule = argv[0]
    published = grade(
        pd.read_csv(ROOT / "reports/part2_models.csv"), pd.read_csv(ROOT / "reports/prediccion/comparacion.csv")
    )
    stats = check_draws(ROOT)
    sampler_ok = stats["columns_off"] == 0 and MOVING_BAND[0] <= stats["moving_draws"] <= MOVING_BAND[1]
    result: dict[str, Any] = {
        "rule_commit": rule,
        "draws": N_DRAWS,
        **stats,
        "moving_band": list(MOVING_BAND),
        "sampler_pass": sampler_ok,
    }
    res_path = ROOT / "results/budget/run_result.json"
    res_path.parent.mkdir(parents=True, exist_ok=True)
    if not sampler_ok:  # a B1 miss or a moving count outside the band stops M4 before any claim is scored
        res_path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({"sampler_pass": False, **stats}))
        return 1
    check_refit0(ROOT)
    per_claim, refit = grade_draws(published)
    rows = [claim_row(rule, c, published[c][1], grades) for c, grades in per_claim.items()]
    write_claims(rows)
    result |= {"refit_draws": refit, "claims": rows}
    res_path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "moving_draws": stats["moving_draws"],
                "refit_draws": len(refit),
                "downgraded": [r["claim"] for r in rows if r["downgraded"]],
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
