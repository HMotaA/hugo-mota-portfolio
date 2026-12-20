"""Write the three art-direction mockups for T-803a (first screen and gap map); judge-written design artefact.

Usage: python3 scripts/m8_directions/gen.py <project folder>. Reads reports/gap_map.csv (published, suppressed) and
data/derived/geo_2002.csv (municipal centres); writes site/design/mockups/{ledger,atlas,brief}.html.
"""

import csv
import math
import sys
from pathlib import Path

from dirs import D
from pal import hexof

HERE = Path(__file__).parent

BASE = {
    "light": {
        "surface": "#f9fafc",
        "surface-2": "#f0f3f6",
        "surface-3": "#e3e6eb",
        "grid": "#dce0e5",
        "rule": "#c3c8ce",
        "outline": "#757b83",
        "ink-faint": "#5d646c",
        "ink-muted": "#4a5059",
        "ink": "#181d24",
    },
    "dark": {
        "surface": "#0c1015",
        "surface-2": "#13181e",
        "surface-3": "#1d2229",
        "grid": "#21272e",
        "rule": "#394049",
        "outline": "#6b727b",
        "ink-faint": "#959ca5",
        "ink-muted": "#b5bbc4",
        "ink": "#ebeff4",
    },
}
DISPLAY = {
    "ledger": "'Source Serif 4', 'Iowan Old Style', Georgia, serif",
    "atlas": "Epilogue, 'Helvetica Neue', Arial, sans-serif",
    "brief": "Newsreader, 'Iowan Old Style', Georgia, serif",
}
NOTE = (
    "Mockup for choosing a direction (stop S5b). Numbers are copied from docs/results-*.md for this mockup; the "
    "site generates every number from site/public/data. Municipalities are dots at their 2002 centres until the "
    "open-licence boundaries arrive (T-801)."
)
ECO = "These are municipal patterns, not facts about any person or household."
HEAD = "Nothing in the 2002 census predicted 2008&ndash;2018 emigration detectably better than earlier emigration did."
H2 = "Where emigration differed from what 2002 conditions predicted"
FIND = [
    (
        "No richer model beat earlier emigration",
        "0.32",
        "points of error, best gain",
        "the design could only detect 0.70 to 1.31",
        "Not detectable here",
    ),
    (
        "A more urban municipality, fewer households with an emigrant",
        "&times;0.75",
        "odds per 27 urban points",
        "interval 0.65 to 0.86, within departments",
        "Holds under every check",
    ),
    (
        "33 of 331 municipalities differ from their prediction",
        "33",
        "15 more, 18 less",
        "less in 11 of Alta Verapaz's 16",
        "Descriptive map",
    ),
]
FIND_BOX = '<p><input class="find" placeholder="Find a municipality" aria-label="Find a municipality" disabled></p>'
THEME_JS = "var r=document.documentElement;r.dataset.theme=r.dataset.theme==='dark'?'light':'dark'"


def points(width: int, root: Path) -> tuple[list[tuple[float, float, dict[str, str]]], float]:
    """Return each municipality's (x, y, gap row) on an equirectangular projection fitted to width, and the height."""
    with open(root / "data/derived/geo_2002.csv") as fh:
        geo = {r["muni_2002"]: r for r in csv.DictReader(fh)}
    with open(root / "reports/gap_map.csv") as fh:
        rows = list(csv.DictReader(fh))
    k = math.cos(math.radians(15.5))
    raw = [(float(geo[r["muni_2002"]]["lon"]) * k, -float(geo[r["muni_2002"]]["lat"]), r) for r in rows]
    xs = [p[0] for p in raw]
    ys = [p[1] for p in raw]
    pad = 14
    scale = (width - 2 * pad) / (max(xs) - min(xs))
    height = (max(ys) - min(ys)) * scale + 2 * pad
    return [((x - min(xs)) * scale + pad, (y - min(ys)) * scale + pad, r) for x, y, r in raw], height


def mark(row: dict[str, str], cls: str) -> tuple[str, str]:
    """Return the fill and the plain-words label of one municipality's mark."""
    if row["y"] == "":
        return f"url(#hatch-{cls})", "too few households to publish"
    if row["marca"] == "mas":
        return "var(--more)", f"more than predicted (+{float(row['brecha']):.1f} points)"
    if row["marca"] == "menos":
        return "var(--less)", f"less than predicted ({float(row['brecha']):.1f} points)"
    return "var(--nogap)", "no clear gap"


