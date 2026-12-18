"""Acceptance tests for src/desk_explain.py (M3, T-303, brief B-065). Judge-written; the coder may not edit them."""

from __future__ import annotations

import base64
from pathlib import Path

from src import desk_explain as de

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = "Readers' answers: {readings}\nAnswer with JSON only."


def test_fill_prompt_keeps_parsable_readings_in_order_with_commas() -> None:
    readings = {"vision_ocr": None, "qwen": 1234, "claude_blind": 1284}
    assert de.fill_prompt(TEMPLATE, readings) == "Readers' answers: 1,234, 1,284\nAnswer with JSON only."
    assert de.fill_prompt(TEMPLATE, {"qwen": 7, "claude_blind": 9}) == "Readers' answers: 7, 9\nAnswer with JSON only."
    assert de.fill_prompt(TEMPLATE, {"claude_blind": 9, "qwen": 7}) == "Readers' answers: 9, 7\nAnswer with JSON only."
    assert de.fill_prompt(TEMPLATE, {"qwen": 0, "claude_blind": 12176}) == (
        "Readers' answers: 0, 12,176\nAnswer with JSON only."
    )
    assert de.fill_prompt(TEMPLATE, {"qwen": None}) == "Readers' answers: \nAnswer with JSON only."


def test_fill_prompt_on_the_committed_prompt_file() -> None:
    template = (ROOT / "config" / "desk_explain_prompt.txt").read_text(encoding="utf-8")
    out = de.fill_prompt(template, {"vision_ocr": None, "qwen": 7, "claude_blind": 9})
    assert "Readers' answers: 7, 9\n" in out
    assert "{readings}" not in out
    assert out.replace("Readers' answers: 7, 9", "Readers' answers: {readings}") == template


def test_request_body() -> None:
    png = b"\x89PNG\r\n\x1a\nfake"
    body = de.request_body("explain this", png, "qwen/qwen4-35b-a3b")
    assert body == {
        "model": "qwen/qwen4-35b-a3b",
        "temperature": 0,
        "seed": 1,
        "max_tokens": 10000,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "explain this"},
                    {
                        "type": "image_url",
                        "image_url": {"url": "data:image/png;base64," + base64.b64encode(png).decode("ascii")},
                    },
                ],
            }
        ],
    }


def test_parse_answer() -> None:
    plain = '{"cause": "edge_cut", "note": "the left digit is cut"}'
    assert de.parse_answer(plain) == {"cause": "edge_cut", "note": "the left digit is cut"}
    assert de.parse_answer("  " + plain + "\n") == {"cause": "edge_cut", "note": "the left digit is cut"}
    assert de.parse_answer("```json\n" + plain + "\n```") == {"cause": "edge_cut", "note": "the left digit is cut"}
    assert de.parse_answer("```\n" + plain + "\n```") == {"cause": "edge_cut", "note": "the left digit is cut"}
    assert de.parse_answer("The cause is a smudge.") == "The cause is a smudge."
    assert de.parse_answer("  The cause is a smudge.\n") == "The cause is a smudge."
    assert de.parse_answer(' ["edge_cut"] ') == '["edge_cut"]'
    assert de.parse_answer('"edge_cut"') == '"edge_cut"'
    assert de.parse_answer("") == ""
    assert de.parse_answer('{"cause": "smudge", "note": "x", "extra": 1}') == {
        "cause": "smudge",
        "note": "x",
        "extra": 1,
    }


def test_constants_and_no_side_effects() -> None:
    assert (de.TEMPERATURE, de.SEED, de.MAX_TOKENS) == (0, 1, 10000)  # Amendment 1 of prereg-desk.md
    src = (ROOT / "src" / "desk_explain.py").read_text(encoding="utf-8")
    for word in ("urllib", "requests", "subprocess", "open(", "index.jsonl", "print("):
        assert word not in src
