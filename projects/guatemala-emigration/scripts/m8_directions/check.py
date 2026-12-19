"""Print the palette tables of site/design/directions.md: gamut, distances and contrasts of each direction."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from dirs import D  # noqa: E402
from pal import CBL, SEM, SURF, Color, cr, d, hexof  # noqa: E402


def fmt(c: Color) -> str:
    """Return a colour as its OKLCH literal and hex."""
    return f"`oklch({c[0]:.2f} {c[1]:.3f} {c[2]})` {hexof(c)[0]}"


def rows(k: str, m: str) -> list[str]:
    """Return the three table rows of direction k in mode m, failing on a colour outside the sRGB gamut."""
    v = D[k]
    a, dv, sq = v["accent"][m], v["div"][m], v["seq"][m]
    if not all(hexof(c)[1] for c in [a, *dv, *sq]):
        raise SystemExit(f"{k} {m}: a colour is outside the sRGB gamut")
    name = "accent-dark" if m == "dark" else "accent"
    sem, cbl, ring = min(d(a, s) for s in SEM[m]), d(a, CBL[m]), min(cr(a, s) for s in SURF[m])
    ends = [min(cr(c, s) for s in SURF[m]) for c in (dv[0], dv[4])]
    acc = min(d(c, a) for c in (dv[0], dv[2], dv[4]))
    dark = max(min(cr(c, s) for s in SURF[m]) for c in sq)
    return [
        f"| {name} | {fmt(a)} | sem {sem:.3f}, CBL {cbl:.3f}, ring {ring:.2f}:1 |",
        f"| gap less / none / more ({m}) | {fmt(dv[0])} · {fmt(dv[2])} · {fmt(dv[4])} | ends {ends[0]:.2f}:1 and "
        f"{ends[1]:.2f}:1; apart {d(dv[0], dv[4]):.3f}; from accent {acc:.3f} |",
        f"| share ramp ({m}) | {' · '.join(hexof(c)[0] for c in sq)} | darkest {dark:.2f}:1 |",
    ]


if __name__ == "__main__":
    for key in D:
        print(f"### {D[key]['name']}")
        for mode in ("light", "dark"):
            print("\n".join(rows(key, mode)))