def svg(width: int, shape: str, rad: float, cls: str, root: Path) -> str:
    """Return the gap map as an SVG dot map (squares or circles), coloured marks drawn last."""
    pts, height = points(width, root)
    label = "Gap map mockup: 331 municipalities as dots; 15 more emigration than predicted, 18 less, 17 too few"
    out = [
        f'<svg class="{cls}" viewBox="0 0 {width} {height:.0f}" role="img" aria-label="{label} households to publish">',
        f'<defs><pattern id="hatch-{cls}" width="3" height="3" patternUnits="userSpaceOnUse" '
        'patternTransform="rotate(45)"><rect width="3" height="3" fill="var(--surface)"/>'
        '<line x1="0" y1="0" x2="0" y2="3" stroke="var(--outline)" stroke-width="1.4"/></pattern></defs>',
    ]
    for x, y, r in sorted(pts, key=lambda p: p[2]["marca"] != "ninguno"):
        fill, lab = mark(r, cls)
        title = f"<title>Municipality {r['muni_2002']}: {lab}</title>"
        stroke = 'stroke="var(--panel)" stroke-width="0.5"'
        if shape == "square":
            geom = f'<rect x="{x - rad:.1f}" y="{y - rad:.1f}" width="{2 * rad}" height="{2 * rad}"'
            out.append(f'{geom} fill="{fill}" {stroke}>{title}</rect>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad}" fill="{fill}" {stroke}>{title}</circle>')
    out.append("</svg>")
    return "\n".join(out)


def legend() -> str:
    """Return the gap map legend: three colour items, the hatch and the unit line."""
    items = [
        ("background:var(--more)", "More emigration than predicted"),
        ("background:var(--less)", "Less than predicted"),
        ("background:var(--nogap)", "No clear gap"),
    ]
    lis = "".join(f'<li><span class="key" style="{s}"></span>{t}</li>' for s, t in items)
    lis += '<li><span class="key hatch"></span>Too few households to publish</li>'
    unit = (
        "Gap = observed minus predicted, in points of % of households with an emigrant who left 2008&ndash;2018. "
        "Coloured only where the interval excludes 0."
    )
    return f'<ul class="legend" aria-label="Legend">{lis}</ul><p class="unit">{unit}</p>'


def css(k: str) -> str:
    """Return the custom properties of direction k for light (root) and dark (data-theme)."""
    v = D[k]
    blocks = []
    for m in ("light", "dark"):
        props = dict(BASE[m])
        props["panel"] = BASE[m]["surface"]
        props["accent"] = hexof(v["accent"][m])[0]
        div = v["div"][m]
        props |= {"less": hexof(div[0])[0], "nogap": hexof(div[2])[0], "more": hexof(div[4])[0]}
        props |= {f"seq-{i + 1}": hexof(c)[0] for i, c in enumerate(v["seq"][m])}
        sel = ":root" if m == "light" else ':root[data-theme="dark"]'
        blocks.append(sel + "{" + "".join(f"--{n}:{c};" for n, c in props.items()) + "}")
    return "\n".join(blocks)


def swatches() -> str:
    """Return the palette strip shown under each mockup's legend."""

    def sw(var: str) -> str:
        return f'<span class="s" style="background:var(--{var})"></span>'

    ramp = "".join(sw(f"seq-{i}") for i in range(1, 6))
    gap = sw("less") + sw("nogap") + sw("more")
    return f'<div class="swatches">Palette: accent {sw("accent")} gap {gap} share ramp {ramp}</div>'


def page(k: str, body: str) -> str:
    """Return the whole HTML page of direction k around its body."""
    v = D[k]
    style = (
        css(k)
        + (HERE / "common.css").read_text()
        + f"h1,h2,h3,.display{{font-family:{DISPLAY[k]}}}"
        + (HERE / f"{k}.css").read_text()
    )
    byline = (
        'Guatemala emigration, 2008&ndash;2018 · by <a href="https://github.com/HMotaA">Hugo Mota</a>, '
        "Senior Product Manager"
    )
    button = f'<button class="theme" type="button" onclick="{THEME_JS}">Light / dark</button>'
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f"<title>Direction mockup: {v['name']}</title>\n<style>{style}</style></head>\n<body>\n"
        f'<div class="note"><b>{v["name"]}</b> · {NOTE}</div>\n'
        f'<div class="bar"><span>{byline}</span>\n{button}</div>\n{body}\n</body></html>\n'
    )


