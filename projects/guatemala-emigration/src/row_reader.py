"""Baseline whole-row reader, pure functions (M1 T-111, brief B-058)."""

import re
from collections import defaultdict
from typing import Any

PAD = 0.004
KEY = ("cuadro", "page", "departamento", "fila")
ROW_REPLY = re.compile(r"^(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\s+(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+))*$")
TOKEN = re.compile(r"[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+")


def row_groups(index_rows: list[dict[str, Any]], cell_ids: set[str]) -> dict[str, list[dict[str, Any]]]:
    """Return {row key: the row's cells sorted left to right} for rows with a wanted cell and every cell boxed."""
    rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in index_rows:
        rows["|".join(str(r[k]) for k in KEY)].append(r)
    out: dict[str, list[dict[str, Any]]] = {}
    for key, cells in rows.items():
        if any(c["cell_id"] in cell_ids for c in cells) and all(c["box"] is not None for c in cells):
            out[key] = sorted(cells, key=lambda c: (c["box"][0], c["cell_id"]))
    return out


def strip_box(cells: list[dict[str, Any]]) -> tuple[float, float, float, float]:
    """Return the union of the cells' boxes, widened PAD page widths left and right, within 0..1."""
    return (
        max(0.0, min(c["box"][0] for c in cells) - PAD),
        min(c["box"][1] for c in cells),
        min(1.0, max(c["box"][2] for c in cells) + PAD),
        max(c["box"][3] for c in cells),
    )


def parse_row(text: str) -> list[int]:
    """Return the reply's numbers left to right, or [] unless it is only numbers like 12,345 or 7 split by spaces."""
    t = text.strip()
    if ROW_REPLY.match(t) is None:
        return []
    return [int(x.replace(",", "")) for x in TOKEN.findall(t)]


def map_row(cells: list[dict[str, Any]], values: list[int]) -> dict[str, int | None]:
    """Return {cell id: value} by position when the counts match, else every cell None."""
    if len(values) != len(cells):
        return {c["cell_id"]: None for c in cells}
    return {c["cell_id"]: v for c, v in zip(cells, values, strict=True)}
