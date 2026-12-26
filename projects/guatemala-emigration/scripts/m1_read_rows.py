"""M1 T-111: row_qwen, the whole-row baseline (judge-written runner, night window).

For every printed row that holds a cell of `data/eval/read_list.jsonl`, the strip of the row (`src/row_reader.py`'s
`strip_box` over the row's cells, cut from the 4.4-scale page in `data/work/mh/png44/`, grey, on a 20 px white
border, not scaled) is sent to the same Qwen as T-109 with ROW_PROMPT. The reply is parsed by `parse_row` and mapped
to the row's cells left to right by `map_row`; only read-list cells are written. A read-list cell whose row has a
cell with no box (the page-89 screenshot cells) gets no strip: it is written with value null and raw "" and counts
as not valid.

The runner never loads or unloads a model (exit 3 unless Qwen is loaded, 4 while ReelSaver works, both from
`m1_read_qwen.check_server`). Resumable: a row whose read-list cells are all in the output is skipped. `--stop-at
HH:MM` (Guatemala time) pauses it at the end of the night window. `--repeat N` then reads N rows again, drawn with
`numpy.random.default_rng(20261218)` from the sorted row keys, into `reads_repeat.jsonl` (never scored).
"""

import argparse
import base64
import hashlib
import io
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import m1_read_qwen as mq  # noqa: E402 - after the path insert

from src import row_reader as rr  # noqa: E402

ROW_PROMPT = (
    "This image shows one row of numbers from a printed statistics table. "
    "Reply with every number in the row from left to right, exactly as printed (digits and commas), "
    "separated by single spaces, nothing else."
)
PAGES = ROOT / "data/work/mh/png44"
OUT = ROOT / "data/eval/reads/row_qwen/reads.jsonl"
BORDER = 20
REPEAT_SEED = 20261218


def strip_png(page: int, cells: list[dict[str, Any]]) -> bytes:
    """Return the row's strip from the 4.4-scale page as a grey PNG on a white border."""
    im = Image.open(PAGES / f"p{page:03d}.png").convert("L")
    x0, y0, x1, y1 = rr.strip_box(cells)
    w, h = im.size
    c = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    canvas = Image.new("L", (c.width + 2 * BORDER, c.height + 2 * BORDER), 255)
    canvas.paste(c, (BORDER, BORDER))
    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    return buf.getvalue()


def ask(png: bytes) -> tuple[str, dict[str, Any], float]:
    """Send one strip to Qwen with the T-109 settings; return the reply, its usage block and the seconds taken."""
    b = mq.body(png)
    b["messages"][0]["content"][0]["text"] = ROW_PROMPT
    b64 = base64.b64encode(png).decode()
    b["messages"][0]["content"][1]["image_url"]["url"] = f"data:image/png;base64,{b64}"
    req = urllib.request.Request(  # noqa: S310 - the local LM Studio endpoint only
        mq.URL, data=json.dumps(b).encode(), headers={"Content-Type": "application/json"}
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=600) as resp:  # noqa: S310
        reply = json.load(resp)
    return reply["choices"][0]["message"]["content"].strip(), reply.get("usage", {}), time.perf_counter() - t0


def records(key: str, cells: list[dict[str, Any]], want: set[str], version: str, run_id: str) -> tuple[list, dict]:
    """Read one row; return the cell_read rows of its read-list cells and one usage row."""
    png = strip_png(int(cells[0]["page"]), cells)
    raw, usage, seconds = ask(png)
    values = rr.parse_row(raw)
    mapped = rr.map_row(cells, values)
    reads = [
        {
            "schema_version": "1.0",
            "cell_id": c["cell_id"],
            "reader": "row_qwen",
            "reader_version": version,
            "value": mapped[c["cell_id"]],
            "raw": raw[: mq.RAW_MAX],
            "confidence": None,
            "seconds": round(seconds, 3),
            "run_id": run_id,
        }
        for c in cells
        if c["cell_id"] in want
    ]
    use = {
        "row": key,
        "png_sha256": hashlib.sha256(png).hexdigest(),
        "seed": 1,
        "retries": 0,
        "cells_in_row": len(cells),
        "numbers_in_reply": len(values),
        "tokens_in": usage.get("prompt_tokens"),
        "tokens_out": usage.get("completion_tokens"),
        "latency_ms": round(seconds * 1000),
        "raw_chars": len(raw),
    }
    return reads, use


