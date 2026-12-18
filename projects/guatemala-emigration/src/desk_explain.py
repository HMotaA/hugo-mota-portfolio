"""The desk's explainer (M3, T-303): the prompt, the request and the answer of one Qwen vision call per disagreement.

Pure functions only; the judge's runner `scripts/m3_explain.py` makes the calls to the local LM Studio server.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Mapping
from typing import Any

TEMPERATURE = 0
SEED = 1
MAX_TOKENS = 10000  # Amendment 1 of docs/prereg-desk.md: measured replies took up to 4,163 tokens


def fill_prompt(template: str, readings: Mapping[str, int | None]) -> str:
    """Return the template with `{readings}` replaced by the parsable readings, in the mapping's order, as 1,234."""
    answers = ", ".join(f"{v:,}" for v in readings.values() if v is not None)
    return template.replace("{readings}", answers)


def request_body(prompt: str, png: bytes, model: str) -> dict[str, Any]:
    """Return the chat-completions body: one user message with the prompt text, then the PNG as a data URL."""
    b64 = base64.b64encode(png).decode("ascii")
    return {
        "model": model,
        "temperature": TEMPERATURE,
        "seed": SEED,
        "max_tokens": MAX_TOKENS,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ],
            }
        ],
    }


def parse_answer(text: str) -> Any:  # noqa: ANN401 - a parsed JSON object, or the raw text
    """Return the JSON object in the reply (a ```json fence removed first), or the stripped text when there is none."""
    body = text.strip()
    if body.startswith("```"):
        body = body.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError:
        return text.strip()
    return parsed if isinstance(parsed, dict) else text.strip()
