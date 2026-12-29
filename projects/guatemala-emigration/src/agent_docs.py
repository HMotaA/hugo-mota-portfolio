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
