"""The file with the intervals to quote gives the ones that its page quotes."""

import csv
from pathlib import Path

FOLDER = Path("docs/checks/part4-coverage")


def test_the_file_quotes_what_the_page_quotes() -> None:
    """One interval for the table, except the border distance, which fails in one arm."""
    rows = {r["term"]: r for r in csv.DictReader((FOLDER / "recommended_intervals.csv").open(encoding="utf-8"))}
    assert len(rows) == 13
    other = {t for t, r in rows.items() if r["interval"] != "slope may differ, t17"}
    assert other == {"dist_frontera_mx_km"}
    page = (FOLDER / "README.md").read_text(encoding="utf-8")
    for term in ("Services", "emig_previa_1992_2002_pct"):
        r = rows[term]
        assert f"{float(r['odds_ratio']):.2f} ({float(r['low']):.2f}\u2013{float(r['high']):.2f})" in page
