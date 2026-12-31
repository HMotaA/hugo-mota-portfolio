"""New crop hashes are recorded only when every image keeps its pixels (scripts/rehash_crops.py); made-up images."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from scripts import rehash_crops as rc

NAMES = ["s22/p001/a.png", "s22/p001/b.png", "s44/p001/a.png", "s44/p001/b.png"]
SCREENSHOT = "p89/c.png"  # named by the read list only, as in the project


def digest(path: Path) -> str:
    """Return a file's SHA-256."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path: Path, array: np.ndarray, level: int) -> None:
    """Write one grey PNG at a compression level, so the bytes can differ while the pixels do not."""
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(array).save(path, format="PNG", compress_level=level)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Return a project with both lists, the crops as recorded in old/ and the same pixels, other bytes, in new/."""
    rng = np.random.default_rng(1)
    for name in [*NAMES, SCREENSHOT]:
        array = np.repeat(rng.integers(0, 256, (12, 5), dtype=np.uint8), 6, axis=1)
        save(tmp_path / "old" / name, array, 9)
        save(tmp_path / "new" / name, array, 0)
    (tmp_path / "data/cells").mkdir(parents=True)
    (tmp_path / "data/eval").mkdir()
    lines = [f"{digest(tmp_path / 'old' / n)}  {n}" for n in NAMES]
    (tmp_path / rc.CROPS_LIST).write_text("\n".join(lines) + "\n", encoding="utf-8")
    reads = [
        {"cell_id": f"A1|Pet\u00e9n|{i}|x", "crop": n, "crop_sha256": digest(tmp_path / "old" / n)}
        for i, n in enumerate([SCREENSHOT, NAMES[3]])
    ]
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in reads) + "\n"
    (tmp_path / rc.READ_LIST).write_text(text, encoding="utf-8")
    return tmp_path


def run(project: Path, *more: str) -> int:
    """Run the script on the made-up project."""
    return rc.main([str(project / "old"), str(project / "new"), "--root", str(project), *more])


def lists(project: Path) -> tuple[bytes, bytes]:
    """Return both lists as they are on disk."""
    return (project / rc.CROPS_LIST).read_bytes(), (project / rc.READ_LIST).read_bytes()


def test_same_pixels_other_bytes_rewrites_both_lists(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Every hash is the new file's, and names, order, cell ids and format stay."""
    before = lists(project)
    assert run(project, "--write") == 0
    out = json.loads(capsys.readouterr().out)
    assert (out["crops"], out["new_hashes"], out["written"]) == (5, 5, True)
    want = [f"{digest(project / 'new' / n)}  {n}" for n in NAMES]
    assert lists(project)[0].decode().splitlines() == want
    rows = [json.loads(x) for x in lists(project)[1].decode().splitlines()]
    assert [r["crop_sha256"] for r in rows] == [digest(project / "new" / n) for n in (SCREENSHOT, NAMES[3])]
    old_rows = [json.loads(x) for x in before[1].decode().splitlines()]
    assert [(r["cell_id"], r["crop"]) for r in rows] == [(r["cell_id"], r["crop"]) for r in old_rows]
    for path, text in zip((rc.CROPS_LIST, rc.READ_LIST), lists(project), strict=True):
        assert out[str(path)] == hashlib.sha256(text).hexdigest()
    assert not list(project.rglob("*.new"))


def test_without_write_nothing_changes(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The default only reports."""
    before = lists(project)
    assert run(project) == 0
    assert json.loads(capsys.readouterr().out)["written"] is False
    assert lists(project) == before


def test_unchanged_files_give_the_same_lists_byte_for_byte(project: Path) -> None:
    """The rewrite adds no change of its own, accents and line ends included."""
    before = lists(project)
    for name in [*NAMES, SCREENSHOT]:
        (project / "new" / name).write_bytes((project / "old" / name).read_bytes())
    assert run(project, "--write") == 0
    assert lists(project) == before


def one_pixel(project: Path) -> None:
    """Change one pixel of one image by one grey level."""
    array = np.asarray(Image.open(project / "new" / NAMES[2])).copy()
    array[3, 4] ^= 1
    save(project / "new" / NAMES[2], array, 0)


def other_shape(project: Path) -> None:
    """Keep the pixel bytes and change the image's shape."""
    array = np.asarray(Image.open(project / "new" / NAMES[2]))
    save(project / "new" / NAMES[2], array.reshape(array.shape[1], array.shape[0]), 0)


def other_mode(project: Path) -> None:
    """Keep the picture and change its mode."""
    path = project / "new" / NAMES[2]
    Image.open(path).convert("RGB").save(path)


def cut_file(project: Path) -> None:
    """Leave half a PNG file."""
    path = project / "new" / NAMES[2]
    path.write_bytes(path.read_bytes()[:60])


def lost_file(project: Path) -> None:
    """Delete the crop only the read list names."""
    (project / "new" / SCREENSHOT).unlink()


def unlisted_file(project: Path) -> None:
    """Add an image no list names."""
    save(project / "new/s44/p001/z.png", np.zeros((2, 2), np.uint8), 0)


def old_not_as_recorded(project: Path) -> None:
    """Change both folders alike, so only the recorded hash can tell."""
    for folder in ("old", "new"):
        save(project / folder / NAMES[0], np.zeros((12, 30), np.uint8), 0)


@pytest.mark.parametrize(
    ("plant", "says"),
    [
        (one_pixel, "the pixels differ"),
        (other_shape, "the pixels differ"),
        (other_mode, "the pixels differ"),
        (cut_file, "cannot be read"),
        (lost_file, "missing"),
        (unlisted_file, "in no list"),
        (old_not_as_recorded, "does not have its recorded hash"),
    ],
)
def test_one_bad_image_stops_everything(project: Path, capsys: pytest.CaptureFixture[str], plant, says: str) -> None:
    """One bad image among good ones: exit 1, the reason, and both lists untouched."""
    plant(project)
    before = lists(project)
    assert run(project, "--write") == 1
    err = capsys.readouterr().err
    assert says in err
    assert "1 of 5 crops; nothing written" in err
    assert lists(project) == before


def test_lists_that_disagree_or_repeat_stop(project: Path) -> None:
    """A list that contradicts the other, repeats a crop or is empty can't be trusted."""
    path = project / rc.CROPS_LIST
    good = path.read_text(encoding="utf-8")
    path.write_text(good + good.splitlines()[0] + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="listed twice"):
        run(project)
    path.write_text(good.replace(digest(project / "old" / NAMES[3]), "0" * 64), encoding="utf-8")
    with pytest.raises(ValueError, match="disagree"):
        run(project)
    path.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="no crop"):
        run(project)


def test_the_same_folder_twice_is_refused(project: Path) -> None:
    """Comparing a folder with itself would pass without checking anything."""
    with pytest.raises(SystemExit) as stop:
        rc.main([str(project / "old"), str(project / "old"), "--root", str(project)])
    assert stop.value.code == 2
