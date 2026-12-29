"""scripts/reproduce.py (final review F26): passes on the published numbers, fails when one digit differs."""

from pathlib import Path

import pandas as pd
import pytest

from scripts import reproduce as rp


def published() -> dict[str, pd.DataFrame]:
    """Return the three published tables."""
    return {name: pd.read_csv(path) for name, path in rp.PUBLISHED.items()}


def run_with(monkeypatch: pytest.MonkeyPatch, got: dict[str, pd.DataFrame]) -> int:
    """Run main with these tables in place of the refitted ones."""
    monkeypatch.setattr(rp, "run_variant", lambda frame, inputs: got)
    return rp.main()


def test_inputs_are_committed_and_municipal() -> None:
    """Every input is in the repository, one row per development municipality."""
    for path in [*rp.INPUTS, rp.DATA, *map(str, rp.PUBLISHED.values())]:
        assert Path(path).is_file(), path
    assert len(pd.read_csv(rp.DATA)) == 266


def test_passes_on_the_published_numbers(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """The published tables themselves pass, with one result line."""
    assert run_with(monkeypatch, published()) == 0
    assert capsys.readouterr().out.startswith("PASS  reports/part2_models.csv: 16 rows")


@pytest.mark.parametrize(
    ("table", "row", "column", "shift", "code"),
    [
        ("modelos", 1, "estimado", 1e-5, 1),
        ("puntajes", 1, "mae_hogar", 0.01, 1),
        ("puntajes", 4, "mae_municipio", 0.01, 0),
        ("puntajes", 4, "mae_municipio", 0.03, 1),
        ("puntajes", 5, "pendiente", 0.03, 1),
        ("comparacion", 0, "ic_inf", -0.01, 1),
        ("comparacion", 0, "ic_inf", float("nan"), 1),
    ],
)
def test_one_changed_number(  # noqa: PLR0913 - one case per argument
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    table: str,
    row: int,
    column: str,
    shift: float,
    code: int,
) -> None:
    """A changed digit fails and is named; only the Gaussian process has a small slack."""
    got = published()
    got[table].loc[row, column] += shift
    assert run_with(monkeypatch, got) == code
    assert (f"{table}, {got[table]['modelo'][row]}, {column}" in capsys.readouterr().out) == bool(code)


def test_a_flag_or_a_missing_row_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    """A yes/no column that flips fails, and so does a lost row."""
    got = published()
    got["comparacion"].loc[0, "supera_b"] = True
    assert run_with(monkeypatch, got) == 1
    assert run_with(monkeypatch, {**published(), "modelos": published()["modelos"].iloc[1:]}) == 1


@pytest.mark.parametrize(("given", "code"), [("--help", 0), ("x", 2), ("0", 2)])
def test_an_argument_prints_the_usage_and_starts_no_fit(
    given: str, code: int, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The refit takes half an hour, so asking for help must not start it."""
    monkeypatch.setattr(rp, "run_variant", lambda *_: pytest.fail("a fit started"))
    assert rp.main([given]) == code
    assert "Usage: python -m scripts.reproduce" in capsys.readouterr().out


def test_a_number_limits_the_processes(monkeypatch: pytest.MonkeyPatch) -> None:
    """Both steps that start several processes get the limit before a fit starts."""
    seen: list[tuple[int, int]] = []

    def fake(_frame: pd.DataFrame, _inputs: list[str]) -> dict[str, pd.DataFrame]:
        seen.append((rp.part2.WORKERS, rp.compare.WORKERS))
        return published()

    monkeypatch.setattr(rp.part2, "WORKERS", 8)
    monkeypatch.setattr(rp.compare, "WORKERS", 9)
    monkeypatch.setattr(rp, "run_variant", fake)
    assert rp.main() == 0
    assert rp.main(["3"]) == 0
    assert seen == [(8, 9), (3, 3)]
