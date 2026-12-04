"""B-022: design tokens from design/DESIGN.md to site/src/tokens.ts (M3 plan, section 5)."""

import re

import pytest

from spike.src.site_export import tokens as T

MD = T.DESIGN.read_text()


def test_parse_reads_every_colour_in_file_order() -> None:
    colors = T.parse_colors(MD)
    names = list(colors)
    assert names[:3] == ["night", "night-2", "panel"]
    assert [f"type-{t}" for t in range(1, 11)] == [n for n in names if re.fullmatch(r"type-\d+", n)]
    assert [f"type-{t}-dim" for t in range(1, 11)] == [n for n in names if n.endswith("-dim")]
    assert len(names) == len(set(names)) == 39


def test_parse_keeps_the_exact_values() -> None:
    colors = T.parse_colors(MD)
    assert colors["night"] == "#090d18"
    assert colors["accent"] == "#f8ca65"
    assert colors["type-6"] == "#fdcbe9"
    assert colors["type-10-dim"] == "#506b57"
    assert colors["veil"] == "#090d18eb"


def test_parse_stops_at_the_next_top_level_key() -> None:
    md = '---\nname: x\ncolors:\n  a: "#000000"\n  b: "#ffffff"   # note\ntypography:\n  c: "#123456"\n---\n'
    assert T.parse_colors(md) == {"a": "#000000", "b": "#ffffff"}


@pytest.mark.parametrize("md", [
    'name: x\ncolors:\n  a: "#000000"\n',                    # no front matter
    '---\ncolors:\n  a: "red"\n---\n',                        # not a hex colour
    '---\ncolors:\n  a: "#00000"\n---\n',                     # 5 digits
    '---\ncolors:\ntypography:\n---\n',                       # empty block
])
def test_parse_rejects_bad_input(md: str) -> None:
    with pytest.raises(ValueError):
        T.parse_colors(md)


def test_parse_needs_a_colors_block() -> None:
    with pytest.raises(ValueError):
        T.parse_colors("---\nname: x\n---\n")


@pytest.mark.parametrize("hex_colour, expected", [
    ("#000000", (0.0, 0.0, 0.0, 1.0)),
    ("#ffffff", (1.0, 1.0, 1.0, 1.0)),
    ("#808080", (0.215861, 0.215861, 0.215861, 1.0)),
    ("#0a0a0a", (0.003035, 0.003035, 0.003035, 1.0)),    # the linear part of the sRGB curve
    ("#090d18eb", (0.002732, 0.004025, 0.009134, 0.921569)),
])
def test_srgb_to_linear(hex_colour: str, expected: tuple[float, float, float, float]) -> None:
    assert T.srgb_to_linear(hex_colour) == pytest.approx(expected, abs=1e-6)


def test_render_has_header_every_token_and_type_lists() -> None:
    colors = T.parse_colors(MD)
    text = T.render_ts(colors)
    assert text.startswith(T.HEADER)
    for name, value in colors.items():
        assert f'  "{name}": "{value}",' in text
    assert 'export const typeColor = [color["type-1"], ' in text
    assert 'color["type-10-dim"]] as const;' in text
    assert "export type TokenName = keyof typeof color;" in text
    assert text.endswith("\n")


def test_render_linear_values_are_rounded_floats() -> None:
    text = T.render_ts({"a": "#808080", "b": "#090d18eb"})
    assert '  "a": [0.215861, 0.215861, 0.215861, 1.0],' in text
    assert '  "b": [0.002732, 0.004025, 0.009134, 0.921569],' in text


def test_committed_tokens_are_up_to_date() -> None:
    assert T.OUT.read_text() == T.render_ts(T.parse_colors(MD))
    assert T.main(["--check"]) == 0


def test_check_fails_when_out_of_date(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(T, "OUT", tmp_path / "tokens.ts")
    assert T.main(["--check"]) == 1
    assert T.main([]) == 0
    assert T.main(["--check"]) == 0


def test_render_always_writes_the_type_lists() -> None:
    """The type lists are not optional: a DESIGN.md without type colours must fail the site's typecheck loudly."""
    text = T.render_ts({"a": "#000000"})
    assert 'export const typeColor = [color["type-1"], ' in text
    assert "export const typeDim = [" in text
