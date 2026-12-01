"""E8 amendment 1: run the AI persona layer for the 2010 challenge (decisions only; no scoring, no 2010 outcome).

Protocol (docs/spike/e8-amendment-1.md, approved; locked rules in docs/spike/e8-pass-rules.md):
- every one of the 2,058 customers of 2010, plus 2,058 random 2008-09 development customers for g-bar
  (seed 20251207), three moments each: 12,348 AI decisions;
- persona = card v6 (pilot v7a) + R1's line on the customer's real history with earlier campaigns; no memory
  (the three moments are independent);
- the offer they really received: a term deposit by phone, plain script (R1's call text), each moment dated in
  the customer's real call month and year, at a random payday timing;
- a moment passes the gate when the persona understood it and had no deal-breaker.

The 2010 guard: the runner refuses to start unless the locked E8 rule files are committed and unchanged, and it
reads 2010 rows with the outcome column excluded at parse time (asserted). Nothing here scores anything: opening
2010 outcomes happens once, after the run, with the user.

Parallel: --workers requests (default 4, LM Studio's parallel slots) are in flight at once. Prompts, seeds and the
rng stream are built in the same order as the one-at-a-time run; only the order lines land in the file changes.

Resumable: decisions are appended to run/decisions.jsonl and done (group, customer, moment) keys are skipped.
Waits while ReelSaver is busy or the persona model isn't loaded (ai_gates_pilot.ask). The persona modules in
persona/ are unchanged copies of the pilot code (v2, v5, v7a), so the card text is the one R1 used.

Run from the repo root:
  .venv/bin/python reports/e8/ai_layer_run.py --dry-run 2   # build cards, print them, call no model
  .venv/bin/python reports/e8/ai_layer_run.py               # the run (about 24 hours)
"""

import argparse
import hashlib
import json
import random
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE / "persona"))
import ai_gates_pilot as P  # noqa: E402
import part_a as A  # noqa: E402
import pilot_v5 as V5  # noqa: E402
from spike.src.generator.cli import development_block  # noqa: E402
from spike.src.generator.inputs import SEALED_PARAMS, params_sha256, select_inputs  # noqa: E402
from spike.src.generator.notes import generate_notes  # noqa: E402
from spike.src.generator.sampling import generate_history  # noqa: E402
from spike.src.generator.traits import generate_traits  # noqa: E402
from spike.src.profile import add_period  # noqa: E402

CSV = REPO / "data/raw/bank-additional-full.csv"
WORLD = REPO / "generated/spike-v0.9"
WORLD_PARAMS_SHA = "103e1de8c9ba5f3b1547ae3c681c34c7ed3c6a6c26549a0572c6a2db259e505a"   # world v0.9 (card v6, R1)
LOCKED = ["docs/spike/e8-pass-rules.md", "docs/spike/e8-amendment-1.md"]
OUT_DIR = HERE / "run"
N_MOMENTS, SEED, N_2010 = 3, 20251207, 2058
OFFER_TEXT = ("Phone call from your bank, the agent says: 'Hello, I'm calling about a simple savings option: you put "
              "aside from 100 euros for 3 months, it earns 2% a year, no fees, and you get it all back at the end. "
              "Would that interest you?'")                                        # R1's plain call script, unchanged
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def guard() -> None:
    """Refuse to run unless the locked E8 rules are committed and unchanged, and the world is v0.9."""
    for f in LOCKED:
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", f], cwd=REPO, capture_output=True)
        clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", f], cwd=REPO)
        if tracked.returncode or clean.returncode:
            sys.exit(f"2010 guard: {f} must be committed and unchanged before any 2010 persona is built.")
    if params_sha256(SEALED_PARAMS) != WORLD_PARAMS_SHA:
        sys.exit("2010 guard: sealed/params.json is not world v0.9's; personas would not match card v6.")


