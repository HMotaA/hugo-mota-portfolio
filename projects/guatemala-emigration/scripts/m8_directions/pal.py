"""OKLCH colour helpers and the base surfaces, semantic colours and CBL accent used to check the directions."""

import math

Color = tuple[float, float, float]
LINEAR_KNEE = 0.0031308  # sRGB transfer: linear segment below this value
GAMMA = 2.4
GAMUT_TOL = 1e-4  # rounding slack when testing a channel against 0..1


def oklch_to_oklab(lightness: float, chroma: float, hue: float) -> Color:
    """Return OKLab (L, a, b) for an OKLCH colour, hue in degrees."""
    return (lightness, chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue)))


def oklab_to_lin(lightness: float, a: float, b: float) -> Color:
    """Return linear sRGB (r, g, b) for an OKLab colour, unclipped (Ottosson's matrices)."""
    lc = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    mc = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    sc = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * lc - 3.3077115913 * mc + 0.2309699292 * sc,
        -1.2684380046 * lc + 2.6097574011 * mc - 0.3413193965 * sc,
        -0.0041960863 * lc - 0.7034186147 * mc + 1.7076147010 * sc,
    )


def enc(x: float) -> float:
    """Return the sRGB-encoded value of a linear channel, clipped to 0..1."""
    x = min(max(x, 0), 1)
    return 12.92 * x if x <= LINEAR_KNEE else 1.055 * x ** (1 / GAMMA) - 0.055


def hexof(c: Color) -> tuple[str, bool]:
    """Return the hex of an OKLCH colour and whether it lies inside the sRGB gamut."""
    lin = oklab_to_lin(*oklch_to_oklab(*c))
    inside = all(-GAMUT_TOL <= v <= 1 + GAMUT_TOL for v in lin)
    return "#" + "".join(f"{round(enc(v) * 255):02x}" for v in lin), inside


def lum(c: Color) -> float:
    """Return the WCAG relative luminance of an OKLCH colour."""
    lin = [min(max(v, 0), 1) for v in oklab_to_lin(*oklch_to_oklab(*c))]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def cr(a: Color, b: Color) -> float:
    """Return the WCAG contrast ratio between two OKLCH colours."""
    x, y = sorted([lum(a), lum(b)])
    return (y + 0.05) / (x + 0.05)


def d(a: Color, b: Color) -> float:
    """Return the Euclidean OKLab distance between two OKLCH colours."""
    return math.dist(oklch_to_oklab(*a), oklch_to_oklab(*b))


SURF = {
    "light": [(0.985, 0.003, 255), (0.962, 0.005, 255), (0.925, 0.007, 255)],
    "dark": [(0.17, 0.012, 255), (0.205, 0.014, 255), (0.25, 0.016, 255)],
}
SEM = {
    "light": [(0.49, 0.11, 150), (0.50, 0.11, 65), (0.50, 0.15, 27), (0.49, 0.10, 245)],
    "dark": [(0.78, 0.12, 150), (0.80, 0.11, 75), (0.74, 0.13, 27), (0.77, 0.10, 245)],
}
CBL = {"light": (0.86, 0.13, 85), "dark": (0.86, 0.13, 85)}
