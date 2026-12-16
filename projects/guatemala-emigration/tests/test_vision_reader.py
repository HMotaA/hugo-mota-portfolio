"""Tests for tools/ine2002/vision_reader.py: a local vision model reads one table cell of the scanned
INE Censo 2002 report. No network: the model call is replaced by a fake or a patched urlopen."""
import io
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools", "ine2002"))

import vision_reader as vr  # noqa: E402

FIX = os.path.join(os.path.dirname(__file__), "fixtures", "ine2002_cells_small.npz")


def _img(png):
    return Image.open(io.BytesIO(png))


# --- parse_number -------------------------------------------------------------------------------

def test_parse_number_accepts_plain_and_grouped_numbers():
    assert vr.parse_number("12,345") == 12345
    assert vr.parse_number("7") == 7
    assert vr.parse_number("0") == 0
    assert vr.parse_number("1,234,567") == 1234567
    assert vr.parse_number("  1,234 \n") == 1234


def test_parse_number_rejects_anything_else():
    for t in ["12.345", "1,23", "12,34,567", "abc", "", "12,345 people", "-5", "1 234", "12,345."]:
        assert vr.parse_number(t) is None, t


# --- cell_png -----------------------------------------------------------------------------------

def test_cell_png_keeps_only_the_band_nearest_the_centre():
    g = np.full((64, 150), 255, np.uint8)
    g[5:11, 20:60] = 0      # fragment of the row above
    g[28:36, 40:120] = 0    # the cell's own number (rows 28..35)
    img = _img(vr.cell_png(g))
    assert img.format == "PNG"
    # band rows 28..35 plus 3 px each side = 14 rows; x3 scale; 20 px white border on each side
    assert img.size == (150 * 3 + 40, 14 * 3 + 40)
    a = np.asarray(img.convert("L"))
    assert (a[:20] == 255).all() and (a[-20:] == 255).all()
    assert (a[:, :20] == 255).all() and (a[:, -20:] == 255).all()


def test_cell_png_blank_cell_keeps_full_height():
    g = np.full((64, 150), 255, np.uint8)
    assert _img(vr.cell_png(g)).size == (150 * 3 + 40, 64 * 3 + 40)


def test_cell_png_band_at_the_edge_is_clipped_not_padded():
    g = np.full((64, 150), 255, np.uint8)
    g[30:62, 10:20] = 0     # one band reaching row 61; +3 would pass the bottom edge
    assert _img(vr.cell_png(g)).size == (150 * 3 + 40, (64 - 27) * 3 + 40)


def test_cell_png_is_deterministic_on_real_crops():
    d = np.load(FIX)
    for g in d["x"]:
        a, b = vr.cell_png(g), vr.cell_png(g)
        assert a == b
        h = _img(a).size[1]
        assert 40 < h < 64 * 3 + 40   # real crops contain neighbour fragments, so the band is cut


# --- ask ----------------------------------------------------------------------------------------

def test_ask_sends_one_deterministic_request(monkeypatch):
    seen = {}

    class FakeResp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=None):
        seen["url"] = req.full_url
        seen["body"] = json.loads(req.data)
        seen["timeout"] = timeout
        return FakeResp(json.dumps({"choices": [{"message": {"content": " 4,267\n"}}]}).encode())

    monkeypatch.setattr(vr.urllib.request, "urlopen", fake_urlopen)
    out = vr.ask(b"\x89PNGfake")
    assert out == "4,267"
    b = seen["body"]
    assert seen["url"] == "http://localhost:1234/v1/chat/completions"
    assert b["model"] == "qwen/qwen4-35b-a3b"
    assert b["temperature"] == 0 and b["seed"] == 1 and b["max_tokens"] == 400
    content = b["messages"][0]["content"]
    assert content[0] == {"type": "text", "text": vr.PROMPT}
    assert content[1]["type"] == "image_url"
    assert content[1]["image_url"]["url"].startswith("data:image/png;base64,")
    assert seen["timeout"] == 600


def test_prompt_is_the_recorded_one():
    assert vr.PROMPT == ("This image shows one number from a printed statistics table. "
                         "Reply with the number only (digits and commas), nothing else.")


# --- read_cells ---------------------------------------------------------------------------------

def test_read_cells_logs_each_read_and_resumes(tmp_path):
    d = np.load(FIX)
    items = {f"c{i}": d["x"][i] for i in range(4)}
    calls = []

    def fake(png):
        calls.append(png)
        return "1,234" if len(calls) != 2 else "I think it is 5"

    log = tmp_path / "reads.jsonl"
    out = vr.read_cells(items, log, asker=fake)
    assert list(out) == ["c0", "c1", "c2", "c3"]
    assert out == {"c0": 1234, "c1": None, "c2": 1234, "c3": 1234}
    recs = [json.loads(x) for x in log.read_text().splitlines()]
    assert [r["key"] for r in recs] == ["c0", "c1", "c2", "c3"]
    assert recs[1]["raw"] == "I think it is 5" and recs[1]["value"] is None
    for r in recs:
        assert set(r) == {"key", "png_sha256", "model", "prompt_sha256", "raw", "value"}
        assert len(r["png_sha256"]) == 64 and r["model"] == "qwen/qwen4-35b-a3b"

    # second run: nothing is asked again, results come from the log, one new key is asked once
    items["c4"] = d["x"][4]
    before = len(calls)
    out2 = vr.read_cells(items, log, asker=fake)
    assert len(calls) == before + 1
    assert out2["c1"] is None and out2["c0"] == 1234 and "c4" in out2
    assert len(log.read_text().splitlines()) == 5
