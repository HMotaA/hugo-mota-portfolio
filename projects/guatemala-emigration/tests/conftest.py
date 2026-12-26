"""Shared pytest setup (M0 T-004): tests marked needs_r skip on a machine without Rscript."""

import shutil

import pytest

NO_R = "Rscript not found; runs on the Mac"


def pytest_configure(config: pytest.Config) -> None:
    """Register the needs_r marker."""
    config.addinivalue_line("markers", "needs_r: the test runs R through Rscript")
    config.addinivalue_line("markers", "slow: takes over 30 seconds; `make test-quick` leaves it out")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip needs_r tests, with a named reason, when Rscript is not on PATH."""
    if shutil.which("Rscript"):
        return
    skip = pytest.mark.skip(reason=NO_R)
    for item in items:
        if "needs_r" in item.keywords:
            item.add_marker(skip)
