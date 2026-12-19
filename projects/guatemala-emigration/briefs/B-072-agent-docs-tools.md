# Brief B-072: the agent's document and scan tools (exact-code brief, new file)

## Goal
Create `src/agent_docs.py` with exactly the code below. The tests in `tests/test_agent_docs.py` must pass. Do not
edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_agent_docs.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`,
  `config/`, `agent/`** or any other file in `src/`. The tests build their own database and documents.
- **Never run the module and never run anything in the scripts folder**; the judge does.

## Context
M6 T-605. Two of the three tools of "Ask the study". `lookup_study` reads only the study's own documents under
`docs/` (results, pre-registrations, designs, rules, the cards, the decisions log and the plan): the list of
documents, a document's sections, one section's text (at most 4,000 characters) or the sections that hold every
word of a query. `scan_cell` returns the accepted cells of the printed 2002 report for one table and municipality,
through the agent's locked database connection, with parameters rather than SQL text. The rule fixes every detail,
so this brief gives the code itself.

## The file `src/agent_docs.py` (copy exactly)
```python
"""The agent's two other tools: sections of the study's documents, and cells of the printed 2002 report (M6 T-605)."""

import re
from pathlib import Path
from typing import Any

import duckdb

DOC_GLOBS = (
    "results-*.md",
    "prereg-*.md",
    "design-*.md",
    "rule-*.md",
    "data-card.md",
    "model-card.md",
    "data-decisions.md",
    "plan-emigration-drivers.md",
)
HEADING = re.compile(r"^(#{2,3}) +(.+?) *$", re.MULTILINE)
MAX_TEXT = 4000
MAX_HITS = 5
MIN_WORD = 3


def allowed_docs(root: str) -> dict[str, Path]:
    """Return the documents the agent may read, by name without extension, sorted."""
    found = {p.stem: p for g in DOC_GLOBS for p in Path(root, "docs").glob(g)}
    return dict(sorted(found.items()))


def sections(text: str) -> list[dict[str, str]]:
    """Split a document at its ## and ### headings: anchor (lowercase words joined by -), title and body."""
    heads = list(HEADING.finditer(text))
    out = [
        {"anchor": "top", "title": "(before the first heading)", "body": text[: heads[0].start()] if heads else text}
    ]
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        anchor = "-".join(re.findall(r"[a-z0-9]+", m.group(2).lower()))
        out.append({"anchor": anchor, "title": m.group(2), "body": text[m.end() : end].strip()})
    return out


def search(docs: dict[str, Path], query: str, doc: str | None = None) -> dict[str, Any]:
    """Return up to MAX_HITS sections (of one document, or all) holding every word of three letters or more."""
    words = [w for w in re.findall(r"\w+", query.lower()) if len(w) >= MIN_WORD]
    hits = []
    for name, path in docs.items():
        if doc and name != doc:
            continue
        for s in sections(path.read_text(encoding="utf-8")):
            low = (s["title"] + " " + s["body"]).lower()
            if words and all(w in low for w in words):
                hits.append({"doc": name, "section": s["anchor"], "title": s["title"], "snippet": s["body"][:300]})
    return {"query": query, "hits": hits[:MAX_HITS], "more": len(hits) > MAX_HITS}


def lookup_study(
    root: str, doc: str | None = None, section: str | None = None, query: str | None = None
) -> dict[str, Any]:
    """Return the document list, a document's sections, one section's text, or the sections matching a query."""
    docs = allowed_docs(root)
    if query:
        return search(docs, query, doc)
    if doc is None:
        return {"docs": list(docs)}
    if doc not in docs:
        return {"error": f"unknown document: {doc}"}
    parts = sections(docs[doc].read_text(encoding="utf-8"))
    if section is None:
        return {"doc": doc, "sections": [{"section": s["anchor"], "title": s["title"]} for s in parts]}
    for s in parts:
        if s["anchor"] == section:
            body = s["body"]
            return {
                "doc": doc,
                "section": section,
                "title": s["title"],
                "text": body[:MAX_TEXT],
                "truncated": len(body) > MAX_TEXT,
            }
    return {"error": f"unknown section: {section}"}


def scan_cell(
    con: duckdb.DuckDBPyConnection, cuadro: str, muni_2002: int, variable: str | None = None
) -> dict[str, Any]:
    """Return the printed 2002 report's accepted cells for one table and municipality (one variable or all)."""
    sql = (
        "SELECT c.cuadro, c.muni_2002, m.municipio, m.departamento, c.variable, c.valor, c.pagina_pdf, c.estado "
        "FROM censo2002 c JOIN municipios m ON m.muni_2002 = c.muni_2002 WHERE c.cuadro = ? AND c.muni_2002 = ?"
    )
    params: list[Any] = [cuadro, muni_2002]
    if variable is not None:
        sql += " AND c.variable = ?"
        params.append(variable)
    cur = con.execute(sql + " ORDER BY c.variable", params)
    cols = [d[0] for d in cur.description]
    cells = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]
    if not cells:
        return {"error": "no accepted cell for that table, municipality and variable"}
    return {"cells": cells}
```

## Known pitfalls
- Keep the regular expressions exactly as written, including the raw-string prefixes.
- `scan_cell` passes values as query parameters (`?`); never build them into the SQL text.

## How to work
- Create the file with the write tool, then run the checks. Run commands from the current folder; don't `cd`. Keep
  your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/agent_docs.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/agent_docs.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/agent_docs.py && .venv/bin/python -m ruff check src/agent_docs.py tests/test_agent_docs.py && .venv/bin/python -m mypy --follow-imports=silent src/agent_docs.py && .venv/bin/python -m pytest -q tests/test_agent_docs.py tests/test_src_hygiene.py`