def rows_2010() -> pd.DataFrame:
    """The 2,058 customers of 2010, read WITHOUT the outcome column (excluded at parse time)."""
    raw = pd.read_csv(CSV, sep=";", usecols=lambda c: c != "y")
    assert "y" not in raw.columns
    period = add_period(raw)
    clean = period[~period.duplicated(keep="first")]            # the same exact-duplicate rule, outcome unseen
    rows = clean[clean.year == 2010].copy()
    assert len(rows) == N_2010 and "y" not in rows.columns, len(rows)
    return rows


def world_2010(rows: pd.DataFrame, params: dict, catalogue: dict) -> tuple[pd.DataFrame, ...]:
    """Synthetic background for 2010 customers from the same generator (seeded per customer), cached to run/."""
    paths = [OUT_DIR / f"world2010_{n}.csv.gz" for n in ("traits", "history", "notes")]
    if all(p.exists() for p in paths):
        return tuple(pd.read_csv(p) for p in paths)
    inputs = select_inputs(rows)
    traits = generate_traits(inputs, params)
    history = generate_history(inputs, traits, catalogue, params)
    notes, _ = generate_notes(traits, params)
    for p, f in zip(paths, (traits, history, notes), strict=True):
        f.to_csv(p, index=False)
    return traits, history, notes


def relationship(row: pd.Series) -> str:
    """R1's line: the customer's real history with earlier campaigns (previous, poutcome)."""
    if int(row.previous) == 0:
        return "In earlier campaigns the bank had never contacted you."
    ending = {"success": "you said yes", "failure": "you said no", "nonexistent": "it didn't reach a decision"}
    return (f"In earlier campaigns the bank contacted you {int(row.previous)} time(s); the last one ended with "
            f"{ending.get(row.poutcome, row.poutcome)}.")


def card(row: pd.Series, hist: pd.DataFrame, notes: list[str]) -> str:
    """Card v6 + R1's relationship line, built exactly as R1 built it."""
    lines = P.card(row, hist).replace("last 16 messages", f"last {len(hist)} messages").split("\n")
    assert lines[1].startswith("Money:")
    lines[1] = (A.money_section(row) + " " + A.inferred_literacy(row, hist) + " "
                + A.TIER_TEXT[row.caution_tier_visible] + " " + relationship(row))
    if notes:
        lines.insert(3, "Recent contacts with the bank, as its staff noted them: " + "; ".join(notes) + ".")
    return "\n".join(lines).replace(V5.PRIMING, V5.V4_GUIDE)


def moment(state: dict, row: pd.Series, timing: str, catalogue: dict, rng: random.Random) -> str:
    """A phone moment in the customer's real call month and year, at the given payday timing."""
    offer = {"rate_pct": 2.0, "clarity": "plain", "lock_in_months": 3, "channel": "call", "timing": timing,
             "fees_eur": 0, "min_amount_eur": 100}
    ref = f"{int(row.year)}-{MONTHS.index(row.month) + 1:02d}"
    ctx = P.send_context(state, offer, {**catalogue, "reference_month": ref})
    table = P.NOT_WORKING if row.job in ("retired", "unemployed", "student") else P.WORKING
    doing = rng.choice(table["morning"] if ctx["hour"] < 12 else table["evening"])
    since = "" if ctx["days_since_payday"] is None else f" It is {ctx['days_since_payday']} days since your last pay arrived."
    return (f"It is {ctx['send_date'].strftime('%A %d %B %Y')}, {ctx['hour']}:00. You are {doing}.{since} Your "
            f"current account balance is about EUR {round(ctx['balance_eur'], -1):.0f}.")


