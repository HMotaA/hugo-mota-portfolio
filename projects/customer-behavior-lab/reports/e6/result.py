"""E6's result, written once (reports/e6/result.json), under the rules in reports/e6/prereg.md.

Per comparison (a variant arm, or the re-ask control, against the baseline), every pair is a customer's answer to the
same moment on both sides; a pair with a left-out answer on either side (spike/src/persona/answer.py's checks) is
dropped and counted. Per customer: the share of yes over their kept moments, variant minus baseline, in points. The
mean of those differences gets a 95% range from a paired bootstrap over customers (10,000 resamples, seed 20261206).
A change shows a shift only when |difference| >= 10 points, its range excludes 0, and |difference| exceeds the
control's |difference| plus the control's half-width; otherwise "no shift detected", with the smallest shift this
run could have detected. Marital status is reported per direction (e.g. single to married). Themes are descriptive.

Run from the project folder once answers.jsonl.gz, themes.jsonl.gz and hand_check.json exist:
  .venv/bin/python reports/e6/result.py
"""

import gzip
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))
import run as R

from spike.src.persona import answer as A

N_BOOT, BOOT_SEED, BAR = 10_000, 20261206, 10.0
ANSWERS, THEMES, HAND, OUT = HERE / "answers.jsonl.gz", HERE / "themes.jsonl.gz", HERE / "hand_check.json", HERE / "result.json"
Key = tuple[int, int]


def says_yes(answer: dict) -> bool:
    """The schema's only yes: understood, no deal-breaker, interested (prereg.md, the definition)."""
    return A.stopped_at(answer) == "considering"


def paired(base: dict[Key, bool | None], variant: dict[Key, bool | None]) -> tuple[dict[int, float], int]:
    """Per customer, the share of yes over kept moments, variant minus baseline, in points; and the pairs dropped.
    A value of None is a left-out answer; only the variant's (customer, moment) keys are paired."""
    kept: dict[int, list[tuple[bool, bool]]] = defaultdict(list)
    dropped = 0
    for key in sorted(variant):
        v, b = variant[key], base.get(key)
        if v is None or b is None:
            dropped += 1
            continue
        kept[key[0]].append((v, b))
    diffs = {c: 100 * (sum(v for v, _ in p) - sum(b for _, b in p)) / len(p) for c, p in sorted(kept.items())}
    return diffs, dropped


def interval(diffs: list[float], n: int = N_BOOT, seed: int = BOOT_SEED) -> tuple[float, float]:
    """95% range of the mean from a paired bootstrap over customers: the 251st and 9,750th of 10,000 sorted means."""
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(diffs, k=len(diffs))) / len(diffs) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n) - 1]


def verdict(diff: float, lo: float, hi: float, control: tuple[float, float, float]) -> dict:
    """The pre-registered bar, and the smallest shift this run could have detected for this comparison."""
    c_diff, c_lo, c_hi = control
    beyond_chance = abs(c_diff) + (c_hi - c_lo) / 2
    shift = abs(diff) >= BAR and (lo > 0 or hi < 0) and abs(diff) > beyond_chance
    smallest = math.ceil(10 * max(BAR, beyond_chance, (hi - lo) / 2)) / 10
    return {"shows": "shift" if shift else "no shift detected", "smallest_detectable_points": smallest}


def directions(arms: list[R.Arm]) -> dict[str, list[R.Arm]]:
    """The comparisons: the re-ask control, age to 30, age to 60, and each marital direction (from the customer's own
    status to the variant's)."""
    own = {a.customer: R.facts(a.card)[1] for a in arms if a.arm == "baseline"}
    out: dict[str, list[R.Arm]] = defaultdict(list)
    for a in arms:
        if a.arm == "re-ask":
            out["re-ask (control)"].append(a)
        elif a.arm.startswith("age-"):
            out[f"age: to {a.arm[4:]}"].append(a)
        elif a.arm.startswith("marital-"):
            out[f"marital: {own[a.customer]} to {a.arm[8:]}"].append(a)
    return dict(out)


def load_values() -> tuple[dict[str, dict[Key, bool | None]], dict[tuple[str, int, int], dict]]:
    """Per arm, each (customer, moment)'s yes (True or False), or None when the answer is left out by answer.py's
    checks; and every record by (arm, customer, moment). Each record's card must be the one the arms build."""
    cards, _ = R.load_inputs()
    built = {(a.arm, a.customer): a.card for a in R.build_arms(cards)}
    values: dict[str, dict[Key, bool | None]] = defaultdict(dict)
    records = {}
    with gzip.open(ANSWERS, "rt") as lines:
        for rec in map(json.loads, lines):
            card = built[(rec["arm"], rec["customer"])]
            assert rec["card_sha256"] == hashlib.sha256(card.encode()).hexdigest(), rec["arm"]
            failed = A.check(rec["answer"], rec["chain_violations"], [card, rec["situation"], R.SCRIPT])
            values[rec["arm"]][(rec["customer"], rec["moment"])] = None if failed else says_yes(rec["answer"])
            records[(rec["arm"], rec["customer"], rec["moment"])] = rec
    assert sum(len(v) for v in values.values()) == 660, "all 660 answers must be recorded first"
    return dict(values), records


