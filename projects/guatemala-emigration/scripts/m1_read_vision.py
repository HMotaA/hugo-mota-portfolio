"""M1 T-108: Vision OCR reads of every cell in data/eval/read_list.jsonl (judge-written runner, night window).

Reader as pinned in docs/prereg-extraction.md: Apple Vision through `extraction/method/cellocr2.swift` (compiled to
data/work/cellocr2), which crops each box from the page image, upscales it x3 on white padding and returns its ink
count and text. As the method used it (read_lost_rows.py, repair.py): boxed cells on the 2.2-scale page render with the
box widened by 0.004 page widths (src.crops.crop_box, the T-104 crop rule); page-89 cells on the page-89 screenshot
with the recorded box. Text -> value by the method's `repair.to_num` (spaces dropped, trailing '|' or bullet dropped,
',' or '.' as thousands separators); no text and ink under 40 -> 0 ("printed blank"); anything else -> null.
One process per page, pages in parallel; resumable (cells already in the output are skipped).
`seconds` per cell = the page's wall time / its cell count. raw = the text (64 characters at most); the ink count,
which cell_read has no field for, goes to <out>_ink.jsonl beside it.
"""

import hashlib
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.m1_read_list import p89_row  # noqa: E402
from src.crops import crop_box  # noqa: E402

BIN = ROOT / "data/work/cellocr2"
PAGES = ROOT / "data/work/mh/png"
SHOT = ROOT / "extraction/records/page89/p89_screenshot.webp"
P89_BOXES = ROOT / "extraction/records/page89/boxes.json"
OUT = ROOT / "data/eval/reads/vision/reads.jsonl"
INK_BLANK = 40
WORKERS = 12
RAW_MAX = 64


def to_value(text: str, ink: int) -> int | None:
    """Return the method's reading of cellocr2 output: an integer count, 0 for a blank cell, else None."""
    t = text.strip().replace(" ", "").rstrip("|•")
    if re.fullmatch(r"\d{1,3}([,.]\d{3})+|\d+", t):
        return int(re.sub(r"[,.]", "", t))
    if not t and ink < INK_BLANK:
        return 0
    return None


def reader_version() -> str:
    """Return the reader id: cellocr2 source and binary SHA-256 prefixes and the macOS version."""
    src = hashlib.sha256((ROOT / "extraction/method/cellocr2.swift").read_bytes()).hexdigest()[:12]
    binary = hashlib.sha256(BIN.read_bytes()).hexdigest()[:12]
    mac = subprocess.run(["sw_vers", "-productVersion"], check=True, capture_output=True, text=True).stdout.strip()  # noqa: S607
    return f"cellocr2 src {src} bin {binary} macOS {mac}"


def jobs(
    rows: list[dict[str, Any]], index: dict[str, dict[str, Any]], a3_vars: list[str]
) -> dict[str, list[tuple[str, tuple[float, ...]]]]:
    """Return image path -> [(cell_id, box)] for every cell in the read list."""
    p89 = json.loads(P89_BOXES.read_text(encoding="utf-8"))["boxes"]
    out: dict[str, list[tuple[str, tuple[float, ...]]]] = {}
    for r in rows:
        cell = index[r["cell_id"]]
        if r["crop"].startswith("p89/"):
            key = f"{p89_row(cell['departamento'], int(cell['fila']))}|{a3_vars.index(cell['variable'])}"
            out.setdefault(str(SHOT), []).append((r["cell_id"], tuple(p89[key])))
        else:
            out.setdefault(str(PAGES / f"p{cell['page']:03d}.png"), []).append((r["cell_id"], crop_box(cell["box"])))
    return out


def read_image(image: str, items: list[tuple[str, tuple[float, ...]]]) -> list[tuple[str, int, str, float]]:
    """Run cellocr2 on one image; return (cell_id, ink, text, seconds per cell) in input order."""
    lines = "\n".join(f"c{i} " + " ".join(f"{v:.6f}" for v in box) for i, (_, box) in enumerate(items))
    t0 = time.perf_counter()
    out = subprocess.run([str(BIN), image], input=lines, check=True, capture_output=True, text=True).stdout  # noqa: S603
    per = (time.perf_counter() - t0) / len(items)
    got = {}
    for ln in out.splitlines():
        k, ink, text = ([*ln.split("\t", 2), "", ""])[:3]
        if not ink.isdigit():  # never read as 0 ink: with no text that would become the value 0
            raise RuntimeError(f"{image}: {k} came back without an ink count: {ln[:80]!r}")
        got[k] = (int(ink), text)
    if len(got) != len(items):
        raise RuntimeError(f"{image}: {len(got)} answers for {len(items)} boxes")
    return [(cid, *got[f"c{i}"], per) for i, (cid, _) in enumerate(items)]


def pending_jobs(rows: list[dict[str, Any]], done: set[str]) -> dict[str, list[tuple[str, tuple[float, ...]]]]:
    """Return image -> its cells and boxes that are not read yet, images without any left out."""
    index = {r["cell_id"]: r for r in read_jsonl(ROOT / "data/cells/index.jsonl")}
    header = (ROOT / "data/ine2002/cuadro_A3_departamentos.csv").read_text(encoding="utf-8").splitlines()[0]
    left = {
        img: [it for it in its if it[0] not in done] for img, its in jobs(rows, index, header.split(",")[1:]).items()
    }
    return {img: its for img, its in left.items() if its}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Return the rows of a JSON-lines file."""
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def main(argv: list[str]) -> int:
    """CLI: [run_id [out_jsonl [limit]]]; reads cells not yet in the output (cell_read row + ink row each)."""
    out = Path(argv[1]) if len(argv) > 1 else OUT
    ink_out = out.with_name(out.stem + "_ink.jsonl")
    rows = read_jsonl(ROOT / "data/eval/read_list.jsonl")
    rows = rows[: int(argv[2])] if len(argv) > 2 else rows  # noqa: PLR2004 - optional limit for a dry run
    version = reader_version()
    run_id = argv[0] if argv else "r-" + hashlib.sha256(f"vision_ocr|{version}".encode()).hexdigest()[:12]
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["cell_id"] for r in read_jsonl(out)} if out.exists() else set()
    todo = pending_jobs(rows, done)
    t0 = time.perf_counter()
    n = 0
    with (
        out.open("a", encoding="utf-8") as fh,
        ink_out.open("a", encoding="utf-8") as fi,
        ThreadPoolExecutor(WORKERS) as pool,
    ):
        for result in pool.map(lambda kv: read_image(*kv), sorted(todo.items())):
            for cid, ink, text, per in result:
                rec = {
                    "schema_version": "1.0",
                    "cell_id": cid,
                    "reader": "vision_ocr",
                    "reader_version": version,
                    "value": to_value(text, ink),
                    "raw": text[:RAW_MAX],
                    "confidence": None,
                    "seconds": round(per, 4),
                    "run_id": run_id,
                }
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fi.write(json.dumps({"cell_id": cid, "ink": ink, "text_chars": len(text)}) + "\n")
            fh.flush()
            fi.flush()
            n += len(result)
            print(f"{n} / {sum(map(len, todo.values()))} cells, {time.perf_counter() - t0:.0f} s", file=sys.stderr)
    print(
        json.dumps({"run_id": run_id, "read": n, "already": len(done), "seconds": round(time.perf_counter() - t0, 1)})
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
