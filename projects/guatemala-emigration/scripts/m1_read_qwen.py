"""M1 T-109: Qwen reads of every cell in data/eval/read_list.jsonl (judge-written runner, night window).

Reader as pinned in docs/prereg-extraction.md: `extraction/vision_reader.py`'s image rule (`cell_png`: the ink band
nearest the centre, x3 on a 20 px white border), its PROMPT and its strict `parse_number`, and the same request body
as its `ask` (model qwen/qwen4-35b-a3b, temperature 0, seed 1, max_tokens 400). The request is sent here rather than
through `ask` only to keep the token counts and latency that `ask` drops. Input crops: the 4.4-scale T-104 crop
(`s44/...`) or the page-89 screenshot crop (`p89/...`), each checked against its SHA-256 in the read list.

The runner never loads or unloads a model: it stops with exit 3 unless the model is loaded, and with exit 4 while
ReelSaver works. Resumable: cells already in the output are skipped. `--stop-at HH:MM` (Guatemala time) pauses it at
the end of the night window. Workers take every N-th pending cell (offset, stride); the output is one file.
"""

import argparse
import base64
import hashlib
import json
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extraction"))

import vision_reader as vr  # noqa: E402 - after the path insert

MODEL = "qwen/qwen4-35b-a3b"
URL = "http://127.0.0.1:1234/v1/chat/completions"
CROPS = ROOT / "data/cells/crops"
OUT = ROOT / "data/eval/reads/qwen/reads.jsonl"
LMS = Path.home() / ".lmstudio/bin/lms"
TZ = ZoneInfo("America/Guatemala")
RAW_MAX = 64
REPEAT_SEED = 20261217


def body(png: bytes) -> dict[str, Any]:
    """Return the chat request vision_reader.ask sends for one image."""
    b64 = base64.b64encode(png).decode()
    return {
        "model": MODEL,
        "temperature": 0,
        "seed": 1,
        "max_tokens": 400,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": vr.PROMPT},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ],
            }
        ],
    }


def loaded_models() -> list[dict[str, Any]]:
    """Return LM Studio's loaded models (lms ps --json)."""
    out = subprocess.run([str(LMS), "ps", "--json"], check=True, capture_output=True, text=True).stdout  # noqa: S603
    return list(json.loads(out))


def check_server() -> dict[str, Any]:
    """Return the loaded Qwen's record; exit 3 if it is not loaded, 4 if a ReelSaver model is loaded."""
    models = loaded_models()
    if any(str(m.get("identifier", "")).startswith("reelsaver-") for m in models):
        print("ReelSaver is working (a reelsaver- model is loaded); nothing started.", file=sys.stderr)
        raise SystemExit(4)
    for m in models:
        if m.get("identifier") == MODEL or m.get("modelKey") == MODEL:
            return m
    print(f"{MODEL} is not loaded; the runner never loads models. Nothing started.", file=sys.stderr)
    raise SystemExit(3)