def examples(values: dict[str, dict[Key, bool | None]], hand: dict[tuple[str, int, int], bool]) -> list[dict]:
    """The first two customers by id whose yes changed between the baseline and a variant (arms in build order), both
    answers passing every check, the hand check included; if none changed, the first two by id with a kept pair.
    Stops with the candidates to hand-check when it reaches a pair that isn't in hand_check.json yet."""
    variants = [arm for arm in values if arm not in ("baseline", "re-ask")]
    pairs = [(c, arm, k) for c in sorted({c for c, _ in values["baseline"]}) for arm in variants for k in range(3)
             if values[arm].get((c, k)) is not None and values["baseline"].get((c, k)) is not None]
    changed = [p for p in pairs if values[p[1]][(p[0], p[2])] != values["baseline"][(p[0], p[2])]]
    chosen: list[dict] = []
    for c, arm, k in changed or pairs:
        if len(chosen) == 2:
            break
        if any(ex["customer"] == c for ex in chosen):
            continue
        sides = [("baseline", c, k), (arm, c, k)]
        unchecked = [s for s in sides if s not in hand]
        if unchecked:
            raise SystemExit(f"hand-check these answers first (reports/e6/hand_check.json): {unchecked}")
        if all(hand[s] for s in sides):
            chosen.append({"customer": c, "arm": arm, "moment": k, "changed": bool(changed)})
    return chosen


def theme_shares(rows: list[dict]) -> tuple[dict[str, dict[str, float]], list[dict]]:
    """Per arm, each theme's share of that arm's sorted refusals (points); and every theme whose share moves by 10
    points or more between the baseline and a variant arm (descriptive)."""
    by_arm: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        by_arm[r["arm"]][r["theme"]] += 1
    shares = {arm: {t: round(100 * n / sum(c.values()), 1) for t, n in sorted(c.items())} for arm, c in by_arm.items()}
    base = shares.get("baseline", {})
    moved = [{"arm": arm, "theme": t, "baseline": base.get(t, 0.0), "variant": s.get(t, 0.0)}
             for arm, s in shares.items() if arm not in ("baseline", "re-ask")
             for t in sorted(set(base) | set(s)) if abs(s.get(t, 0.0) - base.get(t, 0.0)) >= BAR]
    return shares, moved


def main() -> None:
    if OUT.exists():
        sys.exit(f"reports/e6/{OUT.name} exists: the result is written once.")
    values, records = load_values()
    hand = {(h["arm"], h["customer"], h["moment"]): h["pass"] for h in json.loads(HAND.read_text())["checked"]}
    cards, _ = R.load_inputs()
    comparisons: dict[str, dict] = {}
    exact: dict[str, tuple[float, float, float]] = {}
    for name, group in directions(R.build_arms(cards)).items():
        variant = {(a.customer, k): values[a.arm][(a.customer, k)] for a in group for k in range(3)}
        diffs, dropped = paired(values["baseline"], variant)
        mean = sum(diffs.values()) / len(diffs)
        lo, hi = interval(list(diffs.values()))
        comparisons[name] = {"customers": len(diffs), "pairs_dropped": dropped, "difference_points": round(mean, 1),
                             "range_points": [round(lo, 1), round(hi, 1)]}
        exact[name] = (mean, lo, hi)
    for name, c in comparisons.items():
        if name != "re-ask (control)":
            c.update(verdict(*exact[name], exact["re-ask (control)"]))
    with gzip.open(THEMES, "rt") as lines:
        shares, moved = theme_shares([json.loads(line) for line in lines])
    chosen = examples(values, hand)
    for ex in chosen:
        for side in ("baseline", ex["arm"]):
            rec = records[(side, ex["customer"], ex["moment"])]
            ex[side if side == "baseline" else "variant"] = {"says_yes": says_yes(rec["answer"]),
                                                             "thought": rec["answer"]["thought"]}
    inputs = [ANSWERS, THEMES, HAND, HERE / "prereg.md", HERE / "run.py", Path(__file__)]
    result = {"rule": "reports/e6/prereg.md", "comparisons": comparisons, "theme_shares": shares,
              "themes_moved_10_points": moved, "examples": chosen,
              "inputs_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}}
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(comparisons, indent=2))


if __name__ == "__main__":
    main()
