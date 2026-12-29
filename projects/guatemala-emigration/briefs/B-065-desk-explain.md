# Brief B-065: the desk explainer's prompt, request and answer parsing (exact-code brief, new file)

## Goal
Create `src/desk_explain.py` with exactly the code below. The tests in `tests/test_desk_explain.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_desk_explain.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`** or any
  other file in `src/`. The tests read `config/desk_explain_prompt.txt`; you do not need to open it.
- **Never call the LM Studio server and never run any script under the scripts folder**; the judge does.

## Context
M3 T-303. For each cell where readers disagree, a local Qwen vision model is shown the crop and the readers' answers
and names one visible cause. This module holds only the pure parts: filling the prompt, building the request body and
parsing the reply. The judge's own runner makes the calls. The rule fixes the request settings, so this brief gives
the code itself.

## The file `src/desk_explain.py` (copy exactly)
```python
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
MAX_TOKENS = 300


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
```

## Known pitfalls
- `f"{v:,}"` writes thousands commas (12,176), as the printed tables do.
- A reply that parses to a list or a string is not an answer object: return the stripped text.
- Keep the `# noqa: ANN401 - a parsed JSON object, or the raw text` comment as written.

## How to work
- Create the file with the write tool, then run the checks. Run commands from the current folder; don't `cd`. Keep
  your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/desk_explain.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/desk_explain.py`; no other file, inside or outside the repo.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/desk_explain.py && .venv/bin/python -m ruff check src/desk_explain.py tests/test_desk_explain.py && .venv/bin/python -m mypy src/desk_explain.py && .venv/bin/python -m pytest -q tests/test_desk_explain.py tests/test_src_hygiene.py`