def people() -> list[tuple[str, int, pd.Series, pd.DataFrame, list[str]]]:
    """(group, customer, row, history, notes) for both groups, interleaved so a partial run stays balanced."""
    params, catalogue = P.load_params(), P.load_offers()
    r10 = rows_2010()
    t10, h10, n10 = world_2010(r10, params, catalogue)
    dev = development_block(CSV)
    sample = sorted(random.Random(SEED).sample(sorted(dev.index), N_2010))
    dev = dev.loc[sample].drop(columns=["y"])                    # g-bar needs no outcome either
    tdv = pd.read_csv(WORLD / "traits.csv.gz")
    hdv = pd.read_csv(WORLD / "history.csv.gz")
    ndv = pd.read_csv(WORLD / "notes.csv.gz")
    groups = []
    for name, rows, traits, hist, notes in [("2010", r10, t10, h10, n10), ("2008-09", dev, tdv, hdv, ndv)]:
        traits = traits.set_index("customer_id")
        hist_by, notes_by = dict(tuple(hist.groupby("customer_id"))), dict(tuple(notes.groupby("customer_id")))
        out = []
        for cid in rows.index:
            row = rows.loc[cid].copy()
            for k, v in traits.loc[cid].items():
                row[k] = v
            n = notes_by.get(cid)
            out.append((name, int(cid), row, hist_by.get(cid, hist.iloc[:0]),
                        [] if n is None else n.sort_values("note_id").text.tolist()))
        groups.append(out)
    return [p for pair in zip(*groups, strict=True) for p in pair]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", type=int, default=0, help="build and print this many cards, call no model")
    ap.add_argument("--workers", type=int, default=4, help="model requests in flight at once")
    args = ap.parse_args()
    guard()
    OUT_DIR.mkdir(exist_ok=True)
    P.SCHEMA = V5.SCHEMA
    catalogue = P.load_offers()
    todo = people()
    out, cards = OUT_DIR / "decisions.jsonl", OUT_DIR / "cards.jsonl"
    done = set()
    if out.exists():
        done = {(r["group"], r["customer"], r["moment"]) for r in map(json.loads, out.read_text().splitlines())}
    carded = {json.loads(line)["customer"] for line in cards.read_text().splitlines()} if cards.exists() else set()
    print(f"{len(todo)} customers, {len(done)} of {len(todo) * N_MOMENTS} decisions already done, "
          f"{args.workers} at once", flush=True)
    lock = threading.Lock()
    slots = threading.BoundedSemaphore(args.workers * 2)        # keep the queue short so a stop loses little

    def decide(group: str, cid: int, k: int, contact: str, timing: str, situation: str, system: str) -> None:
        try:
            user = f"{situation}\n\nThis arrives:\n{OFFER_TEXT}\n\n{V5.INSTRUCTIONS}"
            raw, secs = P.ask(system, user, SEED + cid + k)
            answer, issues = V5.chain(raw)
            passed = answer["understood"] is True and answer["deal_breaker"] in (None, "none")
            rec = {"group": group, "customer": cid, "moment": k, "contact": contact, "timing": timing,
                   "situation": situation, "raw": raw, "answer": answer, "gate_pass": passed,
                   "chain_violations": issues, "seconds": round(secs, 1)}
            with lock:
                with out.open("a") as f:
                    f.write(json.dumps(rec, default=str) + "\n")
                print(group, cid, k, passed, answer["deal_breaker"], f"{secs:.1f}s", flush=True)
        except Exception as err:                                  # log and keep going; a rerun retries it
            with lock:
                print(f"FAILED {group} {cid} {k}: {err!r}", flush=True)
        finally:
            slots.release()

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, (group, cid, row, hist, notes) in enumerate(todo):
            system = card(row, hist, notes)
            if args.dry_run:
                print(f"--- {group} customer {cid} ---\n{system}\n")
                if i + 1 >= args.dry_run:
                    return
                continue
            if cid not in carded:
                with cards.open("a") as f:
                    f.write(json.dumps({"group": group, "customer": cid, "card": system,
                                        "card_sha256": hashlib.sha256(system.encode()).hexdigest()}) + "\n")
            state = P.make_state(pd.Series({"customer_id": cid, "loan": row.loan}), row)
            rng = random.Random(SEED + cid)
            timings = [rng.choice(["before_payday", "after_payday"]) for _ in range(N_MOMENTS)]
            for k, timing in enumerate(timings):
                situation = moment(state, row, timing, catalogue, rng)  # drawn even when done: same rng stream
                if (group, cid, k) in done:
                    continue
                slots.acquire()
                pool.submit(decide, group, cid, k, row.contact, timing, situation, system)

if __name__ == "__main__":
    main()