def append(path: Path, rows: list[dict[str, Any]]) -> None:
    """Append JSON lines and flush."""
    with path.open("a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def done_cells(out: Path) -> set[str]:
    """Return the cells already in the output."""
    return {json.loads(x)["cell_id"] for x in out.read_text("utf-8").splitlines()} if out.exists() else set()


def reader_version(m: dict[str, Any]) -> str:
    """Return the reader version string from the loaded model's record."""
    quant = m.get("quantization") or {}
    qname = quant.get("name") if isinstance(quant, dict) else quant
    return f"{mq.MODEL} path {m.get('path')} {qname} {m.get('format')} | row strip"


def null_read(cid: str, version: str, run_id: str) -> dict[str, Any]:
    """Return the cell_read row of a cell whose row has no strip."""
    return {
        "schema_version": "1.0",
        "cell_id": cid,
        "reader": "row_qwen",
        "reader_version": version,
        "value": None,
        "raw": "",
        "confidence": None,
        "seconds": 0.0,
        "run_id": run_id,
    }


class Run(NamedTuple):
    """What every row of one run shares."""

    groups: dict[str, list[dict[str, Any]]]
    want: set[str]
    version: str
    run_id: str

    def read(self, key: str) -> tuple[list, dict]:
        """Read one row."""
        return records(key, self.groups[key], self.want, self.version, self.run_id)


def read_again(run: Run, count: int, rep: Path) -> None:
    """Read count rows once more into rep, drawn from the sorted row keys; not scored."""
    drawn = np.random.default_rng(REPEAT_SEED).choice(sorted(run.groups), count, replace=False)
    for key in sorted(drawn.tolist()):
        append(rep, run.read(key)[0])


def read_rows(run: Run, todo: list[str], out: Path, stop_at: str | None) -> int:
    """Read the rows in order until the window ends; append each one's reads and usage; return how many were read."""
    use_out = out.with_name(out.stem + "_usage.jsonl")
    t0, n = time.perf_counter(), 0
    for key in todo:
        if mq.past(stop_at):
            break
        reads, use = run.read(key)
        append(out, reads)
        append(use_out, [use])
        n += 1
        if n % 25 == 0:
            rate = n / (time.perf_counter() - t0)
            print(f"{n} / {len(todo)} rows, {rate * 60:.1f} rows/min", file=sys.stderr)
    return n


def load_groups() -> tuple[set[str], dict[str, list[dict[str, Any]]]]:
    """Return the read-list cells and the printed rows that hold them."""
    want = {json.loads(x)["cell_id"] for x in (ROOT / "data/eval/read_list.jsonl").read_text("utf-8").splitlines()}
    index = [json.loads(x) for x in (ROOT / "data/cells/index.jsonl").read_text("utf-8").splitlines()]
    return want, rr.row_groups(index, want)


def main(argv: list[str]) -> int:
    """CLI: run the row reads; see --help."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--limit", type=int, default=0, help="read at most this many rows")
    ap.add_argument("--stop-at", default=None)
    ap.add_argument("--repeat", type=int, default=0)
    args = ap.parse_args(argv)
    version = reader_version(mq.check_server())
    run_id = "r-" + hashlib.sha256(f"row_qwen|{version}|{ROW_PROMPT}".encode()).hexdigest()[:12]
    want, groups = load_groups()
    run = Run(groups, want, version, run_id)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = done_cells(out)
    in_group = {k: {c["cell_id"] for c in cells} for k, cells in groups.items()}
    no_strip = sorted(want.difference(done, *in_group.values()))
    append(out, [null_read(cid, version, run_id) for cid in no_strip])
    todo = [k for k in sorted(groups) if in_group[k] & (want - done)]
    todo = todo[: args.limit] if args.limit else todo
    t0 = time.perf_counter()
    n = read_rows(run, todo, out, args.stop_at)
    rep = out.with_name(out.stem + "_repeat.jsonl")
    if args.repeat and n == len(todo) and not rep.exists():
        read_again(run, args.repeat, rep)
    print(
        json.dumps(
            {
                "run_id": run_id,
                "version": version,
                "rows_read": n,
                "rows_pending": len(todo) - n,
                "no_strip_cells": len(no_strip),
                "seconds": round(time.perf_counter() - t0, 1),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
