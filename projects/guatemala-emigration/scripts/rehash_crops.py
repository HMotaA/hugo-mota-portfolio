"""Record new file hashes for the 2002 crops after an image library changes the PNG bytes but not the pixels.

Usage: python scripts/rehash_crops.py OLD_CROPS NEW_CROPS [--write] [--root PROJECT]
OLD_CROPS holds the crops as recorded, NEW_CROPS the same crops cut again. Every image named in
data/cells/crops.sha256 and data/eval/read_list.jsonl must be in both folders, the old file must have its recorded
hash, and the two must have the same mode, size and pixels. One failure stops the run and nothing is written. Without
--write it only reports. Records of past runs (what a reader was shown) are never touched.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

CROPS_LIST = Path("data/cells/crops.sha256")
READ_LIST = Path("data/eval/read_list.jsonl")
MAX_SHOWN = 5


def sha(data: bytes) -> str:
    """Return the SHA-256 of some bytes."""
    return hashlib.sha256(data).hexdigest()


def recorded(root: Path) -> dict[str, str]:
    """Return the recorded hash of every crop in both lists; raise when a list is empty, repeats or disagrees."""
    out: dict[str, str] = {}
    for line in (root / CROPS_LIST).read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        if name in out:
            raise ValueError(f"{CROPS_LIST}: {name} is listed twice")
        out[name] = digest
    if not out:
        raise ValueError(f"{CROPS_LIST}: holds no crop")
    for line in (root / READ_LIST).read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if out.setdefault(row["crop"], row["crop_sha256"]) != row["crop_sha256"]:
            raise ValueError(f"the two lists disagree on {row['crop']}")
    return out


def pixels(path: Path) -> tuple[str, tuple[int, int], bytes, object]:
    """Return an image's mode, size, pixel bytes and palette."""
    with Image.open(path) as im:
        im.load()
        return im.mode, im.size, im.tobytes(), im.getpalette()


def problem(name: str, digest: str, old: Path, new: Path) -> str:
    """Return what is wrong with one crop, or an empty text when the new file may replace the old one."""
    if not (old / name).is_file() or not (new / name).is_file():
        return "missing"
    if sha((old / name).read_bytes()) != digest:
        return "the old file does not have its recorded hash"
    try:
        same = pixels(old / name) == pixels(new / name)
    except (OSError, SyntaxError) as error:  # Pillow raises SyntaxError on some broken PNG files
        return f"cannot be read ({error})"
    return "" if same else "the pixels differ"


def extra(names: set[str], new: Path) -> list[str]:
    """Return the images of the new folder that no list names, in the top folders the lists use."""
    tops = {name.split("/", 1)[0] for name in names}
    found = {p.relative_to(new).as_posix() for top in tops for p in (new / top).rglob("*.png")}
    return sorted(found - names)


def new_lists(root: Path, fresh: dict[str, str]) -> dict[Path, str]:
    """Return the new text of both lists: same rows, same order, new hashes."""
    names = [line.split("  ", 1)[1] for line in (root / CROPS_LIST).read_text(encoding="utf-8").splitlines()]
    rows = [json.loads(line) for line in (root / READ_LIST).read_text(encoding="utf-8").splitlines()]
    reads = [json.dumps(row | {"crop_sha256": fresh[row["crop"]]}, ensure_ascii=False) for row in rows]
    return {CROPS_LIST: "\n".join(f"{fresh[n]}  {n}" for n in names) + "\n", READ_LIST: "\n".join(reads) + "\n"}


def replace(root: Path, texts: dict[Path, str]) -> None:
    """Write every list beside its old copy first, then swap them in, so a full disk leaves both as they were."""
    for path, text in texts.items():
        (root / path).with_suffix(".new").write_text(text, encoding="utf-8")
    for path in texts:
        (root / path).with_suffix(".new").replace(root / path)


def main(argv: list[str]) -> int:
    """CLI: OLD_CROPS NEW_CROPS [--write] [--root PROJECT]; exit 0 only when every image matches."""
    ap = argparse.ArgumentParser(prog="rehash_crops", description="New crop hashes, only if no pixel changed.")
    ap.add_argument("old", metavar="OLD_CROPS", type=Path)
    ap.add_argument("new", metavar="NEW_CROPS", type=Path)
    ap.add_argument("--write", action="store_true", help="rewrite the two lists when every image matches")
    ap.add_argument("--root", type=Path, default=Path(), help="the project folder (default: here)")
    args = ap.parse_args(argv)
    if args.old.resolve() == args.new.resolve():
        ap.error("OLD_CROPS and NEW_CROPS are the same folder")
    listed = recorded(args.root)
    bad = [(name, why) for name, digest in listed.items() if (why := problem(name, digest, args.old, args.new))]
    bad += [(name, "in no list") for name in extra(set(listed), args.new)]
    if bad:
        for name, why in bad[:MAX_SHOWN]:
            print(f"FAIL  {name}: {why}", file=sys.stderr)
        print(f"FAIL  {len(bad)} of {len(listed)} crops; nothing written", file=sys.stderr)
        return 1
    fresh = {name: sha((args.new / name).read_bytes()) for name in listed}
    texts = new_lists(args.root, fresh)
    if args.write:
        replace(args.root, texts)
    changed = sum(fresh[name] != digest for name, digest in listed.items())
    out = {"crops": len(listed), "same_pixels": len(listed), "new_hashes": changed, "written": args.write}
    print(json.dumps(out | {str(p): sha(t.encode("utf-8")) for p, t in texts.items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
