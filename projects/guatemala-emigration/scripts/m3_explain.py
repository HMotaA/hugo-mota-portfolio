"""M3 T-303 (judge-written runner): one Qwen vision call per desk disagreement, under docs/prereg-desk.md.

Reads `data/eval/desk/disagreements.jsonl` (phase 1, committed and pushed), sends each crop and its readers' answers
through `src/desk_explain.py` to the local LM Studio server, and writes `data/eval/desk/explanations.jsonl` and the
run record `runs/desk-explain/run.json` (recorded-ai-run: model, settings, prompt hash, attempts, timings, hashes).
It never loads or unloads a model, and it refuses to overwrite an existing explanations file (the rule runs it once).
Usage: python scripts/m3_explain.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import desk_explain as de  # noqa: E402 - after the path insert

MODEL = "qwen/qwen4-35b-a3b"
URL = "http://127.0.0.1:1234/v1/chat/completions"
LMS = Path.home() / ".lmstudio/bin/lms"
PROMPT = ROOT / "config/desk_explain_prompt.txt"
DISAGREE = ROOT / "data/eval/desk/disagreements.jsonl"
OUT = ROOT / "data/eval/desk/explanations.jsonl"
RUN = ROOT / "runs/desk-explain/run.json"
ATTEMPT = 2  # Amendment 1 of docs/prereg-desk.md: attempt 1 is kept in runs/desk-explain/attempt1/


def sha(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def loaded_model() -> dict[str, Any]:
    """Return the loaded Qwen's LM Studio record; exit 3 if it is not loaded, 4 if a ReelSaver model is loaded."""
    out = subprocess.run([str(LMS), "ps", "--json"], check=True, capture_output=True, text=True).stdout  # noqa: S603
    models = list(json.loads(out))
    if any(str(m.get("identifier", "")).startswith("reelsaver-") for m in models):
        print("ReelSaver is working (a reelsaver- model is loaded); nothing started.", file=sys.stderr)
        sys.exit(4)
    for m in models:
        if m.get("identifier") == MODEL or m.get("modelKey") == MODEL:
            return dict(m)
    print(f"{MODEL} is not loaded; the runner never loads models. Nothing started.", file=sys.stderr)
    sys.exit(3)


def ask(prompt: str, png: bytes) -> tuple[str, dict[str, Any], float]:
    """Return the model's reply text, its usage and the seconds it took."""
    data = json.dumps(de.request_body(prompt, png, MODEL)).encode()
    req = urllib.request.Request(URL, data=data, headers={"Content-Type": "application/json"})  # noqa: S310 - local
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=600) as resp:  # noqa: S310 - the local LM Studio endpoint only
        reply = json.load(resp)
    return str(reply["choices"][0]["message"]["content"]), dict(reply.get("usage", {})), time.perf_counter() - t0


def explain(row: dict[str, Any], crop: dict[str, Any], template: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Ask about one disagreement; return its record and its call log, after checking the crop's hash."""
    c = row["cell_id"]
    png = (ROOT / "data/cells/crops" / crop["crop"]).read_bytes()
    if sha(png) != crop["crop_sha256"]:
        raise ValueError(f"{c}: crop differs from the read list")
    prompt = de.fill_prompt(template, row["readings"])
    text, usage, seconds = ask(prompt, png)
    record = {"rule_commit": row["rule_commit"], "cell_id": c, "answer": de.parse_answer(text)}
    call = {
        "cell_id": c,
        "attempts": 1,
        "run_attempt": ATTEMPT,
        "retries": 0,
        "prompt_sha256": sha(prompt.encode("utf-8")),
        "png_sha256": sha(png),
        "reply_sha256": sha(text.encode("utf-8")),
        "seconds": round(seconds, 3),
        "tokens_in": usage.get("prompt_tokens"),
        "tokens_out": usage.get("completion_tokens"),
    }
    return record, call


def main() -> int:
    """Explain every disagreement once and write the records and the run record."""
    if OUT.exists():
        raise SystemExit(f"{OUT.relative_to(ROOT)} exists: the rule runs the explainer once")
    model = loaded_model()
    template = PROMPT.read_text(encoding="utf-8")
    rows = [json.loads(x) for x in DISAGREE.read_text(encoding="utf-8").splitlines() if x]
    crops = {
        r["cell_id"]: r
        for r in map(json.loads, (ROOT / "data/eval/read_list.jsonl").read_text(encoding="utf-8").splitlines())
    }
    started = datetime.now(UTC).isoformat(timespec="seconds")
    records, calls = [], []
    for row in rows:
        record, call = explain(row, crops[row["cell_id"]], template)
        records.append(record)
        calls.append(call)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    RUN.parent.mkdir(parents=True, exist_ok=True)
    run = {
        "rule_commit": rows[0]["rule_commit"] if rows else None,
        "attempt": ATTEMPT,
        "model": MODEL,
        "lms_record": {k: model.get(k) for k in ("identifier", "modelKey", "path", "contextLength", "quantization")},
        "settings": {"temperature": de.TEMPERATURE, "seed": de.SEED, "max_tokens": de.MAX_TOKENS},
        "prompt_template_sha256": sha(PROMPT.read_bytes()),
        "input_sha256": sha(DISAGREE.read_bytes()),
        "output_sha256": sha(OUT.read_bytes()),
        "started_utc": started,
        "ended_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "calls": calls,
    }
    RUN.write_text(json.dumps(run, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"explained": len(records), "seconds": round(sum(x["seconds"] for x in calls), 1)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
