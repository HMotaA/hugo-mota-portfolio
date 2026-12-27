"""T-002: scripts/find_paths.py on synthetic folder trees (no real files are read)."""

import hashlib
import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("find_paths", Path(__file__).parents[1] / "scripts" / "find_paths.py")
assert SPEC and SPEC.loader
fp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fp)

CSVS = ["PERSONA - BDP.csv", "HOGAR_BDP.csv", "MIGRACION_BDP.csv"]
PDF = b"%PDF-1.4 synthetic census report"
PREFIX = hashlib.sha256(PDF).hexdigest()[:16]


def example() -> dict:
    """Return the example config with roots under a fake home."""
    return {"pdf_2002": {"path": None, "sha256": None},
            "microdata_2018": {"dir": None, "files": CSVS},
            "extraction_worktree": {"path": "~/gtm-extraction-src", "commit": None},
            "extraction_work": {"path": None},
            "studio": "../../../studio",
            "search_roots": ["~/pm-portfolio", "~/Documents", "~/Downloads"]}


def make(home: Path, pdf_at: list[str], csv_at: list[str], verified_at: list[str]) -> None:
    """Plant the PDF, the three CSVs and muni_verified.json at the given relative folders."""
    for rel in pdf_at:
        (home / rel).mkdir(parents=True, exist_ok=True)
        (home / rel / "censo2002.pdf").write_bytes(PDF)
    for rel in csv_at:
        (home / rel).mkdir(parents=True, exist_ok=True)
        for c in CSVS:
            (home / rel / c).write_text("x\n", encoding="utf-8")
    for rel in verified_at:
        (home / rel).mkdir(parents=True, exist_ok=True)
        (home / rel / "muni_verified.json").write_text("{}", encoding="utf-8")
    (home / "Documents").mkdir(exist_ok=True)


def test_each_key_resolves_once(tmp_path: Path) -> None:
    """Every key finds exactly one candidate and is written with its hash or sizes."""
    make(tmp_path, ["Documents/Datos/2002"], ["Documents/Datos/db_csv_"], ["Downloads/work"])
    (tmp_path / "Documents/other.pdf").write_bytes(b"%PDF other")
    cfg, problems = fp.resolve(example(), tmp_path, PREFIX)
    assert problems == []
    assert cfg["pdf_2002"]["path"] == str(tmp_path / "Documents/Datos/2002/censo2002.pdf")
    assert cfg["pdf_2002"]["sha256"].startswith(PREFIX)
    assert cfg["microdata_2018"]["dir"] == str(tmp_path / "Documents/Datos/db_csv_")
    assert cfg["microdata_2018"]["sizes"] == {c: 2 for c in CSVS}
    assert cfg["extraction_work"]["path"] == str(tmp_path / "Downloads/work")
    assert cfg["extraction_worktree"] == {"path": None, "commit": None}


def test_missing_work_folder_is_null_not_a_stop(tmp_path: Path) -> None:
    """No muni_verified.json anywhere: extraction_work is null, not a stop."""
    make(tmp_path, ["Documents/a"], ["Documents/b"], [])
    cfg, problems = fp.resolve(example(), tmp_path, PREFIX)
    assert problems == []
    assert cfg["extraction_work"] == {"path": None}


@pytest.mark.parametrize("pdf_at,csv_at,key", [
    ([], ["Documents/b"], "pdf_2002: 0"),
    (["Documents/a", "Downloads/c"], ["Documents/b"], "pdf_2002: 2"),
    (["Documents/a"], [], "microdata_2018: 0"),
    (["Documents/a"], ["Documents/b", "Downloads/d"], "microdata_2018: 2"),
])
def test_missing_or_ambiguous_is_a_stop(tmp_path: Path, pdf_at: list[str], csv_at: list[str], key: str) -> None:
    """0 or 2+ candidates for the PDF or the microdata folder is stop S2."""
    make(tmp_path, pdf_at, csv_at, [])
    _, problems = fp.resolve(example(), tmp_path, PREFIX)
    assert any(p.startswith(key) for p in problems), problems


def test_two_work_folders_is_a_stop(tmp_path: Path) -> None:
    """Two extraction working folders is stop S2."""
    make(tmp_path, ["Documents/a"], ["Documents/b"], ["Documents/w1", "Downloads/w2"])
    _, problems = fp.resolve(example(), tmp_path, PREFIX)
    assert any(p.startswith("extraction_work: 2") for p in problems)


