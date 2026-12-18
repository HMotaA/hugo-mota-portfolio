"""Read one table cell of the scanned INE Censo 2002 report with a local vision model, strictly and resumably."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import urllib.request
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

INK_THRESHOLD = 140
BAND_MARGIN = 3
SCALE = 3
PAD = 20
PROMPT = ("This image shows one number from a printed statistics table. "
          "Reply with the number only (digits and commas), nothing else.")
NUMBER = re.compile(r"^(\d{1,3}(,\d{3})+|\d+)$")


def cell_png(gray: np.ndarray) -> bytes:
    """PNG of the ink band nearest the vertical centre (+-3 px), scaled x3 on a 20 px white border."""
    g = np.asarray(gray, dtype=np.uint8)
    idx = np.flatnonzero((g < INK_THRESHOLD).any(axis=1))
    if idx.size:
        b = np.flatnonzero(np.r_[True, idx[1:] != idx[:-1] + 1])
        starts = idx[b]
        ends = np.append(idx[b[1:] - 1], idx[-1]) + 1
        centres = (starts + ends) / 2
        j = int(np.argmin(np.abs(centres - g.shape[0] / 2)))
        g = g[max(0, int(starts[j]) - BAND_MARGIN):min(g.shape[0], int(ends[j]) + BAND_MARGIN)]
    img = Image.fromarray(g).resize((g.shape[1] * SCALE, g.shape[0] * SCALE), Image.BICUBIC)
    canvas = Image.new("L", (img.width + 2 * PAD, img.height + 2 * PAD), 255)
    canvas.paste(img, (PAD, PAD))
    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    return buf.getvalue()


def parse_number(text: str) -> int | None:
    """Integer from the model's reply, or None unless the reply is exactly a number like 12,345 or 7."""
    t = text.strip()
    if NUMBER.match(t):
        return int(t.replace(",", ""))
    return None


def ask(png: bytes, url: str = "http://localhost:1234/v1/chat/completions",
        model: str = "qwen/qwen4-35b-a3b", timeout: int = 600) -> str:
    """One chat completion with the image; temperature 0, seed 1, max_tokens 400; returns the reply text."""
    body = {"model": model, "temperature": 0, "seed": 1, "max_tokens": 400,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": PROMPT},
                {"type": "image_url",
                 "image_url": {"url": "data:image/png;base64," + base64.b64encode(png).decode()}}]}]}
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)["choices"][0]["message"]["content"].strip()


def read_cells(items: dict[str, np.ndarray], log_path: str | Path,
               asker: Callable[[bytes], str] = ask, model: str = "qwen/qwen4-35b-a3b") -> dict[str, int | None]:
    """Read every cell once; append one JSON line per new read; keys already in the log are not asked again."""
    done: dict[str, int | None] = {}
    path = Path(log_path)
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                done[rec["key"]] = rec["value"]
    prompt_sha256 = hashlib.sha256(PROMPT.encode()).hexdigest()
    with open(path, "a", encoding="utf-8") as fh:
        for key, gray in items.items():
            if key in done:
                continue
            png = cell_png(gray)
            raw = asker(png)
            value = parse_number(raw)
            rec = {"key": key,
                   "png_sha256": hashlib.sha256(png).hexdigest(),
                   "model": model,
                   "prompt_sha256": prompt_sha256,
                   "raw": raw,
                   "value": value}
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            done[key] = value
    return {k: done[k] for k in items}