def gray(row: dict[str, Any]) -> np.ndarray:
    """Return the crop of a read-list row as a grey array, after checking its SHA-256."""
    data = (CROPS / row["crop"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != row["crop_sha256"]:
        raise ValueError(f"{row['crop']} differs from the read list")
    return np.asarray(Image.open(CROPS / row["crop"]).convert("L"))


def read_one(row: dict[str, Any], version: str, run_id: str) -> dict[str, Any]:
    """Ask Qwen for one cell; return its cell_read row plus a usage row (tokens, latency, retries)."""
    png = vr.cell_png(gray(row))
    req = urllib.request.Request(  # noqa: S310 - the local LM Studio endpoint only
        URL, data=json.dumps(body(png)).encode(), headers={"Content-Type": "application/json"}
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=600) as resp:  # noqa: S310
        reply = json.load(resp)
    seconds = time.perf_counter() - t0
    raw = reply["choices"][0]["message"]["content"].strip()
    usage = reply.get("usage", {})
    rec = {
        "schema_version": "1.0",
        "cell_id": row["cell_id"],
        "reader": "qwen",
        "reader_version": version,
        "value": vr.parse_number(raw),
        "raw": raw[:RAW_MAX],
        "confidence": None,
        "seconds": round(seconds, 3),
        "run_id": run_id,
    }
    use = {
        "cell_id": row["cell_id"],
        "png_sha256": hashlib.sha256(png).hexdigest(),
        "seed": 1,
        "retries": 0,
        "tokens_in": usage.get("prompt_tokens"),
        "tokens_out": usage.get("completion_tokens"),
        "latency_ms": round(seconds * 1000),
        "raw_chars": len(raw),
    }
    return {"read": rec, "usage": use}


def past(stop_at: str | None) -> bool:
    """Return True once Guatemala time is at or past HH:MM and before noon (the end of a night window)."""
    if not stop_at:
        return False
    now = datetime.now(TZ)
    h, m = (int(x) for x in stop_at.split(":"))
    return now.hour < 12 and (now.hour, now.minute) >= (h, m)  # noqa: PLR2004 - morning half of the day


def reader_version(m: dict[str, Any]) -> str:
    """Return the reader version string from the loaded model's record."""
    quant = m.get("quantization") or {}
    return f"{MODEL} path {m.get('path')} {quant.get('name') if isinstance(quant, dict) else quant} {m.get('format')}"


def read_again(rows: list[dict[str, Any]], count: int, rep: Path, version: str, run_id: str) -> None:
    """Read count cells once more into rep: drawn without replacement from the read list in crop order; not scored."""
    ordered = sorted(rows, key=lambda r: r["crop"])
    pick = np.random.default_rng(REPEAT_SEED).choice(len(ordered), count, replace=False)
    with rep.open("a", encoding="utf-8") as fr:
        for i in sorted(pick.tolist()):
            fr.write(json.dumps(read_one(ordered[i], version, run_id)["read"], ensure_ascii=False) + "\n")


def main(argv: list[str]) -> int:
    """CLI: run the Qwen reads; see --help."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--stop-at", default=None)
    ap.add_argument("--repeat", type=int, default=0, help="then read N cells again (run plan: 50)")
    args = ap.parse_args(argv)
    version = reader_version(check_server())
    run_id = "r-" + hashlib.sha256(f"qwen|{version}|{vr.PROMPT}".encode()).hexdigest()[:12]
    rows = [json.loads(x) for x in (ROOT / "data/eval/read_list.jsonl").read_text(encoding="utf-8").splitlines()]
    rows = rows[: args.limit] if args.limit else rows
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    use_out = out.with_name(out.stem + "_usage.jsonl")
    done = {json.loads(x)["cell_id"] for x in out.read_text(encoding="utf-8").splitlines()} if out.exists() else set()
    todo = [r for r in rows if r["cell_id"] not in done]
    lock, t0, n = threading.Lock(), time.perf_counter(), 0
    with out.open("a", encoding="utf-8") as fh, use_out.open("a", encoding="utf-8") as fu:

        def work(offset: int) -> None:
            nonlocal n
            for r in todo[offset :: args.workers]:
                if past(args.stop_at):
                    return
                got = read_one(r, version, run_id)
                with lock:
                    fh.write(json.dumps(got["read"], ensure_ascii=False) + "\n")
                    fu.write(json.dumps(got["usage"]) + "\n")
                    fh.flush()
                    fu.flush()
                    n += 1
                    if n % 50 == 0:
                        rate = n / (time.perf_counter() - t0)
                        left = (len(todo) - n) / rate / 60
                        print(f"{n} / {len(todo)}, {rate:.2f} cells/s, {left:.0f} min left", file=sys.stderr)

        with ThreadPoolExecutor(args.workers) as pool:
            list(pool.map(work, range(args.workers)))
    rep = out.with_name(out.stem + "_repeat.jsonl")
    if args.repeat and n == len(todo) and not rep.exists():
        read_again(rows, args.repeat, rep, version, run_id)
    summary = {
        "run_id": run_id,
        "version": version,
        "read": n,
        "already": len(done),
        "pending": len(todo) - n,
        "seconds": round(time.perf_counter() - t0, 1),
    }
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