def test_depth_limit_hidden_and_conflict_copies(tmp_path: Path) -> None:
    """Depth 5, hidden folders, Library and iCloud conflict copies are not candidates."""
    make(tmp_path, ["Documents/a"], ["Documents/b"], [])
    make(tmp_path, ["Documents/1/2/3/4/5"], [], [])         # depth 5: not searched
    make(tmp_path, ["Documents/.hidden"], ["Documents/Library/x"], [])
    (tmp_path / "Documents/a/censo2002 2.pdf").write_bytes(PDF)  # iCloud conflict copy
    _, problems = fp.resolve(example(), tmp_path, PREFIX)
    assert problems == []


def test_depth_four_is_searched(tmp_path: Path) -> None:
    """A file at depth 4 is still found."""
    make(tmp_path, ["Documents/1/2/3/4"], ["Documents/b"], [])
    cfg, problems = fp.resolve(example(), tmp_path, PREFIX)
    assert problems == [] and cfg["pdf_2002"]["path"].endswith("1/2/3/4/censo2002.pdf")


def test_symlinked_folder_is_not_followed(tmp_path: Path) -> None:
    """A symlink to the microdata folder does not count as a second candidate."""
    make(tmp_path, ["Documents/a"], ["Documents/b"], [])
    (tmp_path / "Downloads").mkdir()
    (tmp_path / "Downloads/link").symlink_to(tmp_path / "Documents/b")
    _, problems = fp.resolve(example(), tmp_path, PREFIX)
    assert problems == []


def test_main_writes_only_when_resolved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The CLI exits 2 and writes nothing on a stop; 1 on a usage error."""
    import yaml
    home = tmp_path / "home"
    make(home, [], ["Documents/b"], [])
    monkeypatch.setattr(fp.Path, "home", staticmethod(lambda: home))
    ex = tmp_path / "ex.yaml"
    ex.write_text(yaml.safe_dump(example()), encoding="utf-8")
    out = tmp_path / "paths.yaml"
    assert fp.main([str(ex), str(out)]) == 2 and not out.exists()
    assert fp.main([str(ex)]) == 1


def test_folder_with_only_some_csvs_is_not_a_candidate(tmp_path: Path) -> None:
    """A folder holding only some of the three 2018 files is not the microdata folder."""
    make(tmp_path, ["Documents/a"], ["Documents/b"], [])
    (tmp_path / "Downloads/partial").mkdir(parents=True)
    (tmp_path / "Downloads/partial/HOGAR_BDP.csv").write_text("x\n", encoding="utf-8")
    cfg, problems = fp.resolve(example(), tmp_path, PREFIX)
    assert problems == [] and cfg["microdata_2018"]["dir"] == str(tmp_path / "Documents/b")


def test_symlink_out_of_the_roots_is_not_followed(tmp_path: Path) -> None:
    """A symlink inside a root that points outside every root finds nothing there."""
    home = tmp_path / "home"
    make(home, ["Documents/a"], [], [])
    make(tmp_path, [], ["elsewhere/db"], [])
    (home / "Documents/link").symlink_to(tmp_path / "elsewhere")
    _, problems = fp.resolve(example(), home, PREFIX)
    assert any(p.startswith("microdata_2018: 0") for p in problems)


def test_conflict_copy_folder_is_skipped(tmp_path: Path) -> None:
    """An iCloud conflict copy of a folder ("db_csv_ 2") is not a second microdata candidate."""
    make(tmp_path, ["Documents/a"], ["Documents/db_csv_", "Documents/db_csv_ 2"], [])
    cfg, problems = fp.resolve(example(), tmp_path, PREFIX)
    assert problems == [] and cfg["microdata_2018"]["dir"] == str(tmp_path / "Documents/db_csv_")


def test_symlinked_pdf_is_not_a_second_candidate(tmp_path: Path) -> None:
    """A symlink to the PDF is not counted as a second copy."""
    make(tmp_path, ["Documents/a"], ["Documents/b"], [])
    (tmp_path / "Downloads").mkdir()
    (tmp_path / "Downloads/report.pdf").symlink_to(tmp_path / "Documents/a/censo2002.pdf")
    _, problems = fp.resolve(example(), tmp_path, PREFIX)
    assert problems == []


def test_a_broken_checkout_is_an_error(tmp_path: Path) -> None:
    """git's failure was recorded as "no commit", as if the folder were not a checkout."""
    assert fp.head_commit(tmp_path) is None
    (tmp_path / ".git").write_text("gitdir: nowhere\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="git could not read"):
        fp.head_commit(tmp_path)