def ledger(root: Path) -> str:
    """Return the ledger body: title block, Table 1 and the gap map beside its legend."""
    rows = "".join(
        f'<tr><td class="mono">{i + 1}</td><th scope="row">{f[0]}</th><td class="num big">{f[1]}</td>'
        f'<td>{f[2]}<br><span class="sub">{f[3]}</span></td><td><span class="grade">{f[4]}</span></td></tr>'
        for i, f in enumerate(FIND)
    )
    head = "<tr><th>No.</th><th>Finding</th><th>Number</th><th>Read it as</th><th>Grade</th></tr>"
    fig = "Fig. 5. Gap by municipality, 2002 boundaries (dots: mockup)."
    return (
        '<main class="wrap">\n<header class="title">'
        '<p class="eyebrow mono">CENSO 2002 &rarr; CENSO 2018 · REBUILT FROM THE PRINTED REPORT</p>\n'
        f'<h1>{HEAD}</h1><p class="eco">{ECO}</p></header>\n'
        '<table class="ledger"><caption class="mono">Table 1. What the study found</caption>\n'
        f"<thead>{head}</thead>\n<tbody>{rows}</tbody></table>\n"
        '<section class="gap"><div><p class="eyebrow mono">CHAPTER 5 · THE GAP MAP</p>\n'
        f'<h2>{H2}</h2>\n<p class="eco">{ECO}</p>{legend()}{FIND_BOX}\n'
        f'<p><a class="primary" href="#">Open the gap map</a></p>{swatches()}</div>\n'
        f"<figure>{svg(560, 'square', 3.4, 'ledger-map', root)}"
        f'<figcaption class="mono">{fig}</figcaption></figure></section>\n</main>'
    )


def atlas(root: Path) -> str:
    """Return the atlas body: the map as the first screen, findings as annotations under it."""
    finds = "".join(
        f'<li><span class="num big">{f[1]}</span><h3>{f[0]}</h3><p>{f[2]}; {f[3]}.</p>'
        f'<span class="grade">{f[4]}</span></li>'
        for f in FIND
    )
    return (
        f'<main>\n<section class="hero"><figure class="map">{svg(900, "circle", 4.6, "atlas-map", root)}</figure>\n'
        '<div class="panel"><p class="eyebrow">Guatemala · 331 municipalities · 2008&ndash;2018</p>\n'
        f'<h1>{HEAD}</h1><p class="eco">{ECO}</p>{legend()}\n'
        '<p><a class="primary" href="#">Explore the gap map</a></p></div></section>\n'
        f'<ol class="finds">{finds}</ol>\n'
        f'<section class="ch"><p class="eyebrow">Chapter 5 · the gap map</p><h2>{H2}</h2>\n'
        f'<p class="eco">{ECO}</p>{FIND_BOX}{swatches()}</section>\n</main>'
    )


def brief(root: Path) -> str:
    """Return the brief body: headline, three big numbers, the map as a figure, then the map chapter."""
    nums = "".join(
        f'<div><dt>{f[0]}</dt><dd><span class="num big">{f[1]}</span> <span class="what">{f[2]}</span>'
        f'<span class="sub">{f[3]}</span><span class="grade">{f[4]}</span></dd></div>'
        for f in FIND
    )
    small = svg(420, "circle", 3.0, "brief-small", root)
    big = svg(640, "circle", 4.0, "brief-map", root)
    return (
        '<main class="wrap">\n<section class="lead"><div>'
        '<p class="kicker">Research brief · Guatemala, 2002 and 2018 censuses</p>\n'
        f'<h1>{HEAD}</h1><p class="eco">{ECO}</p>\n<dl class="nums">{nums}</dl></div>\n'
        f"<aside><figure>{small}<figcaption>Gap map, chapter 5. Dots are a mockup.</figcaption></figure>\n"
        '<a class="primary" href="#">Read the gap map</a></aside></section>\n'
        f'<section class="ch"><p class="kicker">Chapter 5</p><h2>{H2}</h2>\n'
        f'<div class="cols"><figure>{big}</figure><div><p class="eco">{ECO}</p>{legend()}\n'
        f"{FIND_BOX}{swatches()}</div></div></section>\n</main>"
    )


def main(argv: list[str]) -> None:
    """Write the three mockups under <project>/site/design/mockups."""
    root = Path(argv[1])
    out = root / "site/design/mockups"
    out.mkdir(parents=True, exist_ok=True)
    for k, body in (("ledger", ledger), ("atlas", atlas), ("brief", brief)):
        (out / f"{k}.html").write_text(page(k, body(root)))


if __name__ == "__main__":
    main(sys.argv)
