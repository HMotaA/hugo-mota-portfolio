"""M5b section 4: the same call, one change at a time (approved M5b-2; calls fixed in the plan's appendix A).

For chapter 3's 40 customers (spike.src.persona.select), each customer's card and three moments are reused word for
word from the 2010 run's committed 2008-09 records; only the call's words change. Four calls, each recorded once:
  same       the example call again, new seeds (20261204 + customer + moment): how much answers change by chance
  jargon     clarity only
  12-months  lock-in only
  3-percent  rate only
The three one-change calls use the 2010 run's seeds (20251207 + customer + moment), so they differ from the recorded
example answers in the words alone. Same model (Qwen3.6-27B), answer format, retries and gate-order code as the 2010
run (reports/e8/persona). Resumable; nothing is re-run for nicer answers. Writes reports/m5b/calls.jsonl (committed
gzipped as calls.jsonl.gz once all 480 were recorded, 2026-12-03, no failures).

Run from the repo root (persona model loaded, ReelSaver idle):  .venv/bin/python reports/m5b/calls.py
"""

import gzip
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "reports" / "e8" / "persona"))
import ai_gates_pilot as P  # noqa: E402
import pilot_v5 as V5  # noqa: E402

from spike.src.persona import select as S  # noqa: E402

E8 = REPO / "reports" / "e8"
OUT = HERE / "calls.jsonl"
EXAMPLE = ("Phone call from your bank, the agent says: 'Hello, I'm calling about a simple savings option: you put "
           "aside from 100 euros for 3 months, it earns 2% a year, no fees, and you get it all back at the end. "
           "Would that interest you?'")
CALLS = {
    "same": (EXAMPLE, 20261204),
    "jargon": ("Phone call from your bank, the agent says: 'Hello, I'm calling about a term deposit: minimum "
               "subscription 100 euros, 3-month maturity, TANB 2% gross, no commissions, capital reimbursed at "
               "maturity. Would that interest you?'", 20251207),
    "12-months": (EXAMPLE.replace("for 3 months", "for 12 months"), 20251207),
    "3-percent": (EXAMPLE.replace("it earns 2% a year", "it earns 3% a year"), 20251207),
}
assert CALLS["12-months"][0] != EXAMPLE and CALLS["3-percent"][0] != EXAMPLE


def main() -> None:
    selection = S.load_selection()
    customers = {c for four in selection.values() for c in four}
    with gzip.open(E8 / "cards_2010_run.jsonl.gz", "rt") as lines:
        cards = {c["customer"]: c["card"] for c in map(json.loads, lines) if c["group"] == "2008-09" and c["customer"] in customers}
    with gzip.open(E8 / "decisions_2010_run.jsonl.gz", "rt") as lines:
        moments = {(d["customer"], d["moment"]): d["situation"] for d in map(json.loads, lines)
                   if d["group"] == "2008-09" and d["customer"] in customers}
    assert len(cards) == 40 and len(moments) == 120
    done = set()
    if OUT.exists():
        done = {(r["call"], r["customer"], r["moment"]) for r in map(json.loads, OUT.read_text().splitlines())}
    P.SCHEMA = V5.SCHEMA
    todo = [(call, cid, k) for call in CALLS for cid in sorted(customers) for k in range(3) if (call, cid, k) not in done]
    print(f"{len(todo)} of {4 * 120} answers to record", flush=True)
    lock = threading.Lock()

    def record(call: str, cid: int, k: int) -> None:
        text, seed = CALLS[call]
        user = f"{moments[(cid, k)]}\n\nThis arrives:\n{text}\n\n{V5.INSTRUCTIONS}"
        try:
            raw, secs = P.ask(cards[cid], user, seed + cid + k)
            answer, issues = V5.chain(raw)
            rec = {"call": call, "customer": cid, "moment": k, "situation": moments[(cid, k)], "text": text,
                   "raw": raw, "answer": answer, "chain_violations": issues, "model": P.MODEL, "seconds": round(secs, 1)}
            with lock, OUT.open("a") as f:
                f.write(json.dumps(rec, default=str) + "\n")
            print(call, cid, k, answer.get("deal_breaker"), f"{secs:.1f}s", flush=True)
        except Exception as err:                        # logged; a rerun records it
            print(f"FAILED {call} {cid} {k}: {err!r}", flush=True)

    with ThreadPoolExecutor(4) as pool:
        for item in todo:
            pool.submit(record, *item)


if __name__ == "__main__":
    main()